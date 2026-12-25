
from unittest.mock import Mock, patch

from django.test import SimpleTestCase, override_settings

from planner.services.event_service import (
    search_events,
    calculate_distance_km,
    clean_event_description,
    format_event_datetime,
)


@override_settings(PREDICTHQ_API_TOKEN="test-token")
class EventServiceTests(SimpleTestCase):

    def setUp(self):
        self.latitude = 17.3850
        self.longitude = 78.4867

        self.valid_response = {
            "count": 1,
            "results": [
                {
                    "id": "event-123",
                    "title": "Hyderabad Music Festival",
                    "description": "A live music event.",
                    "category": "concerts",
                    "start": "2027-01-10T18:00:00Z",
                    "end": "2027-01-10T22:00:00Z",
                    "geo": {
                        "address": {
                            "name": "HITEX Exhibition Centre",
                            "formatted_address": "Hyderabad, Telangana",
                            "locality": "Hyderabad",
                        }
                    },
                    "location": [78.4867, 17.3850],
                }
            ],
        }

    @patch("planner.services.event_service.requests.get")
    def test_returns_nearby_events(self, mock_get):
        mock_response = Mock()
        mock_response.json.return_value = self.valid_response
        mock_get.return_value = mock_response

        result = search_events(
            self.latitude,
            self.longitude,
        )

        self.assertEqual(result["count"], 1)
        self.assertEqual(len(result["events"]), 1)
        self.assertEqual(
            result["events"][0]["title"],
            "Hyderabad Music Festival",
        )
        self.assertEqual(
            result["events"][0]["venue"],
            "HITEX Exhibition Centre",
        )
        self.assertEqual(result["source"], "PredictHQ")

        mock_get.assert_called_once()

    
    def test_calculates_distance_in_kilometres(self):
        distance = calculate_distance_km(
            0, 0,
            0, 1,
        )

        self.assertAlmostEqual(
            distance,
            111.19,
            delta=0.1,
        )

    @patch("planner.services.event_service.requests.get")
    def test_keeps_events_inside_requested_radius(self, mock_get):
        mock_response = Mock()
        mock_response.json.return_value = self.valid_response
        mock_get.return_value = mock_response

        result = search_events(
            self.latitude,
            self.longitude,
            radius_km=25,
        )

        self.assertEqual(result["count"], 1)
        self.assertEqual(len(result["events"]), 1)
        self.assertLessEqual(
            result["events"][0]["distance_km"],
            25,
        )

    @patch("planner.services.event_service.requests.get")
    def test_excludes_events_outside_requested_radius(self, mock_get):
        outside_event = {
            **self.valid_response["results"][0],
            "id": "event-outside",
            "title": "Distant Music Festival",
            "location": [78.8, 17.3850],
        }

        mock_response = Mock()
        mock_response.json.return_value = {
            "count": 1,
            "results": [outside_event],
        }
        mock_get.return_value = mock_response

        result = search_events(
            self.latitude,
            self.longitude,
            radius_km=25,
        )

        self.assertEqual(result["count"], 0)
        self.assertEqual(result["events"], [])

    @patch("planner.services.event_service.requests.get")
    def test_count_matches_events_after_radius_filtering(self, mock_get):
        outside_event = {
            **self.valid_response["results"][0],
            "id": "event-outside",
            "title": "Distant Music Festival",
            "location": [78.8, 17.3850],
        }

        mock_response = Mock()
        mock_response.json.return_value = {
            "count": 2,
            "results": [
                self.valid_response["results"][0],
                outside_event,
            ],
        }
        mock_get.return_value = mock_response

        result = search_events(
            self.latitude,
            self.longitude,
            radius_km=25,
        )

        self.assertEqual(result["count"], 1)
        self.assertEqual(len(result["events"]), 1)
        self.assertEqual(
            result["events"][0]["title"],
            "Hyderabad Music Festival",
        )


    @patch("planner.services.event_service.requests.get")
    def test_sends_authorization_header(self, mock_get):
        mock_response = Mock()
        mock_response.json.return_value = {
            "count": 0,
            "results": [],
        }
        mock_get.return_value = mock_response

        search_events(
            self.latitude,
            self.longitude,
        )

        headers = mock_get.call_args.kwargs["headers"]

        self.assertEqual(
            headers["Authorization"],
            "Bearer test-token",
        )

    @patch("planner.services.event_service.requests.get")
    def test_returns_empty_event_list(self, mock_get):
        mock_response = Mock()
        mock_response.json.return_value = {
            "count": 0,
            "results": [],
        }
        mock_get.return_value = mock_response

        result = search_events(
            self.latitude,
            self.longitude,
        )

        self.assertEqual(result["events"], [])
        self.assertEqual(result["count"], 0)

    @patch("planner.services.event_service.requests.get")
    def test_skips_malformed_event_records(self, mock_get):
        mock_response = Mock()
        mock_response.json.return_value = {
            "count": 2,
            "results": [
                None,
                {"title": ""},
                self.valid_response["results"][0],
            ],
        }
        mock_get.return_value = mock_response

        result = search_events(
            self.latitude,
            self.longitude,
        )

        self.assertEqual(len(result["events"]), 1)

    def test_rejects_invalid_latitude(self):
        with self.assertRaises(ValueError):
            search_events(100, self.longitude)

    def test_rejects_invalid_longitude(self):
        with self.assertRaises(ValueError):
            search_events(self.latitude, 200)

    def test_rejects_boolean_coordinates(self):
        with self.assertRaises(ValueError):
            search_events(True, self.longitude)

    def test_rejects_invalid_radius(self):
        with self.assertRaises(ValueError):
            search_events(
                self.latitude,
                self.longitude,
                radius_km=0,
            )

    def test_rejects_invalid_days(self):
        with self.assertRaises(ValueError):
            search_events(
                self.latitude,
                self.longitude,
                days=100,
            )

    def test_rejects_invalid_category(self):
        with self.assertRaises(ValueError):
            search_events(
                self.latitude,
                self.longitude,
                category="invalid-category",
            )

    @override_settings(PREDICTHQ_API_TOKEN="")
    def test_rejects_missing_api_token(self):
        with self.assertRaisesMessage(
            RuntimeError,
            "PredictHQ API token is not configured.",
        ):
            search_events(
                self.latitude,
                self.longitude,
            )

    @patch("planner.services.event_service.requests.get")
    def test_handles_api_request_failure(self, mock_get):
        import requests

        mock_get.side_effect = requests.ConnectionError(
            "PredictHQ unavailable"
        )

        with self.assertRaisesMessage(
            RuntimeError,
            "Unable to retrieve events from PredictHQ.",
        ):
            search_events(
                self.latitude,
                self.longitude,
            )

    @patch("planner.services.event_service.requests.get")
    def test_handles_invalid_json_response(self, mock_get):
        mock_response = Mock()
        mock_response.raise_for_status.return_value = None
        mock_response.json.side_effect = ValueError(
            "Invalid JSON"
        )
        mock_get.return_value = mock_response

        with self.assertRaisesMessage(
            RuntimeError,
            "PredictHQ returned an invalid JSON response.",
        ):
            search_events(
                self.latitude,
                self.longitude,
            )

    @patch("planner.services.event_service.requests.get")
    def test_rejects_unexpected_response_structure(self, mock_get):
        mock_response = Mock()
        mock_response.json.return_value = []
        mock_get.return_value = mock_response

        with self.assertRaisesMessage(
            RuntimeError,
            "Unexpected response from PredictHQ.",
        ):
            search_events(
                self.latitude,
                self.longitude,
            )

    def test_cleans_predicthq_description_prefix(self):
        result = clean_event_description(
            "Sourced from predicthq.com - A music festival."
        )

        self.assertEqual(result, "A music festival.")

    def test_returns_none_for_empty_description(self):
        self.assertIsNone(clean_event_description(" "))

    def test_converts_utc_datetime_to_ist(self):
        result = format_event_datetime(
            "2027-01-10T18:00:00Z"
        )

        self.assertEqual(
            result["ist"],
            "2027-01-10T23:30:00+05:30",
        )
        self.assertEqual(result["date"], "10 Jan 2027")
        self.assertEqual(result["time"], "11:30 PM IST")

    def test_handles_missing_event_datetime(self):
        result = format_event_datetime(None)

        self.assertEqual(
            result,
            {
                "ist": None,
                "date": None,
                "time": None,
            },
        )

    def test_handles_invalid_event_datetime(self):
        result = format_event_datetime("invalid-date")

        self.assertEqual(result["ist"], None)
        self.assertEqual(result["date"], None)
        self.assertEqual(result["time"], None)
