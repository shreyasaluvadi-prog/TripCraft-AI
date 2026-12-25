
import logging
import math

from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework import status

from .services.food_places import search_food_places


logger = logging.getLogger(__name__)


# --------------------------------------------------
# FOOD PLACES API
# --------------------------------------------------

@api_view(["GET"])
@permission_classes([AllowAny])
def food_places_api(request):
    """Return nearby restaurants, cafés and other food places."""

    latitude = request.query_params.get("latitude")
    longitude = request.query_params.get("longitude")
    radius = request.query_params.get("radius", 1500)
    category = request.query_params.get("category")

    # Validate required coordinates.
    if latitude is None or longitude is None:
        return Response(
            {
                "status": "error",
                "message": "Latitude and longitude are required.",
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    try:
        latitude = float(latitude)
        longitude = float(longitude)

    except (TypeError, ValueError, OverflowError):
        return Response(
            {
                "status": "error",
                "message": "Coordinates must be valid numbers.",
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    if (
        not math.isfinite(latitude)
        or not math.isfinite(longitude)
        or not -90 <= latitude <= 90
        or not -180 <= longitude <= 180
    ):
        return Response(
            {
                "status": "error",
                "message": "Coordinates are outside valid geographic ranges.",
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    try:
        results = search_food_places(
            latitude=latitude,
            longitude=longitude,
            radius=radius,
            category=category,
        )

        return Response(
            {
                "status": "success",
                "count": len(results),
                "results": results,
            },
            status=status.HTTP_200_OK,
        )

    except ValueError as exc:
        return Response(
            {
                "status": "error",
                "message": str(exc),
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    except RuntimeError:
        logger.exception("Food places service failed.")

        return Response(
            {
                "status": "error",
                "message": "Unable to retrieve nearby food places right now.",
            },
            status=status.HTTP_502_BAD_GATEWAY,
        )

    except Exception:
        logger.exception("Unexpected food places API error.")

        return Response(
            {
                "status": "error",
                "message": "Unable to process food places right now.",
            },
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )
