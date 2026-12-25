
from django.test import SimpleTestCase

from planner.services.activity_classifier import classify_activity


class ActivityClassifierTests(SimpleTestCase):

    def test_requested_food_is_preferred(self):
        result = classify_activity(
            "Enjoy a local food experience",
            "Include food and sightseeing.",
        )

        self.assertTrue(result["requested"])
        self.assertEqual(result["priority"], "preferred")
        self.assertEqual(result["category"], "food")

    def test_requested_sightseeing_is_preferred(self):
        result = classify_activity(
            "Explore a popular local attraction",
            "Include sightseeing.",
        )

        self.assertTrue(result["requested"])
        self.assertEqual(result["priority"], "preferred")

    def test_compulsory_dance_is_essential(self):
        result = classify_activity(
            "Enjoy a festive dance night",
            "Include food, sightseeing and dance. Dance is compulsory.",
        )

        self.assertTrue(result["requested"])
        self.assertEqual(result["priority"], "essential")
        self.assertEqual(result["category"], "leisure")

    def test_unrequested_activity_is_optional(self):
        result = classify_activity(
            "Visit a shopping mall",
            "Include food and sightseeing.",
        )

        self.assertFalse(result["requested"])
        self.assertEqual(result["priority"], "optional")

    def test_ai_optional_flag_does_not_override_user_request(self):
        result = classify_activity(
            "Enjoy a festive dance night",
            "Include dance.",
            optional=True,
        )

        self.assertTrue(result["requested"])
        self.assertEqual(result["priority"], "preferred")
        self.assertEqual(result["category"], "leisure")

    def test_invalid_activity_name(self):
        with self.assertRaises(ValueError):
            classify_activity(
                "",
                "Include food.",
            )

    # --------------------------------------------------
    # SHOPPING REQUEST REGRESSION TESTS
    # --------------------------------------------------

    def test_requested_shopping_overrides_ai_optional_flag(self):
        result = classify_activity(
            activity_name="Laad Bazaar Shopping",
            user_message=(
                "Include Charminar, nearby shopping, "
                "and Hussain Sagar."
            ),
            optional=True,
        )

        self.assertTrue(result["requested"])
        self.assertEqual(result["priority"], "preferred")
        self.assertEqual(result["category"], "shopping")

    def test_unrequested_optional_shopping_remains_optional(self):
        result = classify_activity(
            activity_name="Laad Bazaar Shopping",
            user_message="Visit Charminar and Hussain Sagar.",
            optional=True,
        )

        self.assertFalse(result["requested"])
        self.assertEqual(result["priority"], "optional")

    def test_requested_essential_shopping_is_essential(self):
        result = classify_activity(
            activity_name="Laad Bazaar Shopping",
            user_message="Shopping is essential for this trip.",
            optional=True,
        )

        self.assertTrue(result["requested"])
        self.assertEqual(result["priority"], "essential")
        self.assertEqual(result["category"], "shopping")

    # --------------------------------------------------
    # RELAXING WEEKEND REGRESSION TEST
    # --------------------------------------------------

    def test_relaxing_weekend_does_not_request_dance(self):
        result = classify_activity(
            activity_name="Enjoy a festive dance night",
            user_message="Plan a relaxing weekend.",
            optional=True,
        )

        self.assertFalse(result["requested"])
        self.assertEqual(result["priority"], "optional")
        self.assertEqual(result["score"], 10)
        self.assertEqual(result["category"], "leisure")

    # --------------------------------------------------
    # NEW MOVIE CLASSIFICATION TESTS
    # --------------------------------------------------

    def test_requested_movie_is_preferred(self):
        result = classify_activity(
            "Watch a movie at the cinema",
            "Plan a movie outing.",
        )

        self.assertTrue(result["requested"])
        self.assertEqual(result["priority"], "preferred")
        self.assertEqual(result["category"], "event")

    def test_requested_cinema_is_preferred(self):
        result = classify_activity(
            "Enjoy a cinema experience",
            "Include cinema in my outing.",
        )

        self.assertTrue(result["requested"])
        self.assertEqual(result["priority"], "preferred")

    # --------------------------------------------------
    # NAMED PLACE REGRESSION TEST
    # --------------------------------------------------

    def test_named_charminar_is_requested(self):
        result = classify_activity(
            "Visit Charminar",
            "Visit Charminar.",
        )

        self.assertTrue(result["requested"])
        self.assertEqual(result["priority"], "preferred")
        self.assertEqual(result["category"], "sightseeing")

    # --------------------------------------------------
    # NEGATIVE REQUEST REGRESSION TEST
    # --------------------------------------------------

    def test_excluded_sightseeing_is_not_requested(self):
        result = classify_activity(
            "Explore a popular local attraction",
            "Plan dinner without sightseeing.",
        )

        self.assertFalse(result["requested"])
        self.assertEqual(result["priority"], "optional")

    # --------------------------------------------------
    # MOVIE ESSENTIAL PRIORITY TEST
    # --------------------------------------------------

    def test_compulsory_movie_is_essential(self):
        result = classify_activity(
            "Watch a movie at the cinema",
            "A movie is compulsory for this outing.",
        )

        self.assertTrue(result["requested"])
        self.assertEqual(result["priority"], "essential")