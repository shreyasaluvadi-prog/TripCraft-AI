
import hashlib
import json

import requests

from urllib.parse import quote
from html import unescape
from bs4 import BeautifulSoup

from django.core.cache import cache


# --------------------------------------------------
# API CONFIGURATION
# --------------------------------------------------

WIKIDATA_API_URL = "https://www.wikidata.org/w/api.php"
WIKIMEDIA_API_URL = "https://commons.wikimedia.org/w/api.php"

HEADERS = {
    "User-Agent": (
        "TripCraftAI/1.0 "
        "(academic travel planning project)"
    )
}

TIMEOUT = 8

# Cache successful enrichment for seven days.
ENRICHMENT_CACHE_TIMEOUT = 7 * 24 * 60 * 60

# Cache incomplete enrichment for one hour.
# This avoids repeatedly requesting unavailable information.
EMPTY_ENRICHMENT_CACHE_TIMEOUT = 60 * 60


# --------------------------------------------------
# CACHE KEY GENERATION
# --------------------------------------------------

def get_enrichment_cache_key(place):
    """
    Generate a deterministic cache key for a place.

    The key uses identifying place information so that
    different places do not share enrichment results.
    """

    cache_data = {
        "name": place.get("name", ""),
        "city": place.get("city", ""),
        "wikidata": place.get("wikidata", ""),
        "wikipedia": place.get("wikipedia", ""),
    }

    serialized_data = json.dumps(
        cache_data,
        sort_keys=True,
        ensure_ascii=True,
    )

    digest = hashlib.sha256(
        serialized_data.encode("utf-8")
    ).hexdigest()

    return f"place_enrichment:{digest}"


# --------------------------------------------------
# ATTRIBUTION CLEANING
# --------------------------------------------------

def clean_attribution(value):
    """Convert Wikimedia attribution HTML into readable text."""

    if not value:
        return ""

    return BeautifulSoup(
        unescape(value),
        "html.parser",
    ).get_text(" ", strip=True)

def get_metadata_value(metadata, key):
    """
    Safely retrieve a value from Wikimedia metadata.
    """

    if not isinstance(metadata, dict):
        return ""

    item = metadata.get(key)

    if not isinstance(item, dict):
        return ""

    value = item.get("value", "")

    if not isinstance(value, str):
        return ""

    return value

# --------------------------------------------------
# WIKIDATA ENTITY
# --------------------------------------------------

def get_wikidata_entity(wikidata_id):
    """Retrieve a Wikidata entity using its QID."""

    if (
        not isinstance(wikidata_id, str)
        or not wikidata_id.startswith("Q")
        or not wikidata_id[1:].isdigit()
    ):
        return None

    response = requests.get(
        WIKIDATA_API_URL,
        params={
            "action": "wbgetentities",
            "ids": wikidata_id,
            "format": "json",
            "props": "claims|descriptions",
        },
        headers=HEADERS,
        timeout=TIMEOUT,
    )

    response.raise_for_status()

    data = response.json()

    if not isinstance(data, dict):
        return None

    entities = data.get("entities", {})

    if not isinstance(entities, dict):
        return None

    entity = entities.get(wikidata_id)

    if not isinstance(entity, dict):
        return None

    if entity.get("missing") is not None:
        return None

    return entity


# --------------------------------------------------
# WIKIMEDIA IMAGE DETAILS
# --------------------------------------------------

def get_image_details(image_name):
    """Retrieve an image URL and attribution from Wikimedia Commons."""

    if not isinstance(image_name, str) or not image_name.strip():
        return None, None

    response = requests.get(
        WIKIMEDIA_API_URL,
        params={
            "action": "query",
            "titles": f"File:{image_name}",
            "prop": "imageinfo",
            "iiprop": "url|extmetadata",
            "format": "json",
        },
        headers=HEADERS,
        timeout=TIMEOUT,
    )

    response.raise_for_status()

    data = response.json()

    if not isinstance(data, dict):
        return None, None

    query_data = data.get("query")

    if not isinstance(query_data, dict):
        return None, None

    pages = query_data.get("pages")

    if not isinstance(pages, dict):
        return None, None

    for page in pages.values():

        if not isinstance(page, dict):
            continue

        image_info = page.get("imageinfo", [])

        if not isinstance(image_info, list) or not image_info:
            continue

        info = image_info[0]

        if not isinstance(info, dict):
            continue

        image_url = info.get("url")

        if not image_url:
            continue

        metadata = info.get("extmetadata", {})

        if not isinstance(metadata, dict):
            metadata = {}

        attribution = {
            "artist": clean_attribution(
                get_metadata_value(metadata, "Artist")
            ),
            "license": clean_attribution(
                get_metadata_value(metadata, "LicenseShortName")
            ),
            "license_url": get_metadata_value(
                metadata,
                "LicenseUrl",
            ),
            "artist_url": None,
        }

        return image_url, attribution

    return None, None


