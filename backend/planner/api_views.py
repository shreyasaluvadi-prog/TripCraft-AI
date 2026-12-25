
import logging

from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.response import Response
from django.http import JsonResponse
from planner.services.chat.chat_service import generate_rag_response
from planner.services.planning_service import create_plan
from planner.services.event_service import search_events
from .services.movie_service import search_movies
from planner.services.tmdb_service import (
    TMDBServiceError,
    discover_movies,
    search_tmdb_movies,
    get_movie_details,
)

logger = logging.getLogger(__name__)


# --------------------------------------------------
# BUDGET PLANNER API
# --------------------------------------------------

@api_view(["POST"])
@permission_classes([IsAuthenticated])
def create_budget_plan(request):
    """
    Create a budget-aware activity plan.
    Requires authentication.
    """

    data = request.data

    if not isinstance(data, dict):
        return Response(
            {"error": "Request body must be a JSON object."},
            status=400,
        )

    user_message = data.get("user_message")
    activities = data.get("activities")
    budget = data.get("budget")

    if not isinstance(user_message, str) or not user_message.strip():
        return Response(
            {"error": "A valid user message is required."},
            status=400,
        )

    if activities is None:
        return Response(
            {"error": "Activities are required."},
            status=400,
        )

    if budget is None:
        return Response(
            {"error": "Budget is required."},
            status=400,
        )

    try:
        result = create_plan(
            user_message=user_message.strip(),
            activities=activities,
            budget=budget,
        )

        return Response(
            result,
            status=200,
        )

    except (ValueError, TypeError) as error:
        return Response(
            {"error": str(error)},
            status=400,
        )

    except Exception:
        logger.exception("Budget plan creation failed")

        return Response(
            {
                "error": (
                    "Unable to create the budget plan. "
                    "Please try again."
                )
            },
            status=500,
        )


# --------------------------------------------------
# TRIP COMPANION API
# --------------------------------------------------

@api_view(["POST"])
@permission_classes([IsAuthenticated])
def trip_companion_api(request):
    """
    Receive an authenticated user's message and return
    a response generated using RAG + Gemini.
    """

    data = request.data

    if not isinstance(data, dict):
        return Response(
            {"error": "Request body must be a JSON object."},
            status=400,
        )

    message = data.get("message")

    if not isinstance(message, str) or not message.strip():
        return Response(
            {"error": "A valid message is required."},
            status=400,
        )

    message = message.strip()

    if len(message) > 4000:
        return Response(
            {"error": "Message must be 4000 characters or fewer."},
            status=400,
        )

    try:
        result = generate_rag_response(message)

        mode = result["mode"]

        if mode == "FALLBACK":
            source = "Knowledge Base Fallback"
        else:
            source = "RAG + Gemini AI"

        return Response(
            {
                "reply": result["answer"],
                "source": source,
                "sources": result["sources"],
                "retrieved_chunks": result["retrieved_chunks"],
                "mode": mode,
            },
            status=200,
        )

    except RuntimeError:
        logger.exception(
            "Trip Companion service unavailable."
        )

        return Response(
            {
                "error": (
                    "Our AI travel assistant is temporarily "
                    "unavailable. Please try again shortly."
                ),
                "code": "AI_SERVICE_UNAVAILABLE",
            },
            status=503,
        )

    except Exception:
        logger.exception(
            "Unexpected Trip Companion API error."
        )

        return Response(
            {
                "error": (
                    "Something went wrong while processing "
                    "your message. Please try again."
                ),
                "code": "INTERNAL_SERVER_ERROR",
            },
            status=500,
        )


# --------------------------------------------------
# EVENTS DISCOVERY API
# --------------------------------------------------

