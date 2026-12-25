
from unittest.mock import patch, Mock

from django.test import SimpleTestCase

from planner.services.place_search import search_places


class PlaceSearchTests(SimpleTestCase):

    # -----------------------------------------
    # INPUT VALIDATION TESTS
    # -----------------------------------------

    def test_rejects_empty_query(self):
        with self.assertRaisesMessage(
            ValueError,
            "Search query cannot be empty.",
        ):
            search_places("")

    def test_rejects_whitespace_query(self):
        with self.assertRaises(ValueError):
            search_places("   ")

    def test_rejects_non_text_query(self):
        with self.assertRaises(ValueError):
            search_places(123)

    def test_rejects_non_integer_limit(self):
        with self.assertRaisesMessage(
            ValueError,
            "Limit must be an integer.",
        ):
            search_places("Charminar", limit="5")

    def test_rejects_boolean_limit(self):
        with self.assertRaises(ValueError):
            search_places("Charminar", limit=True)

    def test_rejects_limit_below_one(self):
        with self.assertRaisesMessage(
            ValueError,
            "Limit must be between 1 and 10.",
        ):
            search_places("Charminar", limit=0)

    def test_rejects_limit_above_ten(self):
        with self.assertRaises(ValueError):
            search_places("Charminar", limit=11)

    # -----------------------------------------
    # PLACE METADATA TESTS
    # -----------------------------------------

    def test_extracts_optional_place_metadata(self):
        mock_response = [{
            "name": "Charminar",
            "display_name": "Charminar, Hyderabad, Telangana, India",
            "lat": "17.3616",
            "lon": "78.4747",
            "type": "attraction",
            "address": {
                "city": "Hyderabad",
                "country": "India",
            },
            "extratags": {
                "opening_hours": "09:00-17:30",
                "website": "https://example.com",
                "phone": "1234567890",
                "wheelchair": "yes",
                "fee": "yes",
                "wikidata": "Q15194",
                "wikipedia": "en:Charminar",
            },
        }]

        with patch(
            "planner.services.place_search.requests.get"
        ) as mock_get:
            mock_get.return_value.json.return_value = mock_response
            mock_get.return_value.raise_for_status.return_value = None

            result = search_places("Charminar")

        place = result[0]

        self.assertEqual(place["opening_hours"], "09:00-17:30")
        self.assertEqual(place["website"], "https://example.com")
        self.assertEqual(place["phone"], "1234567890")
        self.assertEqual(place["wheelchair"], "yes")
        self.assertEqual(place["fee"], "yes")
        self.assertEqual(place["wikidata"], "Q15194")
        self.assertEqual(place["wikipedia"], "en:Charminar")

    def test_handles_malformed_extratags(self):
        mock_response = [{
            "name": "Charminar",
            "display_name": "Charminar, Hyderabad, India",
            "lat": "17.3616",
            "lon": "78.4747",
            "type": "attraction",
            "address": {},
            "extratags": None,
        }]

        with patch(
            "planner.services.place_search.requests.get"
        ) as mock_get:
            mock_get.return_value.json.return_value = mock_response
            mock_get.return_value.raise_for_status.return_value = None

            result = search_places("Charminar")

        place = result[0]

        self.assertIsNone(place["opening_hours"])
        self.assertIsNone(place["website"])
        self.assertIsNone(place["phone"])
        self.assertIsNone(place["wheelchair"])
        self.assertIsNone(place["fee"])

    # -----------------------------------------
    # OPENSTREETMAP HTTP RESPONSE TESTS
    # -----------------------------------------

    @patch("planner.services.place_search.requests.get")
    def test_sends_correct_request(self, mock_get):
        mock_response = Mock()
        mock_response.json.return_value = []
        mock_get.return_value = mock_response

        search_places("Charminar", limit=5)

        mock_get.assert_called_once()

        args, kwargs = mock_get.call_args

        self.assertEqual(
            args[0],
            "https://nominatim.openstreetmap.org/search",
        )

        self.assertEqual(kwargs["params"]["q"], "Charminar")
        self.assertEqual(kwargs["params"]["format"], "jsonv2")
        self.assertEqual(kwargs["params"]["limit"], 5)
        self.assertEqual(kwargs["timeout"], 10)

        mock_response.raise_for_status.assert_called_once()

    @patch("planner.services.place_search.requests.get")
    def test_normalizes_valid_place_response(self, mock_get):
        mock_response = Mock()
        mock_response.json.return_value = [
            {
                "name": "Charminar",
                "display_name": "Charminar, Hyderabad, Telangana, India",
                "lat": "17.3616",
                "lon": "78.4747",
                "type": "attraction",
                "address": {
                    "city": "Hyderabad",
                    "country": "India",
                },
                "extratags": {
                    "wikidata": "Q15189",
                    "wikipedia": "en:Charminar",
                },
            }
        ]
        mock_get.return_value = mock_response

        results = search_places("Charminar")

        self.assertEqual(len(results), 1)

        place = results[0]

        self.assertEqual(place["name"], "Charminar")
        self.assertEqual(place["latitude"], "17.3616")
        self.assertEqual(place["longitude"], "78.4747")
        self.assertEqual(place["category"], "attraction")
        self.assertEqual(place["city"], "Hyderabad")
        self.assertEqual(place["country"], "India")
        self.assertEqual(place["source"], "OpenStreetMap")
        self.assertEqual(place["wikidata"], "Q15189")
        self.assertEqual(place["wikipedia"], "en:Charminar")

    @patch("planner.services.place_search.requests.get")
    def test_uses_display_name_when_name_is_missing(self, mock_get):
        mock_response = Mock()
        mock_response.json.return_value = [
            {
                "display_name": "Golconda Fort, Hyderabad, India",
                "lat": "17.3833",
                "lon": "78.4011",
                "address": {},
                "extratags": {},
            }
        ]
        mock_get.return_value = mock_response

        results = search_places("Golconda Fort")

        self.assertEqual(
            results[0]["name"],
            "Golconda Fort",
        )

    @patch("planner.services.place_search.requests.get")
    def test_handles_missing_address_and_extratags(self, mock_get):
        mock_response = Mock()
        mock_response.json.return_value = [
            {
                "name": "Test Place",
                "display_name": "Test Place, India",
                "lat": "17.0",
                "lon": "78.0",
                "type": "attraction",
                "address": None,
                "extratags": None,
            }
        ]
        mock_get.return_value = mock_response

        results = search_places("Test Place")

        self.assertEqual(results[0]["city"], "")
        self.assertEqual(results[0]["country"], "")
        self.assertIsNone(results[0]["wikidata"])
        self.assertIsNone(results[0]["wikipedia"])

    @patch("planner.services.place_search.requests.get")
    def test_skips_non_dictionary_results(self, mock_get):
        mock_response = Mock()
        mock_response.json.return_value = [
            None,
            "invalid",
            {
                "name": "Charminar",
                "display_name": "Charminar, Hyderabad",
                "lat": "17.3616",
                "lon": "78.4747",
                "address": {},
                "extratags": {},
            },
        ]
        mock_get.return_value = mock_response

        results = search_places("Charminar")

        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["name"], "Charminar")

    @patch("planner.services.place_search.requests.get")
    def test_rejects_unexpected_response_format(self, mock_get):
        mock_response = Mock()
        mock_response.json.return_value = {
            "error": "Unexpected response"
        }
        mock_get.return_value = mock_response

        with self.assertRaisesMessage(
            RuntimeError,
            "Unexpected response format from the place search service.",
        ):
            search_places("Charminar")

    @patch("planner.services.place_search.requests.get")
    def test_handles_network_error(self, mock_get):
        import requests

        mock_get.side_effect = requests.ConnectionError(
            "Connection failed"
        )

        with self.assertRaisesMessage(
            RuntimeError,
            "Unable to connect to the place search service.",
        ):
            search_places("Charminar")

    @patch("planner.services.place_search.requests.get")
    def test_handles_http_error(self, mock_get):
        import requests

        mock_response = Mock()
        mock_response.raise_for_status.side_effect = (
            requests.HTTPError("Server error")
        )
        mock_get.return_value = mock_response

        with self.assertRaisesMessage(
            RuntimeError,
            "Unable to connect to the place search service.",
        ):
            search_places("Charminar")

    @patch("planner.services.place_search.requests.get")
    def test_handles_invalid_json_response(self, mock_get):
        mock_response = Mock()
        mock_response.json.side_effect = ValueError(
            "Invalid JSON"
        )
        mock_get.return_value = mock_response

        with self.assertRaisesMessage(
            RuntimeError,
            "Invalid response received from the place search service.",
        ):
            search_places("Charminar")
