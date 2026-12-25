
import json

from unittest.mock import patch

from django.contrib.auth.models import User
from django.test import TestCase
from rest_framework.test import APIClient


class PlanTripAPITests(TestCase):

    def setUp(self):
        self.client = APIClient()
        self.url = "/api/plan/"

        self.user = User.objects.create_user(
            username="planneruser",
            password="TestPassword123!",
        )

        self.client.force_authenticate(user=self.user)

    def mock_ai_result(self, activities):
        return {
            "activities": activities,
            "planning_note": "AI itinerary generated.",
            "sources": ["hyderabad_travel.txt"],
            "retrieved_chunks": 2,
            "mode": "RAG + Gemini",
        }

    def test_unauthenticated_request_is_rejected(self):
        unauthenticated_client = APIClient()

        response = unauthenticated_client.post(
            self.url,
            {
                "destination": "Hyderabad",
                "budget": 2000,
                "trip_request": "Plan a Hyderabad trip.",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 401)

    @patch("planner.views.generate_ai_itinerary")
    def test_successful_ai_itinerary_uses_budget_optimizer(
        self,
        mock_generate,
    ):
        activities = [
            {
                "name": "Charminar sightseeing",
                "estimated_cost": 200,
                "cost_status": "verified",
                "requested": True,
                "priority": "preferred",
                "optional": False,
                "category": "sightseeing",
            },
            {
                "name": "Local food experience",
                "estimated_cost": 250,
                "cost_status": "verified",
                "requested": True,
                "priority": "preferred",
                "optional": False,
                "category": "food",
            },
        ]

        mock_generate.return_value = self.mock_ai_result(activities)

        response = self.client.post(
            self.url,
            {
                "destination": "Hyderabad",
                "budget": 1000,
                "interests": ["sightseeing", "food"],
                "trip_request": (
                    "Plan a Hyderabad trip with sightseeing and food."
                ),
            },
            format="json",
        )

        self.assertEqual(response.status_code, 200)

        result = response.json()

        self.assertEqual(result["status"], "success")
        self.assertEqual(result["destination"], "Hyderabad")
        self.assertEqual(result["budget"], 1000)

        # The optimizer should retain both requested activities.
        self.assertEqual(len(result["activities"]), 2)

        # Original AI-generated activities should also be preserved.
        self.assertEqual(len(result["generated_activities"]), 2)

        self.assertEqual(result["estimated_total"], 450)
        self.assertEqual(result["remaining_budget"], 550)
        self.assertFalse(result["requires_user_action"])

        # RAG metadata should remain available.
        self.assertEqual(
            result["sources"],
            ["hyderabad_travel.txt"],
        )
        self.assertEqual(result["retrieved_chunks"], 2)
        self.assertEqual(result["mode"], "RAG + Gemini")

        mock_generate.assert_called_once()

    @patch("planner.views.generate_ai_itinerary")
    def test_tmdb_movie_details_are_forwarded_to_ai_planner(
        self,
        mock_generate,
    ):
        activities = [
            {
                "name": "Movie screening",
                "estimated_cost": None,
                "cost_status": "unknown",
                "requested": True,
                "priority": "essential",
                "optional": False,
                "category": "movie",
            }
        ]

        mock_generate.return_value = self.mock_ai_result(activities)

        movie_details = {
            "id": 12345,
            "title": "Example Movie",
            "runtime": 145,
            "release_date": "2026-12-20",
            "genres": ["Drama", "Thriller"],
        }

        response = self.client.post(
            self.url,
            {
                "destination": "Hyderabad",
                "budget": 2000,
                "interests": ["food", "sightseeing"],
                "trip_request": "Plan an outing for Example Movie.",
                "movie_details": movie_details,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 200)

        mock_generate.assert_called_once()

        self.assertEqual(
            mock_generate.call_args.kwargs["movie_details"],
            movie_details,
        )

    @patch("planner.views.generate_ai_itinerary")
    def test_invalid_tmdb_movie_details_return_400(
        self,
        mock_generate,
    ):
        response = self.client.post(
            self.url,
            {
                "destination": "Hyderabad",
                "budget": 2000,
                "trip_request": "Plan a movie outing.",
                "movie_details": {
                    "id": 0,
                    "title": "Example Movie",
                    "runtime": 145,
                    "release_date": "2026-12-20",
                    "genres": ["Drama"],
                },
            },
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        mock_generate.assert_not_called()

    @patch("planner.views.generate_ai_itinerary")
    def test_unknown_requested_cost_requires_confirmation(
        self,
        mock_generate,
    ):
        activities = [
            {
                "name": "Dandiya dance night",
                "estimated_cost": None,
                "cost_status": "unknown",
                "requested": True,
                "priority": "preferred",
                "optional": False,
                "category": "dance",
            }
        ]

        mock_generate.return_value = self.mock_ai_result(activities)

        response = self.client.post(
            self.url,
            {
                "destination": "Hyderabad",
                "budget": 2000,
                "interests": ["dance", "cultural activities"],
                "trip_request": "Dandiya dance is compulsory.",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 200)

        result = response.json()

        self.assertEqual(
            result["status"],
            "needs_confirmation",
        )
        self.assertTrue(result["requires_user_action"])

        # The requested activity must not disappear.
        self.assertEqual(len(result["activities"]), 1)
        self.assertEqual(
            result["activities"][0]["name"],
            "Dandiya dance night",
        )
        self.assertIsNone(
            result["activities"][0]["estimated_cost"],
        )

        # Unknown required costs must not produce a misleading total.
        self.assertIsNone(result["estimated_total"])
        self.assertIsNone(result["remaining_budget"])

        self.assertIn("confirmation", result["message"].lower())

        mock_generate.assert_called_once()

    def test_invalid_budget_returns_400(self):
        response = self.client.post(
            self.url,
            {
                "destination": "Hyderabad",
                "budget": "invalid",
                "trip_request": "Plan a trip.",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 400)

    def test_missing_trip_request_returns_400(self):
        response = self.client.post(
            self.url,
            {
                "destination": "Hyderabad",
                "budget": 2000,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 400)

    def test_get_request_not_allowed(self):
        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 405)


class BudgetPlanAPITests(TestCase):

    def setUp(self):
        self.client = APIClient()
        self.url = "/api/plan/budget/"

        self.user = User.objects.create_user(
            username="testuser",
            password="TestPassword123!",
        )

        self.client.force_authenticate(user=self.user)

    def test_unauthenticated_request_is_rejected(self):
        unauthenticated_client = APIClient()

        response = unauthenticated_client.post(
            self.url,
            data=json.dumps({
                "user_message": "Plan a trip.",
                "activities": [],
                "budget": 500,
            }),
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 401)

    def test_valid_planning_request(self):
        payload = {
            "user_message": "Dandiya night is compulsory.",
            "activities": [
                {
                    "name": "Dandiya night",
                    "estimated_cost": 300,
                },
                {
                    "name": "Cafe visit",
                    "estimated_cost": 150,
                    "optional": True,
                },
            ],
            "budget": 500,
        }

        response = self.client.post(
            self.url,
            data=json.dumps(payload),
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 200)

        result = response.json()

        self.assertEqual(result["status"], "success")
        self.assertEqual(result["estimated_total"], 450)

    def test_invalid_json(self):
        response = self.client.post(
            self.url,
            data="{invalid json}",
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 400)

    def test_invalid_budget_returns_400(self):
        payload = {
            "user_message": "Plan a trip.",
            "activities": [],
            "budget": "invalid",
        }

        response = self.client.post(
            self.url,
            data=json.dumps(payload),
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 400)

    def test_invalid_activities_returns_400(self):
        payload = {
            "user_message": "Plan a trip.",
            "activities": "food and sightseeing",
            "budget": 1000,
        }

        response = self.client.post(
            self.url,
            data=json.dumps(payload),
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 400)

    def test_unknown_requested_cost_returns_confirmation(self):
        payload = {
            "user_message": "Include dance.",
            "activities": [
                {
                    "name": "Enjoy a festive dance night",
                    "estimated_cost": None,
                    "cost_status": "unknown",
                    "optional": False,
                }
            ],
            "budget": 1000,
        }

        response = self.client.post(
            self.url,
            data=json.dumps(payload),
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 200)

        result = response.json()

        self.assertEqual(
            result["status"],
            "needs_confirmation",
        )
        self.assertTrue(result["requires_user_action"])

    def test_missing_budget(self):
        payload = {
            "user_message": "Plan a Hyderabad trip.",
            "activities": [],
        }

        response = self.client.post(
            self.url,
            data=json.dumps(payload),
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 400)

    def test_get_request_not_allowed(self):
        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 405)


class TripCompanionAPITests(TestCase):

    def setUp(self):
        self.client = APIClient()
        self.url = "/api/companion/chat/"

        self.user = User.objects.create_user(
            username="chatuser",
            password="TestPassword123!",
        )

        self.client.force_authenticate(user=self.user)

    def test_unauthenticated_request_is_rejected(self):
        unauthenticated_client = APIClient()

        response = unauthenticated_client.post(
            self.url,
            {"message": "Plan a Hyderabad trip."},
            format="json",
        )

        self.assertEqual(response.status_code, 401)

    def test_empty_message_is_rejected(self):
        response = self.client.post(
            self.url,
            {"message": "   "},
            format="json",
        )

        self.assertEqual(response.status_code, 400)

    @patch("planner.api_views.generate_rag_response")
    def test_successful_rag_response(self, mock_generate):
        mock_generate.return_value = {
            "answer": "Charminar is a historic monument.",
            "sources": ["hyderabad_travel.txt"],
            "retrieved_chunks": 2,
            "mode": "RAG",
        }

        response = self.client.post(
            self.url,
            {"message": "Tell me about Charminar."},
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.data["mode"],
            "RAG",
        )
        self.assertEqual(
            response.data["source"],
            "RAG + Gemini AI",
        )

        mock_generate.assert_called_once()

    @patch("planner.api_views.generate_rag_response")
    def test_fallback_response(self, mock_generate):
        mock_generate.return_value = {
            "answer": "No relevant travel information found.",
            "sources": [],
            "retrieved_chunks": 0,
            "mode": "FALLBACK",
        }

        response = self.client.post(
            self.url,
            {"message": "Explain backpropagation."},
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.data["mode"],
            "FALLBACK",
        )
        self.assertEqual(
            response.data["source"],
            "Knowledge Base Fallback",
        )
        self.assertEqual(
            response.data["retrieved_chunks"],
            0,
        )

    @patch(
        "planner.api_views.generate_rag_response",
        side_effect=RuntimeError("Gemini unavailable"),
    )
    def test_gemini_service_failure(self, mock_generate):
        response = self.client.post(
            self.url,
            {"message": "Plan a Hyderabad trip."},
            format="json",
        )

        self.assertEqual(response.status_code, 503)
        self.assertEqual(
            response.data["code"],
            "AI_SERVICE_UNAVAILABLE",
        )

    @patch(
        "planner.api_views.generate_rag_response",
        side_effect=Exception("Unexpected error"),
    )
    def test_unexpected_service_error(self, mock_generate):
        response = self.client.post(
            self.url,
            {"message": "Plan a Hyderabad trip."},
            format="json",
        )

        self.assertEqual(response.status_code, 500)
        self.assertEqual(
            response.data["code"],
            "INTERNAL_SERVER_ERROR",
        )
