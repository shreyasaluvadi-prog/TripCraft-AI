
import math

import requests
from django.core.cache import cache


# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

OVERPASS_API_URL = (
    "https://ovp.dresel.systems/api-as/interpreter"
)

HEADERS = {
    "User-Agent": "TripCraftAI/1.0 (academic travel planning project)"
}

TIMEOUT = 15
FOOD_RADIUS_METRES = 1500
FOOD_CACHE_TIMEOUT = 60 * 60 * 24
DUPLICATE_DISTANCE_METRES = 50
MAX_RESULTS = 20


# --------------------------------------------------
# FOOD CATEGORIES
# --------------------------------------------------

FOOD_CATEGORIES = {
    "restaurant": "Restaurant",
    "cafe": "Café",
    "fast_food": "Fast food",
    "food_court": "Food court",
    "ice_cream": "Ice cream shop",
    "bakery": "Bakery",
}

SUPPORTED_CATEGORIES = set(FOOD_CATEGORIES)


# --------------------------------------------------
# DISTANCE CALCULATION
# --------------------------------------------------

def calculate_distance_metres(lat1, lon1, lat2, lon2):
    """Calculate geographic distance using the Haversine formula."""

    earth_radius = 6371000

    lat1 = math.radians(lat1)
    lon1 = math.radians(lon1)
    lat2 = math.radians(lat2)
    lon2 = math.radians(lon2)

    delta_lat = lat2 - lat1
    delta_lon = lon2 - lon1

    a = (
        math.sin(delta_lat / 2) ** 2
        + math.cos(lat1)
        * math.cos(lat2)
        * math.sin(delta_lon / 2) ** 2
    )

    a = min(1.0, max(0.0, a))

    return earth_radius * 2 * math.atan2(
        math.sqrt(a),
        math.sqrt(1 - a),
    )


# --------------------------------------------------
# NAME NORMALIZATION
# --------------------------------------------------

def normalize_food_name(name):
    """Normalize food-place names for duplicate comparison."""

    if not isinstance(name, str):
        return ""

    return " ".join(
        "".join(
            character.lower() if character.isalnum() else " "
            for character in name
        ).split()
    )


# --------------------------------------------------
# CATEGORY DETECTION
# --------------------------------------------------

def get_food_category(tags):
    """Return a recognized food category from OSM tags."""

    if not isinstance(tags, dict):
        return None

    amenity = tags.get("amenity")
    shop = tags.get("shop")

    if amenity in {
        "restaurant",
        "cafe",
        "fast_food",
        "food_court",
        "ice_cream",
    }:
        return FOOD_CATEGORIES[amenity]

    if shop == "bakery":
        return FOOD_CATEGORIES["bakery"]

    if shop == "ice_cream":
        return FOOD_CATEGORIES["ice_cream"]

    return None


# --------------------------------------------------
# CACHE MANAGEMENT
# --------------------------------------------------

def get_food_cache_key(latitude, longitude, radius, category):
    """Create a separate versioned cache key for food searches."""

    return (
        f"food_places:v1:{latitude:.4f}:"
        f"{longitude:.4f}:{radius}:{category or 'all'}"
    )


# --------------------------------------------------
# DUPLICATE REMOVAL
# --------------------------------------------------

def add_food_place(results, new_place):
    """Avoid duplicate food-place records within 50 metres."""

    normalized_name = normalize_food_name(new_place["name"])

    if not normalized_name:
        return

    for existing_place in results:

        if normalize_food_name(existing_place["name"]) != normalized_name:
            continue

        distance = calculate_distance_metres(
            existing_place["latitude"],
            existing_place["longitude"],
            new_place["latitude"],
            new_place["longitude"],
        )

        if distance <= DUPLICATE_DISTANCE_METRES:
            return

    results.append(new_place)


# --------------------------------------------------
# FOOD PLACES SEARCH
# --------------------------------------------------

