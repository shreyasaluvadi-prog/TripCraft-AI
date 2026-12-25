
import json
from unittest.mock import patch

from django.test import SimpleTestCase

from planner.services.ai_trip_planner import (
    generate_ai_itinerary,
    _extract_json,
    _build_planning_note,
    _detect_requested_categories,
    _add_missing_category_activities,
    _activity_matches_category,
    _apply_movie_outing_labels,
)


# ==================================================
# AI TRIP PLANNER TESTS
# ==================================================

class AITripPlannerTests(SimpleTestCase):

    def setUp(self):
        self.destination = "Hyderabad"
        self.budget = 2000
        self.trip_request = "Plan a food and sightseeing trip"

        self.valid_activity = {
            "name": "Visit Charminar",
            "time": "10:00 AM",
            "estimated_cost": 50,
            "type": "sightseeing",
            "cost_status": "estimated",
            "optional": False,
            "priority": "essential",
            "reason": "Explore a famous landmark",
        }

        self.valid_gemini_response = {
            "activities": [self.valid_activity],
            "planning_note": "Enjoy your Hyderabad trip.",
        }

    def _generate_with_response(
        self,
        response,
        documents=None,
        trip_request=None,
        interests=None,
        movie_details=None,
    ):
        with patch(
            "planner.services.ai_trip_planner.retrieve_relevant_documents",
            return_value=documents if documents is not None else [],
        ), patch(
            "planner.services.ai_trip_planner.generate_gemini_response",
            return_value=json.dumps(response),
        ):
            return generate_ai_itinerary(
                destination=self.destination,
                budget=self.budget,
                trip_request=(
                    trip_request
                    if trip_request is not None
                    else self.trip_request
                ),
                interests=interests,
                movie_details=movie_details,
            )

    # --------------------------------------------------
    # JSON EXTRACTION TESTS
    # --------------------------------------------------

    def test_extracts_valid_json(self):
        result = _extract_json(
            json.dumps(self.valid_gemini_response)
        )

        self.assertEqual(
            result["activities"][0]["name"],
            "Visit Charminar",
        )

    def test_extracts_json_from_markdown_code_fence(self):
        response = (
            "```json\n"
            '{"activities": [{"name": "Visit Charminar"}]}'
            "\n```"
        )

        result = _extract_json(response)

        self.assertEqual(
            result["activities"][0]["name"],
            "Visit Charminar",
        )

    def test_rejects_invalid_json(self):
        with self.assertRaises(ValueError):
            _extract_json('{"activities": [')

    def test_rejects_json_array(self):
        with self.assertRaises(ValueError):
            _extract_json('[{"name": "Charminar"}]')

    def test_rejects_non_text_gemini_response(self):
        with self.assertRaisesMessage(
            ValueError,
            "Gemini response must be text.",
        ):
            _extract_json(None)

    # --------------------------------------------------
    # INPUT VALIDATION TESTS
    # --------------------------------------------------

    def test_rejects_empty_destination(self):
        with self.assertRaises(ValueError):
            generate_ai_itinerary(
                destination=" ",
                budget=self.budget,
                trip_request=self.trip_request,
            )

    def test_rejects_empty_trip_request(self):
        with self.assertRaises(ValueError):
            generate_ai_itinerary(
                destination=self.destination,
                budget=self.budget,
                trip_request=" ",
            )

    def test_rejects_zero_budget(self):
        self._assert_invalid_budget(0)

    def test_rejects_negative_budget(self):
        self._assert_invalid_budget(-500)

    def test_rejects_non_numeric_budget(self):
        self._assert_invalid_budget("invalid")

    def test_rejects_boolean_budget(self):
        self._assert_invalid_budget(True)

    def test_rejects_nan_budget(self):
        self._assert_invalid_budget(float("nan"))

    def test_rejects_positive_infinite_budget(self):
        self._assert_invalid_budget(float("inf"))

    def test_rejects_negative_infinite_budget(self):
        self._assert_invalid_budget(float("-inf"))

    def _assert_invalid_budget(self, budget):
        with self.assertRaises(ValueError):
            generate_ai_itinerary(
                destination=self.destination,
                budget=budget,
                trip_request=self.trip_request,
            )

    def test_rejects_non_list_interests(self):
        with self.assertRaisesMessage(
            ValueError,
            "Interests must be a list of text values.",
        ):
            generate_ai_itinerary(
                destination=self.destination,
                budget=self.budget,
                trip_request=self.trip_request,
                interests="food",
            )

    def test_rejects_non_text_interest_items(self):
        with self.assertRaises(ValueError):
            generate_ai_itinerary(
                destination=self.destination,
                budget=self.budget,
                trip_request=self.trip_request,
                interests=["food", 123],
            )

        # --------------------------------------------------
    # TMDB MOVIE METADATA TESTS
    # --------------------------------------------------

    def test_rejects_non_object_movie_details(self):
        with self.assertRaisesMessage(
            ValueError,
            "Movie details must be an object.",
        ):
            generate_ai_itinerary(
                destination=self.destination,
                budget=self.budget,
                trip_request=self.trip_request,
                movie_details="invalid",
            )

    def test_rejects_invalid_tmdb_movie_id(self):
        invalid_ids = [0, -1, "123", True, None]

        for movie_id in invalid_ids:
            with self.subTest(movie_id=movie_id):
                movie_details = {
                    "id": movie_id,
                    "title": "Example Movie",
                }

                with self.assertRaisesMessage(
                    ValueError,
                    "Invalid TMDB movie ID.",
                ):
                    generate_ai_itinerary(
                        destination=self.destination,
                        budget=self.budget,
                        trip_request=self.trip_request,
                        movie_details=movie_details,
                    )

    def test_rejects_empty_movie_title(self):
        movie_details = {
            "id": 123,
            "title": " ",
        }

        with self.assertRaisesMessage(
            ValueError,
            "Invalid movie title.",
        ):
            generate_ai_itinerary(
                destination=self.destination,
                budget=self.budget,
                trip_request=self.trip_request,
                movie_details=movie_details,
            )

    def test_rejects_invalid_movie_runtime(self):
        for runtime in [0, -10, "120", True]:
            with self.subTest(runtime=runtime):
                movie_details = {
                    "id": 123,
                    "title": "Example Movie",
                    "runtime": runtime,
                }

                with self.assertRaisesMessage(
                    ValueError,
                    "Invalid movie runtime.",
                ):
                    generate_ai_itinerary(
                        destination=self.destination,
                        budget=self.budget,
                        trip_request=self.trip_request,
                        movie_details=movie_details,
                    )

    def test_rejects_invalid_movie_release_date(self):
        movie_details = {
            "id": 123,
            "title": "Example Movie",
            "release_date": 2026,
        }

        with self.assertRaisesMessage(
            ValueError,
            "Invalid movie release date.",
        ):
            generate_ai_itinerary(
                destination=self.destination,
                budget=self.budget,
                trip_request=self.trip_request,
                movie_details=movie_details,
            )

    def test_rejects_invalid_movie_genres(self):
        movie_details = {
            "id": 123,
            "title": "Example Movie",
            "genres": ["Drama", 123],
        }

        with self.assertRaisesMessage(
            ValueError,
            "Invalid movie genres.",
        ):
            generate_ai_itinerary(
                destination=self.destination,
                budget=self.budget,
                trip_request=self.trip_request,
                movie_details=movie_details,
            )

    def test_movie_details_are_included_in_gemini_prompt(self):
        movie_details = {
            "id": 12345,
            "title": "Example Movie",
            "runtime": 142,
            "release_date": "2026-12-20",
            "genres": ["Drama", "Thriller"],
        }

        with patch(
            "planner.services.ai_trip_planner.retrieve_relevant_documents",
            return_value=[],
        ), patch(
            "planner.services.ai_trip_planner.generate_gemini_response",
            return_value=json.dumps(self.valid_gemini_response),
        ) as mock_gemini:
            generate_ai_itinerary(
                destination=self.destination,
                budget=self.budget,
                trip_request=self.trip_request,
                movie_details=movie_details,
            )

        prompt = mock_gemini.call_args.args[0]

        self.assertIn("Example Movie", prompt)
        self.assertIn("12345", prompt)
        self.assertIn("142 minutes", prompt)
        self.assertIn("2026-12-20", prompt)
        self.assertIn("Drama, Thriller", prompt)

        self.assertIn(
            "does NOT verify current cinema screenings",
            prompt,
        )

    def test_normal_trip_without_movie_metadata_remains_supported(self):
        result = self._generate_with_response(
            self.valid_gemini_response,
        )

        self.assertEqual(
            result["activities"][0]["name"],
            "Visit Charminar",
        )

    # --------------------------------------------------
    # ITINERARY GENERATION TESTS
    # --------------------------------------------------

    def test_generates_valid_itinerary(self):
        documents = [{
            "content": "Charminar is a historic monument.",
            "metadata": {
                "source": "Hyderabad Travel Guide",
            },
        }]

        result = self._generate_with_response(
            self.valid_gemini_response,
            documents,
        )

        self.assertEqual(
            result["activities"][0]["name"],
            "Visit Charminar",
        )

        self.assertEqual(
            result["sources"],
            ["Hyderabad Travel Guide"],
        )

        self.assertEqual(result["retrieved_chunks"], 1)
        self.assertEqual(result["mode"], "RAG_GEMINI")

    def test_numeric_cost_is_marked_as_unverified_ai_estimate(self):
        result = self._generate_with_response({
            "activities": [self.valid_activity],
        })

        generated = result["activities"][0]

        self.assertEqual(generated["cost_status"], "estimated")
        self.assertEqual(generated["cost_source"], "ai_estimate")
        self.assertEqual(generated["cost_confidence"], "low")

        self.assertIn(
            "AI-generated estimate",
            generated["cost_explanation"],
        )

    def test_generates_itinerary_without_rag_documents(self):
        result = self._generate_with_response(
            self.valid_gemini_response,
        )

        self.assertEqual(result["sources"], [])
        self.assertEqual(result["retrieved_chunks"], 0)

        self.assertEqual(
            result["mode"],
            "GEMINI_WITHOUT_RAG",
        )

    def test_rejects_non_list_retrieved_documents(self):
        with patch(
            "planner.services.ai_trip_planner.retrieve_relevant_documents",
            return_value=None,
        ):
            with self.assertRaisesMessage(
                ValueError,
                "Retrieved documents must be a list.",
            ):
                generate_ai_itinerary(
                    self.destination,
                    self.budget,
                    self.trip_request,
                )

    def test_handles_malformed_rag_document(self):
        documents = [
            None,
            {"content": "Useful travel information."},
            {
                "content": "More information.",
                "metadata": None,
            },
            {
                "content": "Charminar information.",
                "metadata": {
                    "source": "Hyderabad Guide",
                },
            },
        ]

        result = self._generate_with_response(
            self.valid_gemini_response,
            documents,
        )

        self.assertEqual(
            result["sources"],
            ["Hyderabad Guide"],
        )

        self.assertEqual(result["retrieved_chunks"], 4)
        self.assertEqual(result["mode"], "RAG_GEMINI")

    def test_deduplicates_retrieved_sources(self):
        documents = [
            {
                "content": "First document.",
                "metadata": {
                    "source": "Hyderabad Guide",
                },
            },
            {
                "content": "Second document.",
                "metadata": {
                    "source": "Hyderabad Guide",
                },
            },
        ]

        result = self._generate_with_response(
            self.valid_gemini_response,
            documents,
        )

        self.assertEqual(
            result["sources"],
            ["Hyderabad Guide"],
        )

    # --------------------------------------------------
    # ACTIVITY VALIDATION TESTS
    # --------------------------------------------------

    def test_skips_invalid_activity_records(self):
        response = {
            "activities": [
                None,
                {"name": "", "type": "sightseeing"},
                self.valid_activity,
            ],
        }

        result = self._generate_with_response(response)

        # The valid sightseeing activity is retained.
        # A separate food placeholder is added because food
        # was requested but Gemini omitted it.
        self.assertEqual(len(result["activities"]), 2)

        self.assertEqual(
            result["activities"][0]["name"],
            "Visit Charminar",
        )

        self.assertEqual(
            result["activities"][1]["requested_category"],
            "food",
        )

        self.assertIsNone(
            result["activities"][1]["estimated_cost"]
        )

        self.assertEqual(
            result["activities"][1]["cost_status"],
            "unknown",
        )

        self.assertEqual(
            result["activities"][1]["cost_source"],
            "unavailable",
        )

        self.assertEqual(
            result["activities"][1]["cost_confidence"],
            "none",
        )

        self.assertIn(
            "must be checked",
            result["activities"][1]["cost_explanation"],
        )

    def test_rejects_invalid_activity_type(self):
        activity = {
            **self.valid_activity,
            "type": ["sightseeing"],
        }

        with self.assertRaisesMessage(
            ValueError,
            "No valid activities were generated.",
        ):
            self._generate_with_response(
                {"activities": [activity]},
                trip_request="Plan a relaxing day",
            )

    def test_normalizes_negative_cost_to_unknown(self):
        activity = {
            **self.valid_activity,
            "estimated_cost": -100,
        }

        result = self._generate_with_response({
            "activities": [activity],
        })

        generated = result["activities"][0]

        self.assertIsNone(generated["estimated_cost"])
        self.assertEqual(generated["cost_status"], "unknown")
        self.assertEqual(generated["cost_source"], "unavailable")
        self.assertEqual(generated["cost_confidence"], "none")

        self.assertIn(
            "reliable cost",
            generated["cost_explanation"],
        )

    def test_normalizes_boolean_cost_to_unknown(self):
        self._assert_invalid_activity_cost(True)

    def test_normalizes_infinite_cost_to_unknown(self):
        self._assert_invalid_activity_cost(float("inf"))


    def test_normalizes_nan_cost_to_unknown(self):
        self._assert_invalid_activity_cost(float("nan"))

    def test_normalizes_none_cost_to_unknown(self):
        self._assert_invalid_activity_cost(None)

    def test_normalizes_negative_infinity_to_unknown(self):
        self._assert_invalid_activity_cost(float("-inf"))

    def test_normalizes_false_cost_to_unknown(self):
        self._assert_invalid_activity_cost(False)

    def test_normalizes_zero_cost_as_valid_estimate(self):
        activity = {
            **self.valid_activity,
            "estimated_cost": 0,
        }

        result = self._generate_with_response({
            "activities": [activity],
        })

        generated = result["activities"][0]

        self.assertEqual(generated["estimated_cost"], 0.0)
        self.assertEqual(generated["cost_status"], "estimated")
        self.assertEqual(generated["cost_source"], "ai_estimate")

    def _assert_invalid_activity_cost(self, cost):
        activity = {
            **self.valid_activity,
            "estimated_cost": cost,
        }

        result = self._generate_with_response({
            "activities": [activity],
        })

        generated = result["activities"][0]

        self.assertIsNone(generated["estimated_cost"])
        self.assertEqual(generated["cost_status"], "unknown")
        self.assertEqual(generated["cost_source"], "unavailable")
        self.assertEqual(generated["cost_confidence"], "none")

        self.assertIn(
            "reliable cost",
            generated["cost_explanation"],
        )

    def test_normalizes_invalid_priority(self):
        activity = {
            **self.valid_activity,
            "priority": "urgent",
        }

        result = self._generate_with_response({
            "activities": [activity],
        })

        self.assertEqual(
            result["activities"][0]["priority"],
            "essential",
        )

    def test_rejects_itinerary_without_valid_activities(self):
        response = {
            "activities": [{
                "name": "Invalid activity",
                "type": "invalid_type",
            }],
        }

        with self.assertRaisesMessage(
            ValueError,
            "No valid activities were generated.",
        ):
            self._generate_with_response(
                response,
                trip_request="Plan a relaxing day",
            )


    # --------------------------------------------------
    # PLANNING NOTE TESTS
    # --------------------------------------------------

    def test_planning_note_mentions_unknown_costs(self):
        activities = [
            {"estimated_cost": 50},
            {"estimated_cost": None},
        ]

        note = _build_planning_note(activities, 2000)

        self.assertIn("unknown costs", note)

    def test_planning_note_when_within_budget(self):
        activities = [
            {"estimated_cost": 500},
            {"estimated_cost": 300},
        ]

        note = _build_planning_note(activities, 2000)

        self.assertIn("within your budget", note)
        self.assertIn("₹800.00", note)
        self.assertIn("₹1200.00", note)

    def test_planning_note_when_over_budget(self):
        activities = [
            {"estimated_cost": 1500},
            {"estimated_cost": 1000},
        ]

        note = _build_planning_note(activities, 2000)

        self.assertIn("exceeds", note)
        self.assertIn("₹2500.00", note)