@api_view(["GET"])
@permission_classes([AllowAny])
def search_events_api(request):
    """
    Search for events near the supplied coordinates.

    Example:
    /api/events/search/?latitude=17.3850&longitude=78.4867
    """

    latitude = request.query_params.get("latitude")
    longitude = request.query_params.get("longitude")

    if latitude is None or longitude is None:
        return Response(
            {"error": "Latitude and longitude are required."},
            status=400,
        )

    category = request.query_params.get("category") or None
    radius = request.query_params.get("radius", "25")
    days = request.query_params.get("days", "30")

    try:
        result = search_events(
            latitude=latitude,
            longitude=longitude,
            radius_km=float(radius),
            category=category,
            days=int(days),
        )

        return Response(
            {
                "status": "success",
                **result,
            },
            status=200,
        )

    except (ValueError, TypeError) as error:
        return Response(
            {"error": str(error)},
            status=400,
        )

    except RuntimeError:
        logger.exception(
            "PredictHQ event search service unavailable."
        )

        return Response(
            {
                "status": "error",
                "error": (
                    "Unable to retrieve events right now. "
                    "Please try again later."
                ),
                "code": "EVENT_SERVICE_UNAVAILABLE",
            },
            status=503,
        )

    except Exception:
        logger.exception(
            "Unexpected event search API error."
        )

        return Response(
            {
                "error": "An unexpected error occurred.",
                "code": "INTERNAL_SERVER_ERROR",
            },
            status=500,
        )


# --------------------------------------------------
# MOVIES DISCOVERY API
# --------------------------------------------------

@api_view(["GET"])
@permission_classes([AllowAny])
def search_movies_api(request):
    """
    Search movies using the OMDb API.

    Example:
    /api/movies/search/?query=Avatar
    """

    search_term = request.query_params.get("query", "").strip()
    page = request.query_params.get("page", 1)
    year = request.query_params.get("year")

    if not search_term:
        return Response(
            {
                "status": "error",
                "message": "Please provide a movie search query.",
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    try:
        result = search_movies(
            search_term=search_term,
            page=page,
            year=year,
        )

        return Response(
            {
                "status": "success",
                **result,
            },
            status=status.HTTP_200_OK,
        )

    except ValueError as error:
        return Response(
            {
                "status": "error",
                "message": str(error),
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    except RuntimeError as error:
        logger.exception(
            "OMDb movie search service unavailable."
        )

        return Response(
            {
                "status": "error",
                "message": str(error),
            },
            status=status.HTTP_503_SERVICE_UNAVAILABLE,
        )

    except Exception:
        logger.exception(
            "Unexpected movie search API error."
        )

        return Response(
            {
                "status": "error",
                "message": (
                    "An unexpected error occurred "
                    "while searching movies."
                ),
            },
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )

def discover_tmdb_movies_api(request):
    category = request.GET.get("category", "now_playing")
    page = request.GET.get("page", "1")

    try:
        page = int(page)

        if page < 1:
            return JsonResponse(
                {"error": "Page must be greater than zero."},
                status=400,
            )

        result = discover_movies(
            category=category,
            page=page,
        )

        return JsonResponse(result, status=200)

    except ValueError as exc:
        return JsonResponse(
            {"error": str(exc)},
            status=400,
        )

    except TMDBServiceError as exc:
        return JsonResponse(
            {"error": str(exc)},
            status=502,
        )


def search_tmdb_movies_api(request):
    query = request.GET.get("query", "")
    page = request.GET.get("page", "1")

    try:
        page = int(page)

        if page < 1:
            return JsonResponse(
                {"error": "Page must be greater than zero."},
                status=400,
            )

        result = search_tmdb_movies(
            query=query,
            page=page,
        )

        return JsonResponse(result, status=200)

    except ValueError as exc:
        return JsonResponse(
            {"error": str(exc)},
            status=400,
        )

    except TMDBServiceError as exc:
        return JsonResponse(
            {"error": str(exc)},
            status=502,
        )

def get_tmdb_movie_details_api(request, movie_id):
    try:
        result = get_movie_details(movie_id)

        return JsonResponse(result, status=200)

    except ValueError as exc:
        return JsonResponse(
            {"error": str(exc)},
            status=400,
        )

    except TMDBServiceError as exc:
        return JsonResponse(
            {"error": str(exc)},
            status=502,
        )