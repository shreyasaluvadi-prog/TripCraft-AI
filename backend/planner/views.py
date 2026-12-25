
import logging
import math
import traceback

from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.response import Response

from planner.services.ai_trip_planner import generate_ai_itinerary
from planner.services.planning_service import create_plan


logger = logging.getLogger(__name__)


@api_view(["GET"])
@permission_classes([AllowAny])
def health_check(request):
    return Response({
        "status": "success",
        "app": "TripCraft AI",
        "message": "Backend is connected and running!",
    })


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def plan_trip(request):

    destination = request.data.get("destination", "Hyderabad")
    raw_budget = request.data.get("budget", 2000)
    interests = request.data.get("interests", ["food", "sightseeing"])
    trip_request = request.data.get("trip_request", "")

    movie_details = request.data.get("movie_details")

    if movie_details is not None:
        if not isinstance(movie_details, dict):
            return Response(
                {"error": "Movie details must be an object."},
                status=400,
            )

        movie_id = movie_details.get("id")
        movie_title = movie_details.get("title")
        movie_runtime = movie_details.get("runtime")
        movie_release_date = movie_details.get("release_date")
        movie_genres = movie_details.get("genres", [])

        if (
            isinstance(movie_id, bool)
            or not isinstance(movie_id, int)
            or movie_id <= 0
        ):
            return Response(
                {"error": "Invalid TMDB movie ID."},
                status=400,
            )

        if (
            not isinstance(movie_title, str)
            or not movie_title.strip()
        ):
            return Response(
                {"error": "Invalid movie title."},
                status=400,
            )

        if movie_runtime is not None and (
            isinstance(movie_runtime, bool)
            or not isinstance(movie_runtime, int)
            or movie_runtime <= 0
        ):
            return Response(
                {"error": "Invalid movie runtime."},
                status=400,
            )

        if (
            movie_release_date is not None
            and not isinstance(movie_release_date, str)
        ):
            return Response(
                {"error": "Invalid movie release date."},
                status=400,
            )

        if (
            not isinstance(movie_genres, list)
            or not all(
                isinstance(genre, str)
                for genre in movie_genres
            )
        ):
            return Response(
                {"error": "Invalid movie genres."},
                status=400,
            )

    # Validate budget
    try:
        if isinstance(raw_budget, bool):
            raise ValueError

        budget = float(raw_budget)

        if not math.isfinite(budget) or budget <= 0:
            raise ValueError

    except (ValueError, TypeError):
        return Response(
            {"error": "Budget must be a positive number."},
            status=400,
        )

    # Validate destination
    if not isinstance(destination, str) or not destination.strip():
        return Response(
            {"error": "Please provide a destination."},
            status=400,
        )

    # Validate interests
    if not isinstance(interests, list) or not all(
        isinstance(item, str) for item in interests
    ):
        return Response(
            {"error": "Interests must be a list of text values."},
            status=400,
        )

    # Validate trip request
    if not isinstance(trip_request, str) or not trip_request.strip():
        return Response(
            {"error": "Please describe the trip you want to plan."},
            status=400,
        )

    destination = destination.strip()
    trip_request = trip_request.strip()

    try:
        # Step 1: Generate the AI itinerary
        ai_result = generate_ai_itinerary(
            destination=destination,
            budget=budget,
            trip_request=trip_request,
            interests=interests,
            movie_details=movie_details,
        )

        generated_activities = ai_result["activities"]

        # Step 2: Classify and optimize activities
        # This preserves requested activities and checks their costs.
        plan_result = create_plan(
            user_message=trip_request,
            activities=generated_activities,
            budget=budget,
        )

        activities = plan_result["activities"]
        estimated_total = plan_result["estimated_total"]
        remaining_budget = plan_result["remaining_budget"]
        requires_user_action = plan_result["requires_user_action"]

        # Step 3: Combine AI planning notes with budget-planning notes
        ai_note = ai_result.get("planning_note", "")
        budget_note = plan_result.get("planning_note", "")
        if plan_result["status"] == "needs_confirmation":
            planning_note = (
                budget_note.strip()
                if isinstance(budget_note, str)
                else ""
                )
        else:
            planning_notes = [
                note.strip()
                for note in [ai_note, budget_note]
                if isinstance(note, str) and note.strip()
                ]
            planning_note = " ".join(dict.fromkeys(planning_notes))

        # Step 4: Set a truthful response message
        if plan_result["status"] == "needs_confirmation":
            message = (
                "Your itinerary is prepared, but some activity costs "
                "or budget requirements need your confirmation."
            )
        else:
            message = "AI itinerary generated and budget optimized successfully."

        # Step 5: Return the response
        return Response({
            "status": plan_result["status"],
            "destination": destination,
            "budget": budget,
            "trip_request": trip_request,

            # Activities after budget optimization
            "activities": activities,

            # Original activities generated by the AI
            "generated_activities": generated_activities,

            # Activities classified as requested by the planning service
            "requested_activities": plan_result.get(
                "requested_activities", []
            ),

            # Activities excluded during optimization
            "excluded_activities": plan_result.get(
                "excluded_activities", []
            ),

            "estimated_total": estimated_total,
            "remaining_budget": remaining_budget,

            "over_budget": (
                estimated_total > budget
                if estimated_total is not None
                else None
            ),

            "requires_user_action": requires_user_action,

            "data_type": (
                "AI-GENERATED — costs require verification"
            ),

            "planning_note": planning_note,

            # Preserve the existing AI/RAG response fields
            "sources": ai_result.get("sources", []),
            "retrieved_chunks": ai_result.get("retrieved_chunks", []),
            "mode": ai_result.get("mode"),

            "message": message,
        })

    except (ValueError, TypeError) as exc:
        logger.warning("Invalid AI itinerary planning request: %s", exc)

        return Response(
            {"error": str(exc)},
            status=502,
        )

    except Exception:
        logger.exception("AI itinerary generation failed.")

        return Response(
            {
                "error": (
                    "The AI trip planner is temporarily unavailable. "
                    "Please try again shortly."
                )
            },
            status=503,
        )
