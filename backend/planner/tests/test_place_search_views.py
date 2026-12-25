
from unittest.mock import patch

from django.core.cache import cache
from django.test import TestCase
from rest_framework.test import APIClient
from planner.place_search_views import deduplicate_places


class PlaceSearchAPITests(TestCase):

    def setUp(self):
        self.client = APIClient()
        cache.clear()
        self.url = "/api/places/search/"

    def tearDown(self):
        cache.clear()

    # -----------------------------------------
    # INPUT VALIDATION TESTS
    # -----------------------------------------

    def test_rejects_missing_search_query(self):
        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 400)
        self.assertEqual(
            response.data["error"],
            "Please provide a search query.",
        )

    def test_rejects_empty_search_query(self):
        response = self.client.get(
            self.url,
            {"q": "   "},
        )

        self.assertEqual(response.status_code, 400)

    def test_rejects_query_longer_than_150_characters(self):
        response = self.client.get(
            self.url,
            {"q": "a" * 151},
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("error", response.data)

    def test_rejects_city_longer_than_100_characters(self):
        response = self.client.get(
            self.url,
            {
                "q": "Charminar",
                "city": "a" * 101,
            },
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("error", response.data)

    # -----------------------------------------
    # VALID SEARCH TESTS
    # -----------------------------------------

    @patch("planner.place_search_views.search_places")
    @patch("planner.place_search_views.enrich_place")
    def test_returns_successful_search_response(
        self,
        mock_enrich,
        mock_search,
    ):
        mock_search.return_value = [
            {
                "name": "Charminar",
                "latitude": "17.3616",
                "longitude": "78.4747",
                "category": "attraction",
            }
        ]

        mock_enrich.side_effect = lambda place: {
            **place,
            "image_url": None,
            "description": None,
        }

        response = self.client.get(
            self.url,
            {"q": "Charminar"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["status"], "success")
        self.assertEqual(response.data["source"], "OpenStreetMap")
        self.assertFalse(response.data["cached"])
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(
            response.data["results"][0]["name"],
            "Charminar",
        )

        mock_search.assert_called_once_with(
            "Charminar",
            limit=10,
        )
        mock_enrich.assert_called_once()

    @patch("planner.place_search_views.search_places")
    @patch("planner.place_search_views.enrich_place")
    def test_includes_city_in_search_query(
        self,
        mock_enrich,
        mock_search,
    ):
        mock_search.return_value = []
        mock_enrich.side_effect = lambda place: place

        response = self.client.get(
            self.url,
            {
                "q": "Charminar",
                "city": "Hyderabad",
            },
        )

        self.assertEqual(response.status_code, 200)

        mock_search.assert_called_once_with(
            "Charminar, Hyderabad",
            limit=10,
        )

    
    @patch("planner.place_search_views.search_places")
    @patch("planner.place_search_views.enrich_place")
    def test_preserves_optional_place_metadata(
        self,
        mock_enrich,
        mock_search,
    ):
        mock_search.return_value = [{
            "name": "Charminar",
            "latitude": "17.3616",
            "longitude": "78.4747",
            "category": "attraction",
            "opening_hours": "09:00-17:00",
            "website": "https://example.com",
            "phone": "1234567890",
            "wheelchair": "yes",
            "fee": "yes",
            "wikidata": "Q1365723",
            "wikipedia": "en:Charminar",
        }]

        mock_enrich.side_effect = lambda place: {
            **place,
            "image_url": None,
            "description": None,
        }

        response = self.client.get(
            self.url,
            {"q": "Charminar"},
        )

        self.assertEqual(response.status_code, 200)

        place = response.data["results"][0]

        self.assertEqual(place["opening_hours"], "09:00-17:00")
        self.assertEqual(place["website"], "https://example.com")
        self.assertEqual(place["phone"], "1234567890")
        self.assertEqual(place["wheelchair"], "yes")
        self.assertEqual(place["fee"], "yes")
        self.assertEqual(place["wikidata"], "Q1365723")
        self.assertEqual(place["wikipedia"], "en:Charminar")


    # -----------------------------------------
    # CACHING TESTS
    # -----------------------------------------

    @patch("planner.place_search_views.search_places")
    @patch("planner.place_search_views.enrich_place")
    def test_returns_cached_results_on_repeated_search(
        self,
        mock_enrich,
        mock_search,
    ):
        mock_search.return_value = [
            {
                "name": "Charminar",
                "latitude": "17.3616",
                "longitude": "78.4747",
                "category": "attraction",
            }
        ]

        mock_enrich.side_effect = lambda place: {
            **place,
            "image_url": None,
            "description": None,
        }

        first_response = self.client.get(
            self.url,
            {"q": "Charminar"},
        )

        second_response = self.client.get(
            self.url,
            {"q": "Charminar"},
        )

        self.assertEqual(first_response.status_code, 200)
        self.assertEqual(second_response.status_code, 200)

        self.assertFalse(first_response.data["cached"])
        self.assertTrue(second_response.data["cached"])

        self.assertEqual(
            second_response.data["results"],
            first_response.data["results"],
        )

        # The external search should happen only once.
        mock_search.assert_called_once()

        # Enrichment should also happen only once.
        mock_enrich.assert_called_once()

    # -----------------------------------------
    # DUPLICATE DETECTION TESTS
    # -----------------------------------------

    @patch("planner.place_search_views.search_places")
    @patch("planner.place_search_views.enrich_place")
    def test_removes_duplicate_places(
        self,
        mock_enrich,
        mock_search,
    ):
        mock_search.return_value = [
            {
                "name": "Charminar",
                "latitude": "17.3616",
                "longitude": "78.4747",
                "category": "attraction",
            },
            {
                "name": "Charminar",
                "latitude": "17.3617",
                "longitude": "78.4748",
                "category": "attraction",
            },
        ]

        mock_enrich.side_effect = lambda place: {
            **place,
            "image_url": None,
            "description": None,
        }

        response = self.client.get(
            self.url,
            {"q": "Charminar"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 1)

        self.assertEqual(
            response.data["results"][0]["name"],
            "Charminar",
        )

        mock_enrich.assert_called_once()

    @patch("planner.place_search_views.search_places")
    @patch("planner.place_search_views.enrich_place")
    def test_keeps_same_name_places_far_apart(
        self,
        mock_enrich,
        mock_search,
    ):
        mock_search.return_value = [
            {
                "name": "Central Park",
                "latitude": "17.3616",
                "longitude": "78.4747",
                "category": "attraction",
            },
            {
                "name": "Central Park",
                "latitude": "17.4000",
                "longitude": "78.5000",
                "category": "attraction",
            },
        ]

        mock_enrich.side_effect = lambda place: {
            **place,
            "image_url": None,
            "description": None,
        }

        response = self.client.get(
            self.url,
            {"q": "Central Park"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 2)
        self.assertEqual(mock_enrich.call_count, 2)

    
    @patch("planner.place_search_views.search_places")
    @patch("planner.place_search_views.enrich_place")
    def test_returns_successful_empty_results(
        self,
        mock_enrich,
        mock_search,
    ):
        mock_search.return_value = []
        mock_enrich.side_effect = lambda place: place

        response = self.client.get(
            self.url,
            {"q": "Nonexistent Place XYZ"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["status"], "success")
        self.assertEqual(response.data["count"], 0)
        self.assertEqual(response.data["results"], [])

        mock_enrich.assert_not_called()


    # -----------------------------------------
    # RATE LIMITING TESTS
    # -----------------------------------------

    @patch("planner.place_search_views.cache.add")
    @patch("planner.place_search_views.search_places")
    def test_rejects_search_when_rate_limit_lock_exists(
        self,
        mock_search,
        mock_cache_add,
    ):
        mock_cache_add.return_value = False

        response = self.client.get(
            self.url,
            {"q": "Golconda Fort"},
        )

        self.assertEqual(response.status_code, 429)
        self.assertEqual(
            response.data["error"],
            "Please wait before another new search.",
        )

        mock_cache_add.assert_called_once_with(
    "nominatim_request_lock",
    True,
    timeout=15,
)
        mock_search.assert_not_called()

    
    def test_keeps_duplicate_with_better_metadata(self):
        places = [
            {
                "name": "Charminar",
                "latitude": "17.3616",
                "longitude": "78.4747",
                "category": "attraction",
            },
            {
                "name": "Charminar",
                "latitude": "17.3617",
                "longitude": "78.4748",
                "category": "attraction",
                "opening_hours": "09:00-17:00",
                "website": "https://example.com",
                "phone": "1234567890",
                "wheelchair": "yes",
                "fee": "yes",
                "wikidata": "Q1365723",
                "wikipedia": "en:Charminar",
            },
        ]

        result = deduplicate_places(places)

        self.assertEqual(len(result), 1)

        selected = result[0]

        self.assertEqual(
            selected["opening_hours"],
            "09:00-17:00",
        )
        self.assertEqual(
            selected["website"],
            "https://example.com",
        )
        self.assertEqual(
            selected["wikidata"],
            "Q1365723",
        )

    
    def test_ignores_malformed_place_records(self):
        places = [
            None,
            "Invalid place",
            {},
            {
                "name": "",
                "latitude": "17.3616",
                "longitude": "78.4747",
                "category": "attraction",
            },
            {
                "name": "Charminar",
                "latitude": "17.3616",
                "longitude": "78.4747",
                "category": "attraction",
            },
        ]

        result = deduplicate_places(places)

        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["name"], "Charminar")


    # -----------------------------------------
    # EXTERNAL SERVICE ERROR TESTS
    # -----------------------------------------

    @patch("planner.place_search_views.search_places")
    def test_returns_502_when_place_search_fails(
        self,
        mock_search,
    ):
        mock_search.side_effect = RuntimeError(
            "Unable to connect to the place search service."
        )

        response = self.client.get(
            self.url,
            {"q": "Golconda Fort"},
        )

        self.assertEqual(response.status_code, 502)
        self.assertEqual(
            response.data["error"],
            "Unable to connect to the place search service.",
        )

    @patch("planner.place_search_views.search_places")
    @patch("planner.place_search_views.enrich_place")
    def test_returns_502_when_enrichment_fails(
        self,
        mock_enrich,
        mock_search,
    ):
        mock_search.return_value = [
            {
                "name": "Golconda Fort",
                "latitude": "17.3833",
                "longitude": "78.4011",
                "category": "attraction",
            }
        ]

        mock_enrich.side_effect = RuntimeError(
            "Enrichment service unavailable."
        )

        response = self.client.get(
            self.url,
            {"q": "Golconda Fort"},
        )

        self.assertEqual(response.status_code, 502)
        self.assertEqual(
            response.data["error"],
            "Enrichment service unavailable.",
        )

    
    @patch("planner.place_search_views.search_places")
    @patch("planner.place_search_views.enrich_place")
    def test_handles_unexpected_enrichment_error(
        self,
        mock_enrich,
        mock_search,
    ):
        mock_search.return_value = [{
            "name": "Golconda Fort",
            "latitude": "17.3833",
            "longitude": "78.4011",
            "category": "attraction",
        }]

        mock_enrich.side_effect = TypeError(
            "Unexpected enrichment failure."
        )

        response = self.client.get(
            self.url,
            {"q": "Golconda Fort"},
        )

        self.assertEqual(response.status_code, 502)
        self.assertEqual(
            response.data["error"],
            "Unable to process place search right now.",
        )


    # -----------------------------------------
    # COORDINATE VALIDATION TESTS
    # -----------------------------------------

    def test_rejects_latitude_outside_valid_range(self):
        places = [{
            "name": "Invalid Place",
            "latitude": "95",
            "longitude": "78.4747",
            "category": "attraction",
        }]

        result = deduplicate_places(places)

        self.assertEqual(result, [])

    def test_rejects_longitude_outside_valid_range(self):
        places = [{
            "name": "Invalid Place",
            "latitude": "17.3616",
            "longitude": "200",
            "category": "attraction",
        }]

        result = deduplicate_places(places)

        self.assertEqual(result, [])

    def test_rejects_non_finite_coordinates(self):
        places = [
            {
                "name": "NaN Place",
                "latitude": "nan",
                "longitude": "78.4747",
                "category": "attraction",
            },
            {
                "name": "Infinite Place",
                "latitude": "17.3616",
                "longitude": "inf",
                "category": "attraction",
            },
        ]

        result = deduplicate_places(places)

        self.assertEqual(result, [])

    def test_rejects_non_numeric_coordinates(self):
        places = [{
            "name": "Invalid Place",
            "latitude": "north",
            "longitude": "east",
            "category": "attraction",
        }]

        result = deduplicate_places(places)

        self.assertEqual(result, [])

    def test_keeps_valid_geographic_coordinates(self):
        places = [{
            "name": "Charminar",
            "latitude": "17.3616",
            "longitude": "78.4747",
            "category": "attraction",
        }]

        result = deduplicate_places(places)

        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["name"], "Charminar")
