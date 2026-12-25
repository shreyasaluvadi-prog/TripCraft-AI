
import logging
import math

from rest_framework.decorators import (
    api_view,
    permission_classes,
)
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework import status

from .services.nearby_places import search_nearby_places
from .services.place_enrichment import enrich_place


logger = logging.getLogger(__name__)


# --------------------------------------------------
# NEARBY PLACES API
# --------------------------------------------------

@api_view(["GET"])
@permission_classes([AllowAny])
def nearby_places_api(request):
    """Return nearby attractions for the supplied coordinates."""

    latitude = request.query_params.get("latitude")
    longitude = request.query_params.get("longitude")
    place_name = request.query_params.get("place_name")

    # Validate and normalize the optional selected place name.
    if place_name is not None:

        place_name = place_name.strip()

        if len(place_name) > 100:
            return Response(
                {
                    "status": "error",
                    "message": (
                        "Place name must be 100 characters or fewer."
                    ),
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        place_name = place_name or None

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

    # Validate geographic coordinate ranges.
    if (
        not math.isfinite(latitude)
        or not math.isfinite(longitude)
        or not -90 <= latitude <= 90
        or not -180 <= longitude <= 180
    ):
        return Response(
            {
                "status": "error",
                "message": (
                    "Coordinates are outside valid geographic ranges."
                ),
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    try:
        results = search_nearby_places(
            latitude=latitude,
            longitude=longitude,
            place_name=place_name,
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
        logger.exception(
            "Nearby places service failed."
        )

        return Response(
            {
                "status": "error",
                "message": (
                    "Unable to retrieve nearby places right now."
                ),
            },
            status=status.HTTP_502_BAD_GATEWAY,
        )

    except Exception:
        logger.exception(
            "Unexpected nearby places API error."
        )

        return Response(
            {
                "status": "error",
                "message": (
                    "Unable to process nearby places right now."
                ),
            },
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )


# --------------------------------------------------
# PLACE ENRICHMENT API
# --------------------------------------------------

@api_view(["POST"])
@permission_classes([AllowAny])
def enrich_place_api(request):
    """
    Retrieve additional information for one selected place.

    This includes an available image, image attribution,
    and a description.

    Enrichment happens only when requested, rather than
    for every nearby place during the initial search.
    """

    place = request.data

    if not isinstance(place, dict):
        return Response(
            {
                "status": "error",
                "message": "Place details must be an object.",
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    name = place.get("name")

    if not isinstance(name, str) or not name.strip():
        return Response(
            {
                "status": "error",
                "message": "A valid place name is required.",
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    name = name.strip()

    if len(name) > 200:
        return Response(
            {
                "status": "error",
                "message": "Place name must not exceed 200 characters.",
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    # Validate optional city.
    city = place.get("city")

    if city is not None:
        if not isinstance(city, str) or len(city) > 100:
            return Response(
                {
                    "status": "error",
                    "message": "Invalid city value.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

    # Validate optional Wikidata identifier.
    wikidata = place.get("wikidata")

    if wikidata is not None:
        if not isinstance(wikidata, str) or len(wikidata) > 20:
            return Response(
                {
                    "status": "error",
                    "message": "Invalid Wikidata identifier.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

    # Validate optional Wikipedia identifier.
    wikipedia = place.get("wikipedia")

    if wikipedia is not None:
        if not isinstance(wikipedia, str) or len(wikipedia) > 200:
            return Response(
                {
                    "status": "error",
                    "message": "Invalid Wikipedia identifier.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

    # Construct a clean input object instead of passing
    # arbitrary request fields to the enrichment service.
    place_data = {
        "name": name,
        "city": city.strip() if isinstance(city, str) else None,
        "wikidata": wikidata,
        "wikipedia": wikipedia,
    }

    try:
        enriched_place = enrich_place(place_data)

        return Response(
            {
                "status": "success",
                "result": enriched_place,
            },
            status=status.HTTP_200_OK,
        )

    except Exception:
        logger.exception(
            "Place enrichment API failed."
        )

        return Response(
            {
                "status": "error",
                "message": (
                    "Unable to retrieve additional place information."
                ),
            },
            status=status.HTTP_502_BAD_GATEWAY,
        )