# --------------------------------------------------
# WIKIDATA IMAGE
# --------------------------------------------------

def get_wikimedia_image(entity):
    """Retrieve an image using the Wikidata P18 image claim."""

    if not isinstance(entity, dict):
        return None, None

    claims = entity.get("claims", {})

    if not isinstance(claims, dict):
        return None, None

    images = claims.get("P18", [])

    if not isinstance(images, list) or not images:
        return None, None

    image_claim = images[0]

    if not isinstance(image_claim, dict):
        return None, None

    
    mainsnak = image_claim.get("mainsnak")

    if not isinstance(mainsnak, dict):
        return None, None

    datavalue = mainsnak.get("datavalue")

    if not isinstance(datavalue, dict):
        return None, None

    image_name = datavalue.get("value")

    if not isinstance(image_name, str) or not image_name.strip():
        return None, None

    return get_image_details(image_name)


    if not isinstance(image_name, str):
        return None, None

    return get_image_details(image_name)


# --------------------------------------------------
# WIKIMEDIA COMMONS SEARCH
# --------------------------------------------------


def search_wikimedia_image(place):
    """
    Search Wikimedia Commons for a relevant place image.

    Prefers results matching both place name and city.
    """

    if not isinstance(place, dict):
        return None, None

    name = place.get("name", "")
    city = place.get("city", "")

    if not isinstance(name, str):
        return None, None

    if not isinstance(city, str):
        city = ""

    name = name.strip()
    city = city.strip()

    if not name:
        return None, None

    generic_words = {
        "amusement", "park", "theme", "water",
        "place", "attraction", "the", "of", "in",
    }

    name_tokens = [
        token.lower()
        for token in name.replace("-", " ").split()
        if token.lower() not in generic_words
    ]

    if not name_tokens:
        return None, None

    primary_token = max(name_tokens, key=len)

    search_terms = [
        f'"{name}" {city}'.strip(),
        f"{primary_token} {city}".strip(),
        name,
    ]

    seen_titles = set()

    for search_term in search_terms:
        try:
            response = requests.get(
                WIKIMEDIA_API_URL,
                params={
                    "action": "query",
                    "generator": "search",
                    "gsrsearch": f"filetype:bitmap {search_term}",
                    "gsrnamespace": 6,
                    "gsrlimit": 10,
                    "prop": "imageinfo",
                    "iiprop": "url|extmetadata",
                    "format": "json",
                },
                headers=HEADERS,
                timeout=TIMEOUT,
            )

            response.raise_for_status()
            data = response.json()

            if not isinstance(data, dict):
                continue

            query_data = data.get("query")

            if not isinstance(query_data, dict):
                continue

            pages = query_data.get("pages")

            if not isinstance(pages, dict):
                continue

            candidates = []

            for page in pages.values():
                if not isinstance(page, dict):
                    continue

                title = page.get("title", "")

                if not title or title in seen_titles:
                    continue

                seen_titles.add(title)

                image_info = page.get("imageinfo", [])

                if not isinstance(image_info, list) or not image_info:
                    continue

                info = image_info[0]

                if not isinstance(info, dict):
                    continue

                metadata = info.get("extmetadata", {})

                if not isinstance(metadata, dict):
                    metadata = {}

                categories = clean_attribution(
                    get_metadata_value(metadata, "Categories")
                )

                description = clean_attribution(
                    get_metadata_value(metadata, "ImageDescription")
                )

                searchable_text = " ".join([
                    title,
                    categories,
                    description,
                ]).lower().replace("_", " ")

                matched_name = any(
                    token in searchable_text
                    for token in name_tokens
                )

                if not matched_name:
                    continue

                city_match = (
                    bool(city)
                    and city.lower() in searchable_text
                )

                score = (
                    (10 if city_match else 0)
                    + sum(
                        2
                        for token in name_tokens
                        if token in searchable_text
                    )
                )

                candidates.append((score, info, metadata))

            if candidates:
                candidates.sort(
                    key=lambda candidate: candidate[0],
                    reverse=True,
                )

                _, info, metadata = candidates[0]

                image_url = info.get("url")

                if not image_url:
                    continue

                attribution = {
                    "artist": clean_attribution(
                        get_metadata_value(metadata, "Artist")
                    ),
                    "license": clean_attribution(
                        get_metadata_value(metadata, "LicenseShortName")
                    ),
                    "license_url": get_metadata_value(
                        metadata,
                        "LicenseUrl",
                    ),
                    "artist_url": None,
                }

                return image_url, attribution

        except (requests.RequestException, ValueError):
            continue

    return None, None



