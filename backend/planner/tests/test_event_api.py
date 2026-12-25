
from unittest.mock import patch

from rest_framework.test import APITestCase
from rest_framework import status

from django.urls import reverse


class EventSearchAPITests(APITestCase):

    def setUp(self):
        self.url = reverse("event-search")

    def test_missing_coordinates_returns_400(self):
        response = self.client.get(self.url)

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    @patch("planner.api_views.search_events")
    def test_successful_event_search(self, mock_search):
        mock_search.return_value = {
            "count": 1,
            "events": [
                {
                    "id": "event-1",
                    "title": "Hyderabad Music Festival",
                    "category": "festivals",
                    "source": "PredictHQ",
                }
            ],
            "source": "PredictHQ",
        }

        response = self.client.get(
            self.url,
            {
                "latitude": "17.3850",
                "longitude": "78.4867",
            },
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )
        self.assertEqual(response.data["status"], "success")
        self.assertEqual(response.data["count"], 1)

    @patch("planner.api_views.search_events")
    def test_invalid_parameters_return_400(self, mock_search):
        mock_search.side_effect = ValueError("Invalid category.")

        response = self.client.get(
            self.url,
            {
                "latitude": "17.3850",
                "longitude": "78.4867",
                "category": "invalid",
            },
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    @patch("planner.api_views.search_events")
    def test_service_failure_returns_503(self, mock_search):
        mock_search.side_effect = RuntimeError("Service unavailable.")

        response = self.client.get(
            self.url,
            {
                "latitude": "17.3850",
                "longitude": "78.4867",
            },
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_503_SERVICE_UNAVAILABLE,
        )
