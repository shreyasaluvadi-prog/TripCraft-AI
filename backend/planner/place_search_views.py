
import hashlib
import logging
import math
import re

from django.core.cache import cache
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from planner.services.place_search import search_places
from planner.services.place_enrichment import enrich_place

logger = logging.getLogger(__name__)

# --------------------------------------------------
# CONSTANTS
# --------------------------------------------------

EARTH_RADIUS_METRES = 6371000
DUPLICATE_DISTANCE_METRES = 100
PLACE_SEARCH_CACHE_TIMEOUT = 86400
NOMINATIM_LOCK_TIMEOUT = 15

EXCLUDED_CATEGORIES = {
    "station",
    "bus_station",
    "bus_stop",
    "platform",
    "railway",
    "stop",
    "drain",
    "industrial",
    "residential",
    "house",
    "apartments",
    "building",
    "yes",
}

CATEGORY_PRIORITY = {
    "attraction": 5,
    "theme_park": 5,
    "place_of_worship": 5,
    "museum": 5,
    "artwork": 4,
    "historic": 4,
    "tourism": 4,
}


# --------------------------------------------------
# PLACE NAME NORMALIZATION
# --------------------------------------------------

def normalize_place_name(name):
    """Normalize names for duplicate detection."""

    if not isinstance(name, str):
        return ""

    name = name.lower().strip()
    name = re.sub(r"[^\w\s]", " ", name)

    return " ".join(name.split())


# --------------------------------------------------
# COORDINATE VALIDATION
# --------------------------------------------------

def get_valid_coordinates(place):
    """
    Extract and validate latitude and longitude.

    Latitude must be between -90 and 90.
    Longitude must be between -180 and 180.

    Rejects missing, non-numeric and non-finite values.
    """

    if not isinstance(place, dict):
        return None

    try:
        latitude = float(place["latitude"])
        longitude = float(place["longitude"])

    except (KeyError, TypeError, ValueError, OverflowError):
        return None

    if not math.isfinite(latitude):
        return None

    if not math.isfinite(longitude):
        return None

    if not -90 <= latitude <= 90:
        return None

    if not -180 <= longitude <= 180:
        return None

    return latitude, longitude


# --------------------------------------------------
# DISTANCE CALCULATION
# --------------------------------------------------

def distance_in_metres(lat1, lon1, lat2, lon2):
    """
    Calculate distance between two geographic coordinates
    using the Haversine formula.
    """

    coordinates = (lat1, lon1, lat2, lon2)

    if not all(math.isfinite(value) for value in coordinates):
        raise ValueError("Coordinates must be finite numbers.")

    if not -90 <= lat1 <= 90:
        raise ValueError("Invalid first latitude.")

    if not -90 <= lat2 <= 90:
        raise ValueError("Invalid second latitude.")

    if not -180 <= lon1 <= 180:
        raise ValueError("Invalid first longitude.")

    if not -180 <= lon2 <= 180:
        raise ValueError("Invalid second longitude.")

    latitude1 = math.radians(lat1)
    latitude2 = math.radians(lat2)

    delta_latitude = latitude2 - latitude1
    delta_longitude = math.radians(lon2 - lon1)

    value = (
        math.sin(delta_latitude / 2) ** 2
        + math.cos(latitude1)
        * math.cos(latitude2)
        * math.sin(delta_longitude / 2) ** 2
    )

    # Protect against floating-point rounding errors.
    value = max(0.0, min(1.0, value))

    return EARTH_RADIUS_METRES * 2 * math.atan2(
        math.sqrt(value),
        math.sqrt(1.0 - value),
    )


# --------------------------------------------------
# DUPLICATE DETECTION
# --------------------------------------------------


def get_place_quality_score(place):
    """Calculate the quality score of a place record."""

    category = place.get("category", "")

    if not isinstance(category, str):
        category = ""

    category = category.lower()

    score = CATEGORY_PRIORITY.get(category, 1)

    # Knowledge-base references.
    score += 3 if place.get("wikidata") else 0
    score += 2 if place.get("wikipedia") else 0

    # Useful place information.
    score += 2 if place.get("opening_hours") else 0
    score += 2 if place.get("website") else 0
    score += 1 if place.get("phone") else 0
    score += 1 if place.get("wheelchair") else 0
    score += 1 if place.get("fee") else 0

    return score



