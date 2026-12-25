
from django.test import SimpleTestCase

from planner.services.budget_optimizer import optimize_budget


class BudgetOptimizerTests(SimpleTestCase):

    # --------------------------------------------------
    # ORIGINAL TESTS
    # --------------------------------------------------

    def test_all_activities_fit(self):
        activities = [
            {
                "name": "Charminar",
                "priority": "essential",
                "estimated_cost": 100,
            },
            {
                "name": "Food",
                "priority": "preferred",
                "estimated_cost": 200,
            },
        ]

        result = optimize_budget(activities, 500)

        self.assertEqual(result["status"], "success")
        self.assertEqual(result["estimated_total"], 300)

    def test_essential_activities_exceed_budget(self):
        activities = [
            {
                "name": "Dandiya",
                "priority": "essential",
                "estimated_cost": 800,
            },
        ]

        result = optimize_budget(activities, 500)

        self.assertEqual(result["status"], "needs_confirmation")
        self.assertTrue(result["requires_user_action"])

    def test_preferred_activity_selected_within_budget(self):
        activities = [
            {
                "name": "Charminar",
                "priority": "preferred",
                "estimated_cost": 200,
            },
            {
                "name": "Museum",
                "priority": "preferred",
                "estimated_cost": 300,
            },
        ]

        result = optimize_budget(activities, 500)

        self.assertEqual(len(result["activities"]), 2)

    def test_unknown_optional_activity_excluded(self):
        activities = [
            {
                "name": "Food festival",
                "priority": "optional",
                "estimated_cost": None,
                "cost_status": "unknown",
            },
        ]

        result = optimize_budget(activities, 500)

        self.assertEqual(len(result["activities"]), 0)
        self.assertEqual(len(result["excluded_activities"]), 1)

    def test_invalid_budget(self):
        with self.assertRaises(ValueError):
            optimize_budget([], 0)

    def test_budget_never_exceeded(self):
        activities = [
            {
                "name": "Activity A",
                "priority": "preferred",
                "estimated_cost": 400,
            },
            {
                "name": "Activity B",
                "priority": "preferred",
                "estimated_cost": 300,
            },
        ]

        result = optimize_budget(activities, 500)

        self.assertLessEqual(result["estimated_total"], 500)

    # --------------------------------------------------
    # REGRESSION TESTS
    # --------------------------------------------------

    def test_requested_activities_are_not_silently_removed(self):
        activities = [
            {
                "name": "Food experience",
                "priority": "preferred",
                "estimated_cost": 600,
                "cost_status": "estimated",
                "requested": True,
            },
            {
                "name": "Sightseeing",
                "priority": "preferred",
                "estimated_cost": 500,
                "cost_status": "estimated",
                "requested": True,
            },
        ]

        result = optimize_budget(activities, 1000)

        self.assertEqual(result["status"], "needs_confirmation")
        self.assertTrue(result["requires_user_action"])
        self.assertEqual(result["estimated_total"], 1100)

    def test_requested_unknown_price_requires_confirmation(self):
        activities = [
            {
                "name": "Dance experience",
                "priority": "preferred",
                "estimated_cost": None,
                "cost_status": "unknown",
                "requested": True,
            },
        ]

        result = optimize_budget(activities, 1000)

        self.assertEqual(result["status"], "needs_confirmation")
        self.assertTrue(result["requires_user_action"])
        self.assertIsNone(result["estimated_total"])

    def test_duplicate_activity_names_are_handled_correctly(self):
        activities = [
            {
                "name": "Local experience",
                "priority": "preferred",
                "estimated_cost": 400,
                "cost_status": "estimated",
            },
            {
                "name": "Local experience",
                "priority": "preferred",
                "estimated_cost": 300,
                "cost_status": "estimated",
            },
        ]

        result = optimize_budget(activities, 400)

        self.assertEqual(result["status"], "success")
        self.assertEqual(len(result["activities"]), 1)
        self.assertEqual(result["estimated_total"], 300)
        self.assertEqual(len(result["excluded_activities"]), 1)

    def test_nan_budget_is_rejected(self):
        with self.assertRaises(ValueError):
            optimize_budget([], float("nan"))

    def test_unknown_requested_activity_remains_visible(self):
        activities = [
            {
                "name": "Garba dance experience",
                "priority": "preferred",
                "estimated_cost": None,
                "cost_status": "unknown",
                "requested": True,
            },
        ]

        result = optimize_budget(activities, 1000)

        self.assertEqual(result["status"], "needs_confirmation")
        self.assertTrue(result["requires_user_action"])
        self.assertEqual(len(result["activities"]), 1)

        self.assertEqual(
            result["activities"][0]["name"],
            "Garba dance experience",
        )

        self.assertIsNone(
            result["activities"][0]["estimated_cost"]
        )

        self.assertIsNone(result["estimated_total"])

    
    def test_known_non_required_activities_are_not_lost_when_required_price_is_unknown(self):
        activities = [
            {
                "name": "Movie",
                "priority": "preferred",
                "estimated_cost": None,
                "cost_status": "unknown",
                "requested": True,
            },
            {
                "name": "Cafe",
                "priority": "preferred",
                "estimated_cost": 300,
                "cost_status": "estimated",
            },
            {
                "name": "Shopping",
                "priority": "optional",
                "estimated_cost": 200,
                "cost_status": "estimated",
            },
        ]

        result = optimize_budget(activities, 1000)

        self.assertEqual(
            result["status"],
            "needs_confirmation",
        )

        self.assertIsNone(result["estimated_total"])

        # The required movie must remain visible.
        selected_names = [
            activity["name"]
            for activity in result["activities"]
        ]
        self.assertIn("Movie", selected_names)

        # Other known activities must not silently disappear.
        excluded_names = [
            activity["name"]
            for activity in result["excluded_activities"]
        ]

        self.assertIn("Cafe", excluded_names)
        self.assertIn("Shopping", excluded_names)

        # Their exclusion must be explained.
        for activity in result["excluded_activities"]:
            if activity["name"] in {"Cafe", "Shopping"}:
                self.assertIn("reason", activity)
                self.assertTrue(activity["reason"])


    # --------------------------------------------------
    # ADDITIONAL BUDGET SAFETY TESTS
    # --------------------------------------------------

    def test_requested_optional_activity_is_not_silently_removed(self):
        activities = [
            {
                "name": "Movie experience",
                "priority": "optional",
                "estimated_cost": 800,
                "cost_status": "estimated",
                "requested": True,
            },
        ]

        result = optimize_budget(activities, 500)

        self.assertEqual(result["status"], "needs_confirmation")
        self.assertTrue(result["requires_user_action"])
        self.assertEqual(len(result["activities"]), 1)

    def test_unknown_cost_with_invalid_numeric_value_is_rejected(self):
        activities = [
            {
                "name": "Dinner",
                "priority": "preferred",
                "estimated_cost": float("nan"),
                "cost_status": "unknown",
                "requested": True,
            },
        ]

        with self.assertRaises(ValueError):
            optimize_budget(activities, 1000)

    def test_original_activity_order_is_preserved(self):
        activities = [
            {
                "name": "Cafe",
                "priority": "optional",
                "estimated_cost": 100,
                "cost_status": "estimated",
            },
            {
                "name": "Movie",
                "priority": "preferred",
                "estimated_cost": 200,
                "cost_status": "estimated",
                "requested": True,
            },
            {
                "name": "Dinner",
                "priority": "essential",
                "estimated_cost": 300,
                "cost_status": "estimated",
            },
        ]

        result = optimize_budget(activities, 1000)

        names = [
            activity["name"]
            for activity in result["activities"]
        ]

        self.assertEqual(
            names,
            ["Cafe", "Movie", "Dinner"],
        )