# ==================================================
# MOVIE AND CATEGORY TESTS
# ==================================================

class MovieCategoryTests(SimpleTestCase):

    def _generate_itinerary(
        self,
        trip_request,
        activities,
        interests=None,
    ):
        response = {"activities": activities}

        with patch(
            "planner.services.ai_trip_planner.retrieve_relevant_documents",
            return_value=[],
        ), patch(
            "planner.services.ai_trip_planner.generate_gemini_response",
            return_value=json.dumps(response),
        ):
            return generate_ai_itinerary(
                destination="Hyderabad",
                budget=2000,
                trip_request=trip_request,
                interests=interests or [],
            )

    def test_movie_only_request(self):
        result = _detect_requested_categories(
            "Plan a movie outing",
            ["food", "sightseeing"],
        )

        self.assertEqual(result, ["movie"])

    def test_movie_and_dinner_request(self):
        result = _detect_requested_categories(
            "Plan a movie outing followed by dinner",
            ["food", "sightseeing"],
        )

        self.assertEqual(result, ["food", "movie"])

    def test_movie_and_cafe_request(self):
        result = _detect_requested_categories(
            "I want to watch a movie and visit a cafe",
            [],
        )

        self.assertEqual(result, ["food", "movie"])

    
    def test_movie_and_dinner_gets_specific_dinner_label(self):
        activities = [
            {
                "name": "Enjoy a local food experience",
                "type": "food",
                "reason": "Explore local food.",
            }
        ]

        result = _apply_movie_outing_labels(
            activities,
            "Outing preference: Movie + Dinner",
        )

        self.assertEqual(
            result[0]["name"],
            "Enjoy dinner after the movie",
        )
        self.assertEqual(result[0]["type"], "food")

    def test_movie_and_food_gets_specific_food_label(self):
        activities = [
            {
                "name": "Enjoy a local food experience",
                "type": "food",
                "reason": "Explore local food.",
            }
        ]

        result = _apply_movie_outing_labels(
            activities,
            "Outing preference: Movie + Food",
        )

        self.assertEqual(
            result[0]["name"],
            "Enjoy a local food experience after the movie",
        )

    def test_movie_and_cafe_gets_specific_cafe_label(self):
        activities = [
            {
                "name": "Enjoy a local food experience",
                "type": "food",
                "reason": "Explore local food.",
            }
        ]

        result = _apply_movie_outing_labels(
            activities,
            "Outing preference: Movie + Café",
        )

        self.assertEqual(
            result[0]["name"],
            "Visit a café after the movie",
        )

    
    def test_movie_comes_before_cafe_in_generated_itinerary(self):
        result = self._generate_itinerary(
            (
                "Plan a cinema outing in Hyderabad. "
                "Outing preference: Movie + Café. "
                "Include both a cinema activity and a separate "
                "cafe experience."
            ),
            [
                {
                    "name": "Enjoy a local food experience",
                    "time": "Flexible",
                    "estimated_cost": 400,
                    "type": "food",
                    "reason": "Enjoy a local food experience.",
                },
                {
                    "name": "Enjoy a cinema outing",
                    "time": "Flexible",
                    "estimated_cost": None,
                    "type": "event",
                    "reason": "Watch a movie at a cinema.",
                },
            ],
        )

        activities = result["activities"]
        names = [activity["name"] for activity in activities]

        # Both requested activities must be present.
        self.assertEqual(len(activities), 2)

        self.assertIn(
            "Enjoy a cinema outing",
            names,
        )

        self.assertIn(
            "Visit a café after the movie",
            names,
        )

        # Cinema must appear before the café.
        movie_index = names.index("Enjoy a cinema outing")
        cafe_index = names.index("Visit a café after the movie")

        self.assertLess(movie_index, cafe_index)

        # The unknown cinema cost must remain unknown.
        movie = activities[movie_index]

        self.assertIsNone(movie["estimated_cost"])
        self.assertEqual(movie["cost_status"], "unknown")

        # The café estimate must remain an AI-generated estimate.
        cafe = activities[cafe_index]

        self.assertEqual(cafe["estimated_cost"], 400.0)
        self.assertEqual(cafe["cost_status"], "estimated")
        self.assertEqual(cafe["cost_source"], "ai_estimate")


    def test_movie_only_does_not_add_food_activity(self):
        activities = []

        result = _apply_movie_outing_labels(
            activities,
            "Outing preference: Movie only",
        )

        self.assertEqual(result, [])


    def test_food_and_sightseeing_request(self):
        result = _detect_requested_categories(
            "Plan a food and sightseeing trip",
            [],
        )

        self.assertEqual(result, ["food", "sightseeing"])

    def test_interests_are_used_when_request_has_no_category(self):
        result = _detect_requested_categories(
            "Plan a relaxing day",
            ["food", "sightseeing"],
        )

        self.assertEqual(result, ["food", "sightseeing"])

    def test_missing_movie_gets_unknown_cost_placeholder(self):
        activities, missing = _add_missing_category_activities(
            [],
            ["movie"],
        )

        self.assertEqual(missing, ["movie"])
        self.assertEqual(len(activities), 1)

        movie = activities[0]

        self.assertEqual(movie["requested_category"], "movie")
        self.assertEqual(movie["type"], "leisure")
        self.assertIsNone(movie["estimated_cost"])
        self.assertEqual(movie["cost_status"], "unknown")
        self.assertTrue(movie["requires_confirmation"])

    def test_existing_movie_does_not_get_duplicate_placeholder(self):
        activities = [{
            "name": "Watch a movie at a cinema",
            "type": "leisure",
            "reason": "Enjoy a movie outing",
        }]

        activities, missing = _add_missing_category_activities(
            activities,
            ["movie"],
        )

        self.assertEqual(missing, [])
        self.assertEqual(len(activities), 1)

    def test_named_place_and_dinner_request(self):
        result = _detect_requested_categories(
            "Visit Charminar and have dinner",
            [],
        )

        self.assertEqual(result, ["food", "sightseeing"])

    def test_named_historical_place_request(self):
        result = _detect_requested_categories(
            "Visit Golconda Fort",
            [],
        )

        self.assertEqual(result, ["sightseeing"])

    def test_visiting_cafe_is_not_sightseeing(self):
        result = _detect_requested_categories(
            "Visit a cafe",
            [],
        )

        self.assertEqual(result, ["food"])

    def test_movie_and_cafe_afterward_is_not_sightseeing(self):
        result = _detect_requested_categories(
            (
                "Plan a movie outing in Hyderabad with a café "
                "visit afterward, under ₹1500. Keep the movie "
                "as essential and include the café if the "
                "budget allows."
            ),
            [],
        )

        self.assertEqual(result, ["food", "movie"])

    def test_movie_and_named_place_afterward_requests_sightseeing(self):
        result = _detect_requested_categories(
            "Plan a movie outing and visit Charminar afterward.",
            [],
        )

        self.assertEqual(result, ["movie", "sightseeing"])

    def test_excludes_shopping_when_user_says_no_shopping(self):
        result = _detect_requested_categories(
            "Plan food and sightseeing, but no shopping",
            [],
        )

        self.assertEqual(result, ["food", "sightseeing"])

    def test_excludes_dinner_from_movie_outing(self):
        result = _detect_requested_categories(
            "Plan a movie outing without dinner",
            ["food", "sightseeing"],
        )

        self.assertEqual(result, ["movie"])

    def test_excludes_movie_when_user_says_no_movie(self):
        result = _detect_requested_categories(
            "No movie, just dinner",
            ["food", "sightseeing"],
        )

        self.assertEqual(result, ["food"])

    def test_excludes_food_but_keeps_sightseeing(self):
        result = _detect_requested_categories(
            "Plan sightseeing without food",
            [],
        )

        self.assertEqual(result, ["sightseeing"])

    def test_unrelated_activity_type_does_not_satisfy_food_request(self):
        activity = {
            "name": "Explore a shopping mall",
            "type": "food",
            "reason": "Enjoy a fun outing.",
        }

        self.assertFalse(
            _activity_matches_category(activity, "food")
        )

    # --------------------------------------------------
    # EXCLUSION ENFORCEMENT TESTS
    # --------------------------------------------------

    def test_movie_without_dinner_removes_dinner_activity(self):
        result = self._generate_itinerary(
            "Plan a movie outing without dinner",
            [
                {
                    "name": "Enjoy a movie at a cinema",
                    "time": "6:00 PM",
                    "estimated_cost": 300,
                    "type": "leisure",
                    "reason": "Watch a movie.",
                },
                {
                    "name": "Have dinner at a restaurant",
                    "time": "8:30 PM",
                    "estimated_cost": 500,
                    "type": "food",
                    "reason": "Enjoy dinner after the movie.",
                },
            ],
            interests=["food", "sightseeing"],
        )

        names = [a["name"] for a in result["activities"]]

        self.assertIn("Enjoy a movie at a cinema", names)
        self.assertNotIn("Have dinner at a restaurant", names)
        self.assertEqual(result["requested_categories"], ["movie"])
        self.assertIn("food", result["excluded_categories"])

    def test_movie_without_food_removes_food_activities(self):
        result = self._generate_itinerary(
            "Plan a movie outing without food",
            [
                {
                    "name": "Enjoy a movie at a cinema",
                    "time": "6:00 PM",
                    "estimated_cost": 300,
                    "type": "leisure",
                    "reason": "Watch a movie.",
                },
                {
                    "name": "Visit a local cafe",
                    "time": "8:00 PM",
                    "estimated_cost": 200,
                    "type": "food",
                    "reason": "Enjoy coffee and snacks.",
                },
            ],
        )

        names = [a["name"] for a in result["activities"]]

        self.assertIn("Enjoy a movie at a cinema", names)
        self.assertNotIn("Visit a local cafe", names)
        self.assertIn("food", result["excluded_categories"])

    def test_food_and_sightseeing_without_shopping(self):
        result = self._generate_itinerary(
            "Plan food and sightseeing, but no shopping",
            [
                {
                    "name": "Enjoy local street food",
                    "time": "12:00 PM",
                    "estimated_cost": 250,
                    "type": "food",
                    "reason": "Try local food.",
                },
                {
                    "name": "Visit Charminar",
                    "time": "3:00 PM",
                    "estimated_cost": 50,
                    "type": "sightseeing",
                    "reason": "Explore a historical attraction.",
                },
                {
                    "name": "Explore a shopping mall",
                    "time": "5:00 PM",
                    "estimated_cost": 0,
                    "type": "shopping",
                    "reason": "Enjoy shopping.",
                },
            ],
        )

        names = [a["name"] for a in result["activities"]]

        self.assertIn("Enjoy local street food", names)
        self.assertIn("Visit Charminar", names)
        self.assertNotIn("Explore a shopping mall", names)
        self.assertIn("shopping", result["excluded_categories"])

    def test_excluded_category_is_not_added_as_optional(self):
        result = self._generate_itinerary(
            "Plan a movie outing without dinner",
            [
                {
                    "name": "Enjoy a movie at a cinema",
                    "time": "6:00 PM",
                    "estimated_cost": 300,
                    "type": "leisure",
                    "reason": "Watch a movie.",
                },
                {
                    "name": "Have dinner",
                    "time": "8:00 PM",
                    "estimated_cost": 400,
                    "type": "food",
                    "reason": "Have dinner after the movie.",
                    "optional": True,
                },
            ],
        )

        names = [a["name"].lower() for a in result["activities"]]

        self.assertIn("enjoy a movie at a cinema", names)
        self.assertFalse(any("dinner" in name for name in names))

    def test_all_excluded_gemini_activities_get_requested_placeholder(self):
        result = self._generate_itinerary(
            "Plan a movie outing without dinner",
            [
                {
                    "name": "Have dinner",
                    "time": "8:00 PM",
                    "estimated_cost": 400,
                    "type": "food",
                    "reason": "Enjoy dinner.",
                },
            ],
        )

        self.assertEqual(len(result["activities"]), 1)

        self.assertEqual(
            result["activities"][0]["requested_category"],
            "movie",
        )

        self.assertIsNone(
            result["activities"][0]["estimated_cost"]
        )

        self.assertEqual(
            result["activities"][0]["cost_status"],
            "unknown",
        )

        self.assertEqual(
            result["missing_categories"],
            ["movie"],
        )

    def test_excluded_shopping_type_is_removed(self):
        result = self._generate_itinerary(
            "Plan a movie outing without shopping",
            [
                {
                    "name": "Enjoy a movie at a cinema",
                    "time": "6:00 PM",
                    "estimated_cost": 300,
                    "type": "leisure",
                    "reason": "Watch a movie.",
                },
                {
                    "name": "Explore the local mall",
                    "time": "8:00 PM",
                    "estimated_cost": 200,
                    "type": "shopping",
                    "reason": "Explore the mall.",
                },
            ],
        )

        names = [a["name"] for a in result["activities"]]

        self.assertNotIn("Explore the local mall", names)
        self.assertIn("shopping", result["excluded_categories"])
    
    
    def test_sightseeing_is_excluded_when_user_says_do_not_replace_movie(self):
        result = self._generate_itinerary(
            "Plan a movie outing. Do not replace the movie with sightseeing.",
            [
                {
                    "name": "Enjoy a movie at a cinema",
                    "time": "6:00 PM",
                    "estimated_cost": 500,
                    "type": "leisure",
                    "reason": "Watch the requested movie.",
                },
                {
                    "name": "Local sightseeing",
                    "time": "8:00 PM",
                    "estimated_cost": 200,
                    "type": "sightseeing",
                    "reason": "Visit local attractions.",
                },
            ],
        )

        names = [a["name"] for a in result["activities"]]

        self.assertIn("Enjoy a movie at a cinema", names)
        self.assertNotIn("Local sightseeing", names)
        self.assertIn("movie", result["requested_categories"])
        self.assertIn("sightseeing", result["excluded_categories"])


    def test_movie_only_prompt_with_do_not_substitute_instruction(self):
        request = (
            "Help me plan a cinema outing in Hyderabad. "
            "Movie I am interested in: Avengers: Doomsday. "
            "Preferred genre: Any genre. "
            "Outing preference: Movie only. "
            "Create an itinerary that specifically includes the movie "
            "experience and the selected outing preference. "
            "Do not substitute unrelated sightseeing activities for "
            "the requested movie experience. "
            "Keep movie showtimes, theatre availability and ticket prices "
            "clearly marked as unverified."
        )

        result = _detect_requested_categories(
            request,
            ["food", "sightseeing"],
        )

        self.assertEqual(result, ["movie"])