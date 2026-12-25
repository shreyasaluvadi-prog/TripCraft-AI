
from unittest.mock import Mock, patch

from django.core.cache import cache
from django.test import SimpleTestCase
from rest_framework.test import APIClient

from planner.services.food_places import (
    add_food_place,
    calculate_distance_metres,
    get_food_category,
    get_food_cache_key,
    normalize_food_name,
    search_food_places,
)


class FoodPlacesServiceTests(SimpleTestCase):

    def setUp(self):
        cache.clear()

        self.latitude = 17.3616
        self.longitude = 78.4747

    def tearDown(self):
        cache.clear()

    def test_detects_restaurant(self):
        self.assertEqual(
            get_food_category({"amenity": "restaurant"}),
            "Restaurant",
        )

    def test_detects_cafe(self):
        self.assertEqual(
            get_food_category({"amenity": "cafe"}),
            "Café",
        )

    def test_detects_fast_food(self):
        self.assertEqual(
            get_food_category({"amenity": "fast_food"}),
            "Fast food",
        )

    def test_detects_food_court(self):
        self.assertEqual(
            get_food_category({"amenity": "food_court"}),
            "Food court",
        )

    def test_detects_bakery(self):
        self.assertEqual(
            get_food_category({"shop": "bakery"}),
            "Bakery",
        )

    def test_detects_ice_cream_shop(self):
        self.assertEqual(
            get_food_category({"shop": "ice_cream"}),
            "Ice cream shop",
        )

    def test_rejects_non_food_category(self):
        self.assertIsNone(
            get_food_category({"amenity": "place_of_worship"})
        )

    def test_rejects_invalid_tags(self):
        self.assertIsNone(get_food_category(None))

    def test_normalizes_food_name(self):
        self.assertEqual(
            normalize_food_name("  Café   Aroma! "),
            "café aroma",
        )

    def test_calculates_zero_distance(self):
        distance = calculate_distance_metres(
            self.latitude,
            self.longitude,
            self.latitude,
            self.longitude,
        )

        self.assertEqual(distance, 0)

    def test_removes_duplicate_food_places(self):
        results = []

        first = {
            "name": "Cafe Aroma",
            "latitude": self.latitude,
            "longitude": self.longitude,
        }

        duplicate = {
            "name": "CAFE AROMA!",
            "latitude": self.latitude,
            "longitude": self.longitude,
        }

        add_food_place(results, first)
        add_food_place(results, duplicate)

        self.assertEqual(len(results), 1)

    def test_keeps_same_name_places_far_apart(self):
        results = []

        first = {
            "name": "Cafe Aroma",
            "latitude": self.latitude,
            "longitude": self.longitude,
        }

        second = {
            "name": "Cafe Aroma",
            "latitude": 17.3700,
            "longitude": 78.4800,
        }

        add_food_place(results, first)
        add_food_place(results, second)

        self.assertEqual(len(results), 2)

    def test_food_cache_key_is_separate(self):
        key = get_food_cache_key(
            self.latitude,
            self.longitude,
            1500,
            "restaurant",
        )

        self.assertTrue(key.startswith("food_places:v1:"))
        self.assertIn("restaurant", key)

    def test_rejects_invalid_coordinates(self):
        with self.assertRaises(ValueError):
            search_food_places(
                latitude=100,
                longitude=self.longitude,
            )

    def test_rejects_boolean_coordinates(self):
        with self.assertRaises(ValueError):
            search_food_places(
                latitude=True,
                longitude=self.longitude,
            )

    def test_rejects_invalid_radius(self):
        with self.assertRaises(ValueError):
            search_food_places(
                latitude=self.latitude,
                longitude=self.longitude,
                radius=6000,
            )

    def test_rejects_unsupported_category(self):
        with self.assertRaisesMessage(
            ValueError,
            "Unsupported food category.",
        ):
            search_food_places(
                latitude=self.latitude,
                longitude=self.longitude,
                category="monument",
            )

    def test_returns_normalized_food_results(self):
        response_data = {
            "elements": [
                {
                    "type": "node",
                    "id": 123,
                    "lat": self.latitude,
                    "lon": self.longitude,
                    "tags": {
                        "name": "Cafe Aroma",
                        "amenity": "cafe",
                        "cuisine": "indian",
                        "opening_hours": "Mo-Su 09:00-22:00",
                    },
                }
            ]
        }

        mock_response = Mock()
        mock_response.json.return_value = response_data
        mock_response.raise_for_status.return_value = None

        with patch(
            "planner.services.food_places.requests.post",
            return_value=mock_response,
        ):
            results = search_food_places(
                self.latitude,
                self.longitude,
            )

        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["name"], "Cafe Aroma")
        self.assertEqual(results[0]["category"], "Café")
        self.assertEqual(results[0]["cuisine"], "indian")
        self.assertEqual(results[0]["price_status"], "unavailable")
        self.assertIsNone(results[0]["price"])

    def test_filters_results_by_category(self):
        response_data = {
            "elements": [
                {
                    "type": "node",
                    "id": 1,
                    "lat": self.latitude,
                    "lon": self.longitude,
                    "tags": {
                        "name": "Cafe Aroma",
                        "amenity": "cafe",
                    },
                },
                {
                    "type": "node",
                    "id": 2,
                    "lat": self.latitude,
                    "lon": self.longitude,
                    "tags": {
                        "name": "Local Restaurant",
                        "amenity": "restaurant",
                    },
                },
            ]
        }

        mock_response = Mock()
        mock_response.json.return_value = response_data
        mock_response.raise_for_status.return_value = None

        with patch(
            "planner.services.food_places.requests.post",
            return_value=mock_response,
        ):
            results = search_food_places(
                self.latitude,
                self.longitude,
                category="cafe",
            )

        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["name"], "Cafe Aroma")

    def test_uses_cached_results(self):
        expected = [{"name": "Cached Cafe"}]

        key = get_food_cache_key(
            self.latitude,
            self.longitude,
            1500,
            None,
        )

        cache.set(key, expected, 300)

        with patch(
            "planner.services.food_places.requests.post"
        ) as mock_post:
            results = search_food_places(
                self.latitude,
                self.longitude,
            )

        self.assertEqual(results, expected)
        mock_post.assert_not_called()

    def test_handles_overpass_request_failure(self):
        import requests

        with patch(
            "planner.services.food_places.requests.post",
            side_effect=requests.ConnectionError("Unavailable"),
        ):
            with self.assertRaisesMessage(
                RuntimeError,
                "Unable to retrieve nearby food places right now.",
            ):
                search_food_places(
                    self.latitude,
                    self.longitude,
                )