# --------------------------------------------------
# WIKIPEDIA DESCRIPTION
# --------------------------------------------------

def get_wikipedia_description(wikipedia_tag):
    """Retrieve a Wikipedia summary using an OSM Wikipedia tag."""

    if (
        not isinstance(wikipedia_tag, str)
        or ":" not in wikipedia_tag
    ):
        return None

    language, title = wikipedia_tag.split(":", 1)

    if (
        not language
        or not title
        or not language.isalnum()
    ):
        return None

    url = (
        f"https://{language}.wikipedia.org/api/rest_v1/page/summary/"
        f"{quote(title.replace(' ', '_'), safe='')}"
    )

    response = requests.get(
        url,
        headers=HEADERS,
        timeout=TIMEOUT,
    )

    if response.status_code == 404:
        return None

    response.raise_for_status()

    data = response.json()

    if not isinstance(data, dict):
        return None

    if data.get("type") == "disambiguation":
        return None

    description = data.get("extract")

    if not isinstance(description, str):
        return None

    return description.strip() or None


# --------------------------------------------------
# WIKIDATA DESCRIPTION
# --------------------------------------------------

def get_wikidata_description(entity, language="en"):
    """Retrieve a place description from Wikidata."""

    if not isinstance(entity, dict):
        return None

    descriptions = entity.get("descriptions", {})

    if not isinstance(descriptions, dict):
        return None

    language_data = descriptions.get(language, {})

    if not isinstance(language_data, dict):
        return None

    description = language_data.get("value")

    if not isinstance(description, str):
        return None

    return description.strip() or None


# --------------------------------------------------
# PLACE ENRICHMENT
# --------------------------------------------------

def _build_enriched_place(place):
    """
    Perform external requests and enrich a place.

    This function is separated from enrich_place so
    caching can be handled independently.
    """

    enriched = {
        **place,
        "image_url": None,
        "description": None,
        "image_attribution": None,
        "description_source": None,
    }

    wikidata_id = place.get("wikidata")
    wikipedia_tag = place.get("wikipedia")

    entity = None

    # Step 1: Retrieve Wikidata entity.
    if wikidata_id:

        try:
            entity = get_wikidata_entity(wikidata_id)

        except (requests.RequestException, ValueError):
            entity = None

    # Step 2: Try the Wikidata image.
    if entity:

        try:
            image_url, attribution = get_wikimedia_image(entity)

            if image_url:
                enriched["image_url"] = image_url
                enriched["image_attribution"] = attribution

        except (requests.RequestException, ValueError):
            pass

    # Step 3: Search Wikimedia Commons as fallback.
    if not enriched["image_url"]:

        try:
            image_url, attribution = search_wikimedia_image(place)

            if image_url:
                enriched["image_url"] = image_url
                enriched["image_attribution"] = attribution

        except (requests.RequestException, ValueError):
            pass

    
    # Step 4: Try Wikipedia description.
    if wikipedia_tag:

        try:
            description = get_wikipedia_description(
                wikipedia_tag
            )

            if description:
                enriched["description"] = description

                language, title = wikipedia_tag.split(":", 1)

                article_title = quote(
                    title.replace(" ", "_"),
                    safe="",
                )

                enriched["description_source"] = (
                    f"https://{language}.wikipedia.org/wiki/"
                    f"{article_title}"
                )

        except (requests.RequestException, ValueError):
            pass


    # Step 5: Use Wikidata description as fallback.
    if not enriched["description"] and entity:

        description = get_wikidata_description(entity)

        if description:
            enriched["description"] = description

            enriched["description_source"] = (
                f"https://www.wikidata.org/wiki/{wikidata_id}"
            )

    return enriched


# --------------------------------------------------
# PUBLIC ENRICHMENT FUNCTION
# --------------------------------------------------

def enrich_place(place):
    """
    Enrich a place and cache its result.

    Successful enrichment is cached for seven days.

    Incomplete enrichment is cached for one hour.
    """

    if not isinstance(place, dict):
        raise ValueError("Place must be a dictionary.")

    cache_key = get_enrichment_cache_key(place)

    # Step 1: Check cache.
    cached_result = cache.get(cache_key)

    if cached_result is not None:
        return cached_result

    # Step 2: Enrich place using external services.
    enriched = _build_enriched_place(place)

    # Step 3: Select cache duration.
    has_enrichment = bool(
        enriched.get("image_url")
        or enriched.get("description")
    )

    if has_enrichment:
        timeout = ENRICHMENT_CACHE_TIMEOUT
    else:
        timeout = EMPTY_ENRICHMENT_CACHE_TIMEOUT

    # Step 4: Store result.
    cache.set(
        cache_key,
        enriched,
        timeout=timeout,
    )

    return enriched