def search_food_places(
    latitude,
    longitude,
    radius=FOOD_RADIUS_METRES,
    category=None,
):
    """
    Find nearby restaurants, cafés and other food places
    using OpenStreetMap's Overpass API.
    """

    # Validate coordinates.
    if isinstance(latitude, bool) or isinstance(longitude, bool):
        raise ValueError("Coordinates must be valid numbers.")

    try:
        latitude = float(latitude)
        longitude = float(longitude)
        radius = int(radius)

    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError(
            "Invalid coordinates or search radius."
        ) from exc

    if not math.isfinite(latitude) or not math.isfinite(longitude):
        raise ValueError("Coordinates must be finite numbers.")

    if not -90 <= latitude <= 90:
        raise ValueError("Latitude is outside the valid range.")

    if not -180 <= longitude <= 180:
        raise ValueError("Longitude is outside the valid range.")

    if not 100 <= radius <= 5000:
        raise ValueError(
            "Radius must be between 100 and 5000 metres."
        )

    # Validate optional category.
    if category is not None:
        if not isinstance(category, str):
            raise ValueError("Food category must be text.")

        category = category.strip().lower()

        if not category:
            category = None

        elif category not in SUPPORTED_CATEGORIES:
            raise ValueError(
                "Unsupported food category. Choose restaurant, "
                "cafe, fast_food, food_court, ice_cream or bakery."
            )

    # --------------------------------------------------
    # CACHE CHECK
    # --------------------------------------------------

    cache_key = get_food_cache_key(
        latitude,
        longitude,
        radius,
        category,
    )

    cached_results = cache.get(cache_key)

    if cached_results is not None:
        return cached_results

    # --------------------------------------------------
    # OVERPASS QUERY
    # --------------------------------------------------

    category_filter = (
        f'["amenity"="{category}"]'
        if category in {
            "restaurant",
            "cafe",
            "fast_food",
            "food_court",
            "ice_cream",
        }
        else f'["shop"="{category}"]'
    ) if category else None

    if category_filter:
        query_filters = [category_filter]

    elif category is None:
        query_filters = [
            '["amenity"~"restaurant|cafe|fast_food|food_court|ice_cream"]',
            '["shop"~"bakery|ice_cream"]',
        ]

    else:
        query_filters = []

    query_parts = []

    for food_filter in query_filters:
        for element_type in ("node", "way", "relation"):
            query_parts.append(
                f"""
                {element_type}(around:{radius},{latitude},{longitude})
                    ["name"]
                    {food_filter};
                """
            )

    query = f"""
    [out:json][timeout:10];
    (
        {"".join(query_parts)}
    );
    out center tags;
    """

    # --------------------------------------------------
    # API REQUEST
    # --------------------------------------------------

    try:
        response = requests.post(
            OVERPASS_API_URL,
            data={"data": query},
            headers=HEADERS,
            timeout=TIMEOUT,
        )

        response.raise_for_status()
        data = response.json()

    except requests.RequestException as exc:
        raise RuntimeError(
            "Unable to retrieve nearby food places right now."
        ) from exc

    except ValueError as exc:
        raise RuntimeError(
            "Invalid response received from the food places service."
        ) from exc

    if not isinstance(data, dict):
        raise RuntimeError("Unexpected food places response.")

    elements = data.get("elements", [])

    if not isinstance(elements, list):
        raise RuntimeError("Invalid food places data.")

    # --------------------------------------------------
    # PROCESS RESULTS
    # --------------------------------------------------

    results = []
    seen = set()

    for element in elements:

        if not isinstance(element, dict):
            continue

        tags = element.get("tags")

        if not isinstance(tags, dict):
            continue

        display_name = (
            tags.get("name:en")
            or tags.get("name")
        )

        if not isinstance(display_name, str) or not display_name.strip():
            continue

        food_category = get_food_category(tags)

        if food_category is None:
            continue

        if category and food_category != FOOD_CATEGORIES[category]:
            continue

        coordinates = element.get("center", element)

        if not isinstance(coordinates, dict):
            continue

        try:
            lat = float(coordinates.get("lat"))
            lon = float(coordinates.get("lon"))

        except (TypeError, ValueError, OverflowError):
            continue

        if (
            not math.isfinite(lat)
            or not math.isfinite(lon)
            or not -90 <= lat <= 90
            or not -180 <= lon <= 180
        ):
            continue

        place_id = element.get("id")
        place_type = element.get("type")

        if (
            place_id is None
            or place_type not in {"node", "way", "relation"}
        ):
            continue

        unique_key = (place_type, place_id)

        if unique_key in seen:
            continue

        seen.add(unique_key)

        # --------------------------------------------------
        # NORMALIZED FOOD RECORD
        # --------------------------------------------------

        new_place = {
            "name": display_name.strip(),
            "latitude": lat,
            "longitude": lon,
            "category": food_category,
            "distance_metres": round(
                calculate_distance_metres(
                    latitude,
                    longitude,
                    lat,
                    lon,
                )
            ),
            "cuisine": tags.get("cuisine"),
            "opening_hours": tags.get("opening_hours"),
            "website": tags.get("website"),
            "phone": tags.get("phone"),
            "outdoor_seating": tags.get("outdoor_seating"),
            "takeaway": tags.get("takeaway"),
            "delivery": tags.get("delivery"),
            "source": "OpenStreetMap",
            "source_url": (
                f"https://www.openstreetmap.org/"
                f"{place_type}/{place_id}"
            ),
            "price_status": "unavailable",
            "price": None,
        }

        add_food_place(results, new_place)

    # --------------------------------------------------
    # SORT AND LIMIT
    # --------------------------------------------------

    results.sort(
        key=lambda place: place["distance_metres"]
    )

    results = results[:MAX_RESULTS]

    # --------------------------------------------------
    # CACHE RESULTS
    # --------------------------------------------------

    cache.set(
        cache_key,
        results,
        FOOD_CACHE_TIMEOUT,
    )

    return results