class FoodPlacesAPITests(SimpleTestCase):

    def setUp(self):
        self.client = APIClient()
        self.url = "/api/places/food/"

    def test_returns_successful_food_search(self):
        expected = [
            {
                "name": "Cafe Aroma",
                "category": "Café",
            }
        ]

        with patch(
            "planner.food_places_views.search_food_places",
            return_value=expected,
        ):
            response = self.client.get(
                self.url,
                {
                    "latitude": "17.3616",
                    "longitude": "78.4747",
                },
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"], expected)

    def test_rejects_missing_coordinates(self):
        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 400)

    def test_rejects_invalid_coordinates(self):
        response = self.client.get(
            self.url,
            {
                "latitude": "invalid",
                "longitude": "78.4747",
            },
        )

        self.assertEqual(response.status_code, 400)

    def test_rejects_out_of_range_coordinates(self):
        response = self.client.get(
            self.url,
            {
                "latitude": "100",
                "longitude": "78.4747",
            },
        )

        self.assertEqual(response.status_code, 400)

    def test_rejects_unsupported_category(self):
        with patch(
            "planner.food_places_views.search_food_places",
            side_effect=ValueError("Unsupported food category."),
        ):
            response = self.client.get(
                self.url,
                {
                    "latitude": "17.3616",
                    "longitude": "78.4747",
                    "category": "monument",
                },
            )

        self.assertEqual(response.status_code, 400)

    def test_returns_502_when_food_service_fails(self):
        with patch(
            "planner.food_places_views.search_food_places",
            side_effect=RuntimeError("Overpass unavailable"),
        ):
            response = self.client.get(
                self.url,
                {
                    "latitude": "17.3616",
                    "longitude": "78.4747",
                },
            )

        self.assertEqual(response.status_code, 502)
