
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
NEARBY_RADIUS_METRES = 1500
NEARBY_CACHE_TIMEOUT = 60 * 60 * 24

# Same normalized name within 50 metres is considered
# a duplicate attraction.
DUPLICATE_DISTANCE_METRES = 50


# --------------------------------------------------
# PLACE NAME NORMALIZATION
# --------------------------------------------------

def normalize_place_name(name):
    """Normalize a place name for duplicate comparison."""

    if not isinstance(name, str):
        return ""

    return " ".join(
        "".join(
            character.lower()
            if character.isalnum()
            else " "
            for character in name
        ).split()
    )


def filter_selected_place(results, place_name=None):
    """
    Exclude the selected place by its normalized name.

    Other nearby places are retained, even when they are
    geographically very close to the selected place.
    """

    if place_name is None:
        return list(results)

    if not isinstance(place_name, str):
        raise ValueError("Place name must be text.")

    place_name = place_name.strip()

    if not place_name:
        return list(results)

    if len(place_name) > 100:
        raise ValueError(
            "Place name must not exceed 100 characters."
        )

    selected_name = normalize_place_name(place_name)

    return [
        place
        for place in results
        if normalize_place_name(
            place.get("name", "")
        ) != selected_name
    ]


# --------------------------------------------------
# CATEGORY NORMALIZATION
# --------------------------------------------------


def get_place_category(tags):
    """Return a recognized visitor-place category, or None."""

    if not isinstance(tags, dict):
        return None

    # Reject ordinary commercial and business records.
    # Some OSM records have conflicting or incorrect historic tags.
    commercial_keys = {
        "shop",
        "office",
        "craft",
        "industrial",
        "commercial",
        "retail",
    }

    if any(tags.get(key) for key in commercial_keys):
        return None

    tourism_categories = {
        "attraction": "Attraction",
        "museum": "Museum",
        "viewpoint": "Viewpoint",
        "artwork": "Artwork",
        "gallery": "Art gallery",
        "zoo": "Zoo",
        "theme_park": "Theme park",
        "aquarium": "Aquarium",
    }

    historic_categories = {
        "monument": "Monument",
        "memorial": "Memorial",
        "castle": "Historic landmark",
        "city_gate": "Historic landmark",
        "fort": "Historic landmark",
        "tomb": "Historic landmark",
        "archaeological_site": "Archaeological site",
        "ruins": "Historic ruins",
        "building": "Historic building",
        "manor": "Historic building",
    }

    tourism = tags.get("tourism")
    historic = tags.get("historic")
    amenity = tags.get("amenity")
    leisure = tags.get("leisure")
    natural = tags.get("natural")

    if isinstance(tourism, str) and tourism in tourism_categories:
        return tourism_categories[tourism]

    if amenity == "place_of_worship":
        return "Place of worship"

    if isinstance(historic, str) and historic in historic_categories:
        return historic_categories[historic]

    if leisure == "park":
        return "Park"

    if leisure == "garden":
        return "Garden"

    if natural in {"water", "wood", "beach"}:
        return "Scenic nature"

    return None


# --------------------------------------------------
# PLACE QUALITY SCORING
# --------------------------------------------------

def get_place_quality_score(place):
    """Prefer informative records when removing duplicates."""

    category_scores = {
        "Attraction": 1,
        "Artwork": 2,
        "Place of worship": 3,
        "Historic landmark": 4,
        "Historic building": 4,
        "Historic ruins": 4,
        "Archaeological site": 4,
        "Monument": 5,
        "Museum": 5,
        "Palace": 5,
        "Park": 3,
        "Viewpoint": 3,
    }

    return (
        category_scores.get(place["category"], 1),
        bool(place["name"]),
    )


# --------------------------------------------------
# DISTANCE CALCULATION
# --------------------------------------------------