def deduplicate_places(places):
    """
    Remove duplicate representations of the same nearby place.

    Invalid coordinates and unwanted categories are rejected.

    When duplicates are found, prefer the record with
    the better category and richer metadata.
    """

    if not isinstance(places, list):
        return []

    selected = []

    for place in places:

        if not isinstance(place, dict):
            continue

        name = place.get("name", "")

        if not isinstance(name, str) or not name.strip():
            continue

        category = place.get("category", "")

        if not isinstance(category, str):
            category = ""

        category = category.lower()

        if category in EXCLUDED_CATEGORIES:
            continue

        coordinates = get_valid_coordinates(place)

        if coordinates is None:
            continue

        latitude, longitude = coordinates

        normalized_name = normalize_place_name(name)

        duplicate_index = None

        for index, existing in enumerate(selected):

            existing_name = normalize_place_name(
                existing.get("name", "")
            )

            if existing_name != normalized_name:
                continue

            existing_coordinates = get_valid_coordinates(existing)

            if existing_coordinates is None:
                continue

            existing_latitude, existing_longitude = (
                existing_coordinates
            )

            distance = distance_in_metres(
                latitude,
                longitude,
                existing_latitude,
                existing_longitude,
            )

            if distance <= DUPLICATE_DISTANCE_METRES:
                duplicate_index = index
                break

        # No duplicate found.
        if duplicate_index is None:
            selected.append(place)
            continue

        # Compare duplicate record quality.
        existing = selected[duplicate_index]

        current_score = get_place_quality_score(place)
        existing_score = get_place_quality_score(existing)

        if current_score > existing_score:
            selected[duplicate_index] = place

    return selected


# --------------------------------------------------
# PLACE SEARCH API
# --------------------------------------------------

@api_view(["GET"])
@permission_classes([AllowAny])
def search_places_api(request):
    """Search, validate, deduplicate and enrich places."""

    query = request.query_params.get("q", "").strip()
    city = request.query_params.get("city", "").strip()

    # ----------------------------------------------
    # 1. INPUT VALIDATION
    # ----------------------------------------------

    if not query:
        return Response(
            {"error": "Please provide a search query."},
            status=400,
        )

    if len(query) > 150 or len(city) > 100:
        return Response(
            {"error": "Search query or city is too long."},
            status=400,
        )

    search_query = f"{query}, {city}" if city else query

    # ----------------------------------------------
    # 2. CACHE KEY GENERATION
    # ----------------------------------------------

    cache_value = search_query.lower()

    cache_key = "place_search:" + hashlib.sha256(
        cache_value.encode("utf-8")
    ).hexdigest()

    # ----------------------------------------------
    # 3. RETURN CACHED RESULTS
    # ----------------------------------------------

    cached_results = cache.get(cache_key)

    if cached_results is not None:
        return Response({
            "status": "success",
            "source": "OpenStreetMap",
            "cached": True,
            "count": len(cached_results),
            "results": cached_results,
        })

    # ----------------------------------------------
    # 4. NOMINATIM RATE LIMIT LOCK
    # ----------------------------------------------

    if not cache.add(
        "nominatim_request_lock",
        True,
        timeout=NOMINATIM_LOCK_TIMEOUT,
    ):
        return Response(
            {
                "error": (
                    "Please wait before another new search."
                )
            },
            status=429,
        )

    try:

        # ------------------------------------------
        # 5. SEARCH PLACES
        # ------------------------------------------

        places = search_places(
            search_query,
            limit=10,
        )

        # ------------------------------------------
        # 6. VALIDATE AND REMOVE DUPLICATES
        # ------------------------------------------

        places = deduplicate_places(places)

        # ------------------------------------------
        # 7. ENRICH PLACE INFORMATION
        # ------------------------------------------

        enriched_places = []

        for place in places:

            enriched_place = enrich_place(place)

            enriched_places.append(enriched_place)

        # ------------------------------------------
        # 8. CACHE ENRICHED RESULTS
        # ------------------------------------------

        places = enriched_places

        cache.set(
            cache_key,
            places,
            timeout=PLACE_SEARCH_CACHE_TIMEOUT,
        )

        # ------------------------------------------
        # 9. RETURN SUCCESS RESPONSE
        # ------------------------------------------

        return Response({
            "status": "success",
            "source": "OpenStreetMap",
            "cached": False,
            "count": len(places),
            "results": places,
        })

    except RuntimeError as error:

        return Response(
            {"error": str(error)},
            status=502,
        )

    except Exception:
        logger.exception(
            "Unexpected error while searching or enriching places."
        )

        return Response(
            {
                "error": (
                    "Unable to process place search right now."
                )
            },
            status=502,
        )