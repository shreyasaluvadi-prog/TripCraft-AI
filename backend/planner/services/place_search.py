
import requests


NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"

HEADERS = {
    "User-Agent": "TripCraftAI/1.0 (academic travel planning project)"
}


def search_places(query, limit=10):
    """
    Search for real places using OpenStreetMap Nominatim.

    Extracts basic place information and optional metadata
    when those fields are available in OpenStreetMap.
    """

    if not isinstance(query, str) or not query.strip():
        raise ValueError("Search query cannot be empty.")

    if not isinstance(limit, int) or isinstance(limit, bool):
        raise ValueError("Limit must be an integer.")

    if not 1 <= limit <= 10:
        raise ValueError("Limit must be between 1 and 10.")

    params = {
        "q": query.strip(),
        "format": "jsonv2",
        "addressdetails": 1,
        "extratags": 1,
        "limit": limit,
    }

    try:
        response = requests.get(
            NOMINATIM_URL,
            params=params,
            headers=HEADERS,
            timeout=10,
        )

        response.raise_for_status()
        results = response.json()

    except requests.RequestException as error:
        raise RuntimeError(
            "Unable to connect to the place search service."
        ) from error

    except ValueError as error:
        raise RuntimeError(
            "Invalid response received from the place search service."
        ) from error

    if not isinstance(results, list):
        raise RuntimeError(
            "Unexpected response format from the place search service."
        )

    places = []

    for item in results:

        if not isinstance(item, dict):
            continue

        address = item.get("address")

        if not isinstance(address, dict):
            address = {}

        extratags = item.get("extratags")

        if not isinstance(extratags, dict):
            extratags = {}

        display_name = item.get("display_name") or ""

        if not isinstance(display_name, str):
            display_name = ""

        name = item.get("name")

        if not isinstance(name, str) or not name.strip():
            name = display_name.split(",")[0].strip()

        places.append({
            "name": name,
            "address": display_name,
            "latitude": item.get("lat"),
            "longitude": item.get("lon"),

            "category": item.get("type", ""),

            "city": (
                address.get("city")
                or address.get("town")
                or address.get("village")
                or ""
            ),

            "country": address.get("country", ""),

            # OpenStreetMap source information.
            "source": "OpenStreetMap",
            "source_url": "https://www.openstreetmap.org/",

            # Optional place information.
            "opening_hours": extratags.get("opening_hours"),
            "website": (
                extratags.get("website")
                or extratags.get("contact:website")
            ),
            "phone": (
                extratags.get("phone")
                or extratags.get("contact:phone")
            ),
            "wheelchair": extratags.get("wheelchair"),
            "fee": extratags.get("fee"),

            # Knowledge-base references.
            "wikidata": extratags.get("wikidata"),
            "wikipedia": extratags.get("wikipedia"),
        })

    return places
