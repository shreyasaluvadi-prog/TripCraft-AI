
from unittest.mock import patch

from rest_framework.test import APITestCase
from django.urls import reverse


class PlaceEnrichmentAPITests(APITestCase):

    def setUp(self):
        self.url = reverse("enrich-place")

        self.valid_place = {
            "name": "Charminar",
            "city": "Hyderabad",
            "wikidata": "Q15189",
            "wikipedia": "en:Charminar",
        }

        self.enriched_result = {
            **self.valid_place,
            "image_url": "https://example.com/charminar.jpg",
            "description": "A historic monument in Hyderabad.",
            "image_attribution": "Example photographer",
            "description_source": "Wikipedia",
        }

    @patch("planner.nearby_places_views.enrich_place")
    def test_successful_place_enrichment(self, mock_enrich):
        mock_enrich.return_value = self.enriched_result

        response = self.client.post(
            self.url,
            self.valid_place,
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["status"], "success")
        self.assertEqual(response.data["result"], self.enriched_result)

        mock_enrich.assert_called_once_with(self.valid_place)

    def test_rejects_missing_place_name(self):
        response = self.client.post(
            self.url,
            {"city": "Hyderabad"},
            format="json",
        )

        self.assertEqual(response.status_code, 400)

    def test_rejects_empty_place_name(self):
        response = self.client.post(
            self.url,
            {"name": "   "},
            format="json",
        )

        self.assertEqual(response.status_code, 400)

    def test_rejects_place_name_over_200_characters(self):
        response = self.client.post(
            self.url,
            {"name": "A" * 201},
            format="json",
        )

        self.assertEqual(response.status_code, 400)

    def test_rejects_invalid_city(self):
        response = self.client.post(
            self.url,
            {
                "name": "Charminar",
                "city": 123,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 400)

    def test_rejects_city_over_100_characters(self):
        response = self.client.post(
            self.url,
            {
                "name": "Charminar",
                "city": "A" * 101,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 400)

    def test_rejects_invalid_wikidata_identifier(self):
        response = self.client.post(
            self.url,
            {
                "name": "Charminar",
                "wikidata": 123,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 400)

    def test_rejects_invalid_wikipedia_identifier(self):
        response = self.client.post(
            self.url,
            {
                "name": "Charminar",
                "wikipedia": 123,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 400)

    @patch("planner.nearby_places_views.enrich_place")
    def test_returns_502_when_enrichment_fails(self, mock_enrich):
        mock_enrich.side_effect = RuntimeError(
            "Enrichment service unavailable"
        )

        response = self.client.post(
            self.url,
            self.valid_place,
            format="json",
        )

        self.assertEqual(response.status_code, 502)
        self.assertEqual(response.data["status"], "error")

    @patch("planner.nearby_places_views.enrich_place")
    def test_ignores_unexpected_client_fields(self, mock_enrich):
        mock_enrich.return_value = self.enriched_result

        payload = {
            **self.valid_place,
            "image_url": "https://malicious.example/image.jpg",
            "extra_data": "unexpected",
        }

        self.client.post(
            self.url,
            payload,
            format="json",
        )

        mock_enrich.assert_called_once_with(self.valid_place)
