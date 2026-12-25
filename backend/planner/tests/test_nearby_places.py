
import math
from unittest.mock import Mock, patch

from django.core.cache import cache
from django.test import SimpleTestCase

from planner.services.nearby_places import (
    calculate_distance_metres,
    get_place_category,
    search_nearby_places,
)


class NearbyPlacesTests(SimpleTestCase):

    def setUp(self):
        cache.clear()

        self.latitude = 17.3616
        self.longitude = 78.4747

        self.valid_response = {
            "elements": [
                {
                    "type": "node",
                    "id": 123,
                    "lat": 17.3615306,
                    "lon": 78.4739962,
                    "tags": {
                        "name": "Charminar",
                        "tourism": "attraction",
                    },
                },
            ],
        }

    def tearDown(self):
        cache.clear()

    def _mock_response(self, data):
        response = Mock()
        response.json.return_value = data
        response.raise_for_status.return_value = None
        return response

    # ------------------------------------------
    # DISTANCE CALCULATION TESTS
    # ------------------------------------------

    def test_distance_between_same_coordinates_is_zero(self):
        distance = calculate_distance_metres(
            17.3616,
            78.4747,
            17.3616,
            78.4747,
        )

        self.assertEqual(distance, 0)

    def test_distance_calculation_is_symmetric(self):
        first = calculate_distance_metres(
            17.3616,
            78.4747,
            17.3620,
            78.4750,
        )

        second = calculate_distance_metres(
            17.3620,
            78.4750,
            17.3616,
            78.4747,
        )

        self.assertAlmostEqual(first, second)

    def test_distance_calculation_returns_metres(self):
        distance = calculate_distance_metres(
            0,
            0,
            0,
            1,
        )

        self.assertAlmostEqual(
            distance,
            111194.9,
            delta=100,
        )

    # ------------------------------------------
    # INPUT VALIDATION TESTS
    # ------------------------------------------

    def test_rejects_boolean_latitude(self):
        with self.assertRaises(ValueError):
            search_nearby_places(True, self.longitude)

    def test_rejects_boolean_longitude(self):
        with self.assertRaises(ValueError):
            search_nearby_places(self.latitude, False)

    def test_rejects_invalid_latitude(self):
        with self.assertRaises(ValueError):
            search_nearby_places(91, self.longitude)

    def test_rejects_invalid_longitude(self):
        with self.assertRaises(ValueError):
            search_nearby_places(self.latitude, 181)

    def test_rejects_nan_coordinates(self):
        with self.assertRaises(ValueError):
            search_nearby_places(
                float("nan"),
                self.longitude,
            )

    def test_rejects_infinite_coordinates(self):
        with self.assertRaises(ValueError):
            search_nearby_places(
                self.latitude,
                float("inf"),
            )

    def test_rejects_invalid_radius(self):
        with self.assertRaises(ValueError):
            search_nearby_places(
                self.latitude,
                self.longitude,
                radius=50,
            )

    # ------------------------------------------
    # NEARBY PLACE SEARCH TESTS
    # ------------------------------------------

    @patch("planner.services.nearby_places.requests.post")
    def test_returns_nearby_places(self, mock_post):
        mock_post.return_value = self._mock_response(
            self.valid_response
        )

        results = search_nearby_places(
            self.latitude,
            self.longitude,
        )

        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["name"], "Charminar")
        self.assertEqual(results[0]["category"], "Attraction")
        self.assertEqual(results[0]["source"], "OpenStreetMap")

    @patch("planner.services.nearby_places.requests.post")
    def test_sorts_results_by_distance(self, mock_post):
        data = {
            "elements": [
                {
                    "type": "node",
                    "id": 1,
                    "lat": 17.365,
                    "lon": 78.475,
                    "tags": {
                        "name": "Far Place",
                        "tourism": "attraction",
                    },
                },
                {
                    "type": "node",
                    "id": 2,
                    "lat": 17.36161,
                    "lon": 78.47471,
                    "tags": {
                        "name": "Nearby Place",
                        "tourism": "attraction",
                    },
                },
            ],
        }

        mock_post.return_value = self._mock_response(data)

        results = search_nearby_places(
            self.latitude,
            self.longitude,
        )

        self.assertEqual(results[0]["name"], "Nearby Place")
        self.assertEqual(results[1]["name"], "Far Place")

    @patch("planner.services.nearby_places.requests.post")
    def test_skips_malformed_records(self, mock_post):
        data = {
            "elements": [
                None,
                {"type": "node", "id": 1},
                {
                    "type": "node",
                    "id": 2,
                    "lat": "invalid",
                    "lon": 78.47,
                    "tags": {"name": "Invalid Place"},
                },
                self.valid_response["elements"][0],
            ],
        }

        mock_post.return_value = self._mock_response(data)

        results = search_nearby_places(
            self.latitude,
            self.longitude,
        )

        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["name"], "Charminar")

    @patch("planner.services.nearby_places.requests.post")
    def test_skips_duplicate_osm_records(self, mock_post):
        place = self.valid_response["elements"][0]

        data = {
            "elements": [
                place,
                place,
            ],
        }

        mock_post.return_value = self._mock_response(data)

        results = search_nearby_places(
            self.latitude,
            self.longitude,
        )

        self.assertEqual(len(results), 1)

    @patch("planner.services.nearby_places.requests.post")
    def test_returns_cached_results(self, mock_post):
        mock_post.return_value = self._mock_response(
            self.valid_response
        )

        first_result = search_nearby_places(
            self.latitude,
            self.longitude,
        )

        second_result = search_nearby_places(
            self.latitude,
            self.longitude,
        )

        self.assertEqual(first_result, second_result)
        mock_post.assert_called_once()

    @patch("planner.services.nearby_places.requests.post")
    def test_excludes_selected_place_by_normalized_name(
        self,
        mock_post,
    ):
        mock_post.return_value = self._mock_response(
            self.valid_response
        )

        results = search_nearby_places(
            self.latitude,
            self.longitude,
            place_name=" CHARMINAR ",
        )

        self.assertEqual(results, [])
        mock_post.assert_called_once()

    @patch("planner.services.nearby_places.requests.post")
    def test_keeps_other_place_even_when_very_close(self, mock_post):
        data = {
            "elements": [
                self.valid_response["elements"][0],
                {
                    "type": "node",
                    "id": 456,
                    "lat": 17.3616,
                    "lon": 78.4747,
                    "tags": {
                        "name": "Bhagyalaxmi Temple",
                        "amenity": "place_of_worship",
                    },
                },
            ],
        }

        mock_post.return_value = self._mock_response(data)

        results = search_nearby_places(
            self.latitude,
            self.longitude,
            place_name="Charminar",
        )

        names = [place["name"] for place in results]

        self.assertNotIn("Charminar", names)
        self.assertIn("Bhagyalaxmi Temple", names)

    @patch("planner.services.nearby_places.requests.post")
    def test_cache_is_not_affected_by_selected_place(self, mock_post):
        data = {
            "elements": [
                self.valid_response["elements"][0],
                {
                    "type": "node",
                    "id": 456,
                    "lat": 17.3617,
                    "lon": 78.4748,
                    "tags": {
                        "name": "Bhagyalaxmi Temple",
                        "amenity": "place_of_worship",
                    },
                },
            ],
        }

        mock_post.return_value = self._mock_response(data)

        first_results = search_nearby_places(
            self.latitude,
            self.longitude,
            place_name="Charminar",
        )

        second_results = search_nearby_places(
            self.latitude,
            self.longitude,
            place_name="Bhagyalaxmi Temple",
        )

        first_names = [
            place["name"] for place in first_results
        ]
        second_names = [
            place["name"] for place in second_results
        ]

        self.assertNotIn("Charminar", first_names)
        self.assertIn("Bhagyalaxmi Temple", first_names)

        self.assertIn("Charminar", second_names)
        self.assertNotIn("Bhagyalaxmi Temple", second_names)

        mock_post.assert_called_once()

    @patch("planner.services.nearby_places.requests.post")
    def test_handles_external_api_failure(self, mock_post):
        import requests

        mock_post.side_effect = requests.ConnectionError(
            "Overpass unavailable"
        )

        with self.assertRaisesMessage(
            RuntimeError,
            "Unable to retrieve nearby places right now.",
        ):
            search_nearby_places(
                self.latitude,
                self.longitude,
            )

    @patch("planner.services.nearby_places.requests.post")
    def test_rejects_invalid_json_response(self, mock_post):
        mock_response = self._mock_response(None)
        mock_response.json.side_effect = ValueError(
            "Invalid JSON"
        )

        mock_post.return_value = mock_response

        with self.assertRaisesMessage(
            RuntimeError,
            "Invalid response received from the nearby places service.",
        ):
            search_nearby_places(
                self.latitude,
                self.longitude,
            )

    @patch("planner.services.nearby_places.requests.post")
    def test_rejects_unexpected_response_structure(self, mock_post):
        mock_post.return_value = self._mock_response(
            {"unexpected": []}
        )

        # A missing elements key is treated as an empty result.
        results = search_nearby_places(
            self.latitude,
            self.longitude,
        )

        self.assertEqual(results, [])

    # ------------------------------------------
    # CATEGORY MAPPING TESTS
    # ------------------------------------------

    def test_maps_historic_city_gate_category(self):
        self.assertEqual(
            get_place_category({"historic": "city_gate"}),
            "Historic landmark",
        )

    def test_maps_tomb_category(self):
        self.assertEqual(
            get_place_category({"historic": "tomb"}),
            "Historic landmark",
        )

    def test_maps_place_of_worship_category(self):
        self.assertEqual(
            get_place_category({"amenity": "place_of_worship"}),
            "Place of worship",
        )

    def test_maps_museum_category(self):
        self.assertEqual(
            get_place_category({"tourism": "museum"}),
            "Museum",
        )

    def test_unknown_category_returns_none(self):
        self.assertIsNone(
            get_place_category({"amenity": "yes"})
        )

    def test_excludes_shop_with_incorrect_historic_monument_tag(self):
        tags = {
            "name": "Ajfan",
            "shop": "confectionery",
            "historic": "monument",
        }

        self.assertIsNone(get_place_category(tags))

    def test_excludes_office_records(self):
        tags = {
            "name": "Example Office",
            "office": "company",
            "historic": "monument",
        }

        self.assertIsNone(get_place_category(tags))

    def test_keeps_genuine_tourism_attraction(self):
        tags = {
            "name": "Example Museum",
            "tourism": "museum",
        }

        self.assertEqual(
            get_place_category(tags),
            "Museum",
        )

    def test_keeps_genuine_place_of_worship(self):
        tags = {
            "name": "Example Temple",
            "amenity": "place_of_worship",
        }

        self.assertEqual(
            get_place_category(tags),
            "Place of worship",
        )

    # ------------------------------------------
    # UNKNOWN CATEGORY FILTERING TESTS
    # ------------------------------------------

    @patch("planner.services.nearby_places.requests.post")
    def test_skips_places_with_unknown_categories(self, mock_post):
        data = {
            "elements": [
                self.valid_response["elements"][0],
                {
                    "type": "node",
                    "id": 456,
                    "lat": 17.3617,
                    "lon": 78.4748,
                    "tags": {
                        "name": "Unrelated Local Business",
                        "amenity": "yes",
                    },
                },
            ],
        }

        mock_post.return_value = self._mock_response(data)

        results = search_nearby_places(
            self.latitude,
            self.longitude,
        )

        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["name"], "Charminar")
