
from unittest.mock import patch

from django.test import SimpleTestCase
from django.urls import reverse
from rest_framework.test import APIClient


class NearbyPlacesAPITests(SimpleTestCase):

    def setUp(self):
        self.client = APIClient()
        self.url = reverse("nearby-places")

        self.valid_params = {
            "latitude": "17.3616",
            "longitude": "78.4747",
        }

        self.valid_results = [
            {
                "name": "Mecca Masjid",
                "latitude": 17.3600,
                "longitude": 78.4730,
                "category": "Attraction",
                "distance": 200,
                "source": "OpenStreetMap",
            }
        ]

    @patch("planner.nearby_places_views.search_nearby_places")
    def test_returns_successful_nearby_places_response(self, mock_search):
        mock_search.return_value = self.valid_results

        response = self.client.get(self.url, self.valid_params)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["status"], "success")
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"], self.valid_results)

        mock_search.assert_called_once_with(
            latitude=17.3616,
            longitude=78.4747,
            place_name=None,
        )

    @patch("planner.nearby_places_views.search_nearby_places")
    def test_passes_selected_place_name_to_service(self, mock_search):
        mock_search.return_value = self.valid_results

        params = {
            **self.valid_params,
            "place_name": "  Charminar  ",
        }

        response = self.client.get(self.url, params)

        self.assertEqual(response.status_code, 200)

        mock_search.assert_called_once_with(
            latitude=17.3616,
            longitude=78.4747,
            place_name="Charminar",
        )

    @patch("planner.nearby_places_views.search_nearby_places")
    def test_supports_request_without_place_name(self, mock_search):
        mock_search.return_value = self.valid_results

        response = self.client.get(self.url, self.valid_params)

        self.assertEqual(response.status_code, 200)

        mock_search.assert_called_once_with(
            latitude=17.3616,
            longitude=78.4747,
            place_name=None,
        )

    @patch("planner.nearby_places_views.search_nearby_places")
    def test_normalizes_empty_place_name_to_none(self, mock_search):
        mock_search.return_value = self.valid_results

        params = {
            **self.valid_params,
            "place_name": "   ",
        }

        response = self.client.get(self.url, params)

        self.assertEqual(response.status_code, 200)

        mock_search.assert_called_once_with(
            latitude=17.3616,
            longitude=78.4747,
            place_name=None,
        )

    @patch("planner.nearby_places_views.search_nearby_places")
    def test_rejects_place_name_longer_than_100_characters(
        self,
        mock_search,
    ):
        params = {
            **self.valid_params,
            "place_name": "A" * 101,
        }

        response = self.client.get(self.url, params)

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.data["status"], "error")
        self.assertIn("100 characters", response.data["message"])

        mock_search.assert_not_called()

    @patch("planner.nearby_places_views.search_nearby_places")
    def test_rejects_missing_coordinates(self, mock_search):
        response = self.client.get(
            self.url,
            {"latitude": "17.3616"},
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.data["status"], "error")

        mock_search.assert_not_called()

    @patch("planner.nearby_places_views.search_nearby_places")
    def test_rejects_non_numeric_coordinates(self, mock_search):
        params = {
            "latitude": "invalid",
            "longitude": "78.4747",
        }

        response = self.client.get(self.url, params)

        self.assertEqual(response.status_code, 400)
        self.assertIn("valid numbers", response.data["message"])

        mock_search.assert_not_called()

    @patch("planner.nearby_places_views.search_nearby_places")
    def test_rejects_coordinates_outside_valid_ranges(self, mock_search):
        params = {
            "latitude": "95",
            "longitude": "78.4747",
        }

        response = self.client.get(self.url, params)

        self.assertEqual(response.status_code, 400)
        self.assertIn("valid geographic ranges", response.data["message"])

        mock_search.assert_not_called()

    @patch("planner.nearby_places_views.search_nearby_places")
    def test_returns_502_when_nearby_service_fails(self, mock_search):
        mock_search.side_effect = RuntimeError("Service unavailable")

        response = self.client.get(self.url, self.valid_params)

        self.assertEqual(response.status_code, 502)
        self.assertEqual(response.data["status"], "error")
        self.assertIn("Unable to retrieve nearby places", response.data["message"])

    @patch("planner.nearby_places_views.search_nearby_places")
    def test_returns_400_when_service_rejects_input(self, mock_search):
        mock_search.side_effect = ValueError("Invalid radius.")

        response = self.client.get(self.url, self.valid_params)

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.data["message"], "Invalid radius.")

    @patch("planner.nearby_places_views.search_nearby_places")
    def test_returns_500_when_unexpected_error_occurs(self, mock_search):
        mock_search.side_effect = Exception("Unexpected failure")

        response = self.client.get(self.url, self.valid_params)

        self.assertEqual(response.status_code, 500)
        self.assertEqual(response.data["status"], "error")
        self.assertIn("Unable to process nearby places", response.data["message"])
