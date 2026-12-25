
from django.test import SimpleTestCase

from planner.services.planning_service import create_plan


class PlanningServiceTests(SimpleTestCase):

    def setUp(self):
        self.activities = [
            {
                "name": "Enjoy a local food experience",
                "estimated_cost": 400,
                "cost_status": "estimated",
                "optional": False,
            },
            {
                "name": "Explore a popular local attraction",
                "estimated_cost": 300,
                "cost_status": "estimated",
                "optional": False,
            },
            {
                "name": "Enjoy a festive dance night",
                "estimated_cost": 500,
                "cost_status": "estimated",
                "optional": False,
            },
        ]

    def test_classifies_requested_activities(self):
        result = create_plan(
            "Include food, sightseeing and dance. Dance is compulsory.",
            self.activities,
            2000,
        )

        classified = result["requested_activities"]

        self.assertEqual(classified[0]["priority"], "preferred")
        self.assertEqual(classified[1]["priority"], "preferred")
        self.assertEqual(classified[2]["priority"], "essential")

    def test_preserves_activity_categories(self):
        result = create_plan(
            "Include food, sightseeing and dance.",
            self.activities,
            2000,
        )

        categories = {
            item["category"]
            for item in result["requested_activities"]
        }

        self.assertEqual(
            categories,
            {"food", "sightseeing", "leisure"},
        )

    def test_preserves_cost_information(self):
        result = create_plan(
            "Include food, sightseeing and dance.",
            self.activities,
            2000,
        )

        classified = result["requested_activities"]

        self.assertEqual(classified[0]["estimated_cost"], 400)
        self.assertEqual(classified[0]["cost_status"], "estimated")
        self.assertEqual(classified[1]["estimated_cost"], 300)
        self.assertEqual(classified[2]["estimated_cost"], 500)

    def test_requested_unknown_price_requires_confirmation(self):
        activities = [
            {
                "name": "Enjoy a festive dance night",
                "estimated_cost": None,
                "cost_status": "unknown",
                "optional": False,
            }
        ]

        result = create_plan(
            "Include dance.",
            activities,
            1000,
        )

        self.assertEqual(result["status"], "needs_confirmation")
        self.assertTrue(result["requires_user_action"])
        self.assertIsNone(result["estimated_total"])

    def test_requested_activities_exceeding_budget_require_confirmation(self):
        activities = [
            {
                "name": "Enjoy a local food experience",
                "estimated_cost": 600,
                "cost_status": "estimated",
                "optional": False,
            },
            {
                "name": "Explore a popular local attraction",
                "estimated_cost": 500,
                "cost_status": "estimated",
                "optional": False,
            },
        ]

        result = create_plan(
            "Include food and sightseeing.",
            activities,
            1000,
        )

        self.assertEqual(result["status"], "needs_confirmation")
        self.assertTrue(result["requires_user_action"])
        self.assertEqual(result["estimated_total"], 1100)

    def test_preserves_original_activity_metadata(self):
        activities = [
            {
                "name": "Enjoy a local food experience",
                "estimated_cost": 400,
                "cost_status": "estimated",
                "optional": False,
                "location": "Hyderabad",
                "source": "user",
            }
        ]

        result = create_plan(
            "Include food.",
            activities,
            1000,
        )

        item = result["requested_activities"][0]

        self.assertEqual(item["location"], "Hyderabad")
        self.assertEqual(item["source"], "user")

    def test_preserves_ai_requested_activity(self):
        activities = [
            {
                "name": "Cultural programme",
                "estimated_cost": None,
                "cost_status": "unknown",
                "optional": False,
                "requested": True,
                "priority": "preferred",
                "requested_category": "cultural",
            },
        ]

        result = create_plan(
            "Plan a relaxing weekend.",
            activities,
            1000,
        )

        item = result["requested_activities"][0]

        self.assertTrue(item["requested"])
        self.assertEqual(item["priority"], "preferred")
        self.assertEqual(item["requested_category"], "cultural")

        self.assertEqual(result["status"], "needs_confirmation")
        self.assertEqual(len(result["activities"]), 1)

        self.assertIsNone(
            result["activities"][0]["estimated_cost"]
        )

    def test_optional_activity_remains_optional(self):
        activities = [
            {
                "name": "Enjoy a festive dance night",
                "estimated_cost": 500,
                "optional": True,
            }
        ]

        result = create_plan(
            "Plan a relaxing weekend.",
            activities,
            1000,
        )

        # Optional activities must not appear as requested.
        self.assertEqual(result["requested_activities"], [])

    def test_rejects_invalid_activity(self):
        with self.assertRaises(ValueError):
            create_plan(
                "Include food.",
                [{"name": ""}],
                1000,
            )

    def test_rejects_invalid_activities_list(self):
        with self.assertRaises(TypeError):
            create_plan(
                "Include food.",
                "food",
                1000,
            )