def calculate_distance_metres(lat1, lon1, lat2, lon2):
    """Calculate the geographic distance between two coordinates."""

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
# DUPLICATE REMOVAL
# --------------------------------------------------

def add_nearby_place(results, new_place):
    """Add a place while avoiding nearby duplicate records."""

    normalized_name = normalize_place_name(
        new_place["name"]
    )

    if not normalized_name:
        return

    for index, existing_place in enumerate(results):

        existing_name = normalize_place_name(
            existing_place["name"]
        )

        if normalized_name != existing_name:
            continue

        distance = calculate_distance_metres(
            existing_place["latitude"],
            existing_place["longitude"],
            new_place["latitude"],
            new_place["longitude"],
        )

        if distance <= DUPLICATE_DISTANCE_METRES:

            if (
                get_place_quality_score(new_place)
                > get_place_quality_score(existing_place)
            ):
                results[index] = new_place

            return

    # Append only once.
    results.append(new_place)


# --------------------------------------------------
# CACHE MANAGEMENT
# --------------------------------------------------

def get_nearby_cache_key(latitude, longitude, radius):
    """Create a versioned cache key for nearby-place searches."""

    return (
        f"nearby_places:v3:{latitude:.4f}:"
        f"{longitude:.4f}:{radius}"
    )


# --------------------------------------------------
# NEARBY PLACES SEARCH
# --------------------------------------------------

def search_nearby_places(
    latitude,
    longitude,
    radius=NEARBY_RADIUS_METRES,
    place_name=None,
):
    """
    Find named attractions near the supplied coordinates
    using OpenStreetMap's Overpass API.
    """

    # Validate boolean coordinates separately because bool
    # is a subclass of int in Python.
    if isinstance(latitude, bool) or isinstance(longitude, bool):
        raise ValueError(
            "Coordinates must be valid numbers."
        )

    try:
        latitude = float(latitude)
        longitude = float(longitude)
        radius = int(radius)

    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError(
            "Invalid coordinates or search radius."
        ) from exc

    if (
        not math.isfinite(latitude)
        or not math.isfinite(longitude)
    ):
        raise ValueError(
            "Coordinates must be finite numbers."
        )

    if not -90 <= latitude <= 90:
        raise ValueError(
            "Latitude is outside the valid range."
        )

    if not -180 <= longitude <= 180:
        raise ValueError(
            "Longitude is outside the valid range."
        )

    if not 100 <= radius <= 5000:
        raise ValueError(
            "Radius must be between 100 and 5000 metres."
        )

    if place_name is not None:
        if not isinstance(place_name, str):
            raise ValueError("Place name must be text.")

        place_name = place_name.strip()

        if len(place_name) > 100:
            raise ValueError(
                "Place name must not exceed 100 characters."
            )

    # --------------------------------------------------
    # CACHE CHECK
    # --------------------------------------------------

    cache_key = get_nearby_cache_key(
        latitude,
        longitude,
        radius,
    )

    cached_results = cache.get(cache_key)

    if cached_results is not None:
        return filter_selected_place(
            cached_results,
            place_name,
        )

    # --------------------------------------------------
    # OVERPASS QUERY
    # --------------------------------------------------

    query = f"""
    [out:json][timeout:10];
    (
        // Tourism attractions, museums, viewpoints, art galleries,
        // zoos, theme parks and aquariums.
        node(around:{radius},{latitude},{longitude})
            ["name"]
            ["tourism"~"attraction|museum|viewpoint|artwork|gallery|zoo|theme_park|aquarium"];

        way(around:{radius},{latitude},{longitude})
            ["name"]
            ["tourism"~"attraction|museum|viewpoint|artwork|gallery|zoo|theme_park|aquarium"];

        relation(around:{radius},{latitude},{longitude})
            ["name"]
            ["tourism"~"attraction|museum|viewpoint|artwork|gallery|zoo|theme_park|aquarium"];

        // Historic landmarks and archaeological places.
        node(around:{radius},{latitude},{longitude})
            ["name"]
            ["historic"];

        way(around:{radius},{latitude},{longitude})
            ["name"]
            ["historic"];

        relation(around:{radius},{latitude},{longitude})
            ["name"]
            ["historic"];

        // Temples and other places of worship.
        node(around:{radius},{latitude},{longitude})
            ["name"]
            ["amenity"="place_of_worship"];

        way(around:{radius},{latitude},{longitude})
            ["name"]
            ["amenity"="place_of_worship"];

        relation(around:{radius},{latitude},{longitude})
            ["name"]
            ["amenity"="place_of_worship"];

        // Parks and gardens.
        node(around:{radius},{latitude},{longitude})
            ["name"]
            ["leisure"~"park|garden"];

        way(around:{radius},{latitude},{longitude})
            ["name"]
            ["leisure"~"park|garden"];

        relation(around:{radius},{latitude},{longitude})
            ["name"]
            ["leisure"~"park|garden"];

        // Named scenic natural places.
        node(around:{radius},{latitude},{longitude})
            ["name"]
            ["natural"~"water|wood|beach"];

        way(around:{radius},{latitude},{longitude})
            ["name"]
            ["natural"~"water|wood|beach"];

        relation(around:{radius},{latitude},{longitude})
            ["name"]
            ["natural"~"water|wood|beach"];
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
            "Unable to retrieve nearby places right now."
        ) from exc

    except ValueError as exc:
        raise RuntimeError(
            "Invalid response received from the nearby places service."
        ) from exc

    if not isinstance(data, dict):
        raise RuntimeError(
            "Unexpected nearby places response."
        )

    elements = data.get("elements", [])

    if not isinstance(elements, list):
        raise RuntimeError(
            "Invalid nearby places data."
        )

    # --------------------------------------------------
    # PROCESS AND NORMALIZE RESULTS
    # --------------------------------------------------

    results = []
    seen = set()

    for element in elements:

        if not isinstance(element, dict):
            continue

        tags = element.get("tags")

        if not isinstance(tags, dict):
            continue

        # Prefer English names when available.
        display_name = (
            tags.get("name:en")
            or tags.get("name")
        )

        if (
            not isinstance(display_name, str)
            or not display_name.strip()
        ):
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
            or place_type not in {
                "node",
                "way",
                "relation",
            }
        ):
            continue

        # Reject repeated OpenStreetMap records.
        unique_key = (place_type, place_id)

        if unique_key in seen:
            continue

        seen.add(unique_key)

        # Convert raw OSM tags into readable categories.
        category = get_place_category(tags)

        if category is None:
            continue

        # Build the normalized place record.
        new_place = {
            "name": display_name.strip(),
            "latitude": lat,
            "longitude": lon,
            "category": category,
            "distance_metres": round(
                calculate_distance_metres(
                    latitude,
                    longitude,
                    lat,
                    lon,
                )
            ),
            "source": "OpenStreetMap",
            "source_url": (
                f"https://www.openstreetmap.org/"
                f"{place_type}/{place_id}"
            ),
            "wikidata": (
                tags.get("wikidata")
                if isinstance(tags.get("wikidata"), str)
                else None
            ),
            "wikipedia": (
                tags.get("wikipedia")
                if isinstance(tags.get("wikipedia"), str)
                else None
            ),
        }

        # Add the record through the duplicate checker.
        add_nearby_place(results, new_place)

    # --------------------------------------------------
    # SORT AND LIMIT RESULTS
    # --------------------------------------------------

    results.sort(
        key=lambda place: place["distance_metres"]
    )

    results = results[:20]

    # --------------------------------------------------
    # CACHE RESULTS
    # --------------------------------------------------

    cache.set(
        cache_key,
        results,
        NEARBY_CACHE_TIMEOUT,
    )

    return filter_selected_place(
        results,
        place_name,
    )
