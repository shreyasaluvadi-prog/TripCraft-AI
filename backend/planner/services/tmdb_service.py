
import logging

import requests
from django.conf import settings
from django.core.cache import cache


logger = logging.getLogger(__name__)

TMDB_BASE_URL = "https://api.tmdb.org/3"
TMDB_IMAGE_BASE_URL = "https://image.tmdb.org/t/p/w500"
TMDB_BACKDROP_BASE_URL = "https://image.tmdb.org/t/p/w1280"

TMDB_TIMEOUT = 15
TMDB_CACHE_TIMEOUT = 60 * 15


class TMDBServiceError(Exception):
    """Raised when TMDB requests fail."""


def _get_headers():
    token = getattr(
        settings,
        "TMDB_API_READ_ACCESS_TOKEN",
        "",
    )

    if not token:
        raise TMDBServiceError(
            "TMDB API Read Access Token is not configured."
        )

    return {
        "Authorization": f"Bearer {token}",
        "accept": "application/json",
    }


def _make_request(endpoint, params=None):
    url = f"{TMDB_BASE_URL}/{endpoint.lstrip('/')}"

    try:
        response = requests.get(
            url,
            headers=_get_headers(),
            params=params or {},
            timeout=TMDB_TIMEOUT,
        )

        response.raise_for_status()
        return response.json()

    except requests.exceptions.Timeout as exc:
        logger.warning(
            "TMDB request timed out for endpoint: %s",
            endpoint,
        )
        raise TMDBServiceError(
            "TMDB request timed out. Please try again."
        ) from exc

    except requests.exceptions.HTTPError as exc:
        status_code = (
            exc.response.status_code
            if exc.response is not None
            else None
        )

        logger.warning(
            "TMDB returned HTTP status %s.",
            status_code,
        )

        if status_code == 401:
            message = "TMDB authentication failed. Check your API token."
        elif status_code == 429:
            message = "TMDB request limit reached. Please try again later."
        else:
            message = "Unable to retrieve movie information from TMDB."

        raise TMDBServiceError(message) from exc

    except requests.exceptions.RequestException as exc:
        logger.warning("TMDB connection failed: %s", exc)
        raise TMDBServiceError(
            "Unable to connect to TMDB. Please try again."
        ) from exc

    except ValueError as exc:
        raise TMDBServiceError(
            "TMDB returned an invalid response."
        ) from exc


def get_movie_genres():
    """Retrieve and cache TMDB movie genre names."""

    cache_key = "tmdb_movie_genres_en"
    cached_data = cache.get(cache_key)

    if cached_data is not None:
        return cached_data

    data = _make_request(
        "genre/movie/list",
        params={"language": "en"},
    )

    genres = {
        genre["id"]: genre["name"]
        for genre in data.get("genres", [])
    }

    cache.set(
        cache_key,
        genres,
        TMDB_CACHE_TIMEOUT * 24,
    )

    return genres


def _format_movie(movie, genre_map=None):
    poster_path = movie.get("poster_path")
    backdrop_path = movie.get("backdrop_path")

    genre_ids = movie.get("genre_ids", [])

    if not genre_ids and movie.get("genres"):
        genre_ids = [
            genre["id"]
            for genre in movie.get("genres", [])
        ]

    genre_names = []

    if genre_map:
        genre_names = [
            genre_map[genre_id]
            for genre_id in genre_ids
            if genre_id in genre_map
        ]
    elif movie.get("genres"):
        genre_names = [
            genre["name"]
            for genre in movie.get("genres", [])
        ]

    return {
        "id": movie.get("id"),
        "title": movie.get("title") or movie.get("original_title"),
        "original_title": movie.get("original_title"),
        "overview": movie.get("overview") or "",
        "poster": (
            f"{TMDB_IMAGE_BASE_URL}{poster_path}"
            if poster_path
            else None
        ),
        "backdrop": (
            f"{TMDB_BACKDROP_BASE_URL}{backdrop_path}"
            if backdrop_path
            else None
        ),
        "release_date": movie.get("release_date") or "",
        "rating": movie.get("vote_average"),
        "vote_count": movie.get("vote_count", 0),
        "language": movie.get("original_language"),
        "genre_ids": genre_ids,
        "genres": genre_names,
        "popularity": movie.get("popularity"),
        "adult": movie.get("adult", False),
        "source": "TMDB",
    }


def discover_movies(category="now_playing", page=1):
    """
    Discover movies for India.

    Supported categories:
    now_playing, upcoming, popular
    """

    allowed_categories = {
        "now_playing",
        "upcoming",
        "popular",
    }

    if category not in allowed_categories:
        raise ValueError("Invalid movie discovery category.")

    page = max(1, min(int(page), 500))

    cache_key = f"tmdb_discover_{category}_IN_{page}"
    cached_data = cache.get(cache_key)

    if cached_data is not None:
        return cached_data

    params = {
        "language": "en-IN",
        "region": "IN",
        "page": page,
    }

    data = _make_request(
        f"movie/{category}",
        params=params,
    )

    try:
        genre_map = get_movie_genres()

    except TMDBServiceError as exc:
        logger.warning(
            "TMDB genre metadata unavailable. "
            "Continuing without genre names: %s",
            exc,
        )
        genre_map = {}

    result = {
        "page": data.get("page", page),
        "total_pages": data.get("total_pages", 0),
        "total_results": data.get("total_results", 0),
        "results": [
            _format_movie(movie, genre_map)
            for movie in data.get("results", [])
        ],
        "source": "TMDB",
        "region": "IN",
    }

    cache.set(
        cache_key,
        result,
        TMDB_CACHE_TIMEOUT,
    )

    return result


def search_tmdb_movies(query, page=1):
    """Search TMDB movies by title."""

    if not isinstance(query, str):
        raise ValueError("A valid movie search query is required.")

    query = query.strip()

    if len(query) < 2:
        raise ValueError(
            "Please enter at least two characters."
        )

    page = max(1, min(int(page), 500))

    cache_key = f"tmdb_search_{query.lower()}_IN_{page}"
    cached_data = cache.get(cache_key)

    if cached_data is not None:
        return cached_data

    params = {
        "query": query,
        "language": "en-IN",
        "region": "IN",
        "page": page,
        "include_adult": "false",
    }

    data = _make_request(
        "search/movie",
        params=params,
    )

    try:
        genre_map = get_movie_genres()

    except TMDBServiceError as exc:
        logger.warning(
            "TMDB genre metadata unavailable during movie search. "
            "Continuing without genre names: %s",
            exc,
        )
        genre_map = {}

    result = {
        "page": data.get("page", page),
        "total_pages": data.get("total_pages", 0),
        "total_results": data.get("total_results", 0),
        "results": [
            _format_movie(movie, genre_map)
            for movie in data.get("results", [])
        ],
        "source": "TMDB",
        "region": "IN",
    }

    cache.set(
        cache_key,
        result,
        TMDB_CACHE_TIMEOUT,
    )

    return result


def get_movie_details(movie_id):
    """Retrieve detailed movie information and available trailers."""

    try:
        movie_id = int(movie_id)
    except (TypeError, ValueError) as exc:
        raise ValueError("A valid movie ID is required.") from exc

    if movie_id <= 0:
        raise ValueError("A valid movie ID is required.")

    cache_key = f"tmdb_movie_details_{movie_id}"
    cached_data = cache.get(cache_key)

    if cached_data is not None:
        return cached_data

    data = _make_request(
        f"movie/{movie_id}",
        params={
            "language": "en-IN",
            "append_to_response": "videos",
        },
    )

    videos = data.get("videos", {}).get("results", [])

    trailers = [
        {
            "name": video.get("name"),
            "site": video.get("site"),
            "key": video.get("key"),
            "type": video.get("type"),
            "official": video.get("official", False),
            "url": (
                f"https://www.youtube.com/watch?v={video['key']}"
                if video.get("site") == "YouTube"
                and video.get("key")
                else None
            ),
        }
        for video in videos
        if video.get("site") == "YouTube"
        and video.get("key")
        and video.get("type") in ("Trailer", "Teaser")
    ]

    result = {
        **_format_movie(data),
        "runtime": data.get("runtime"),
        "genres": [
            genre["name"]
            for genre in data.get("genres", [])
        ],
        "status": data.get("status"),
        "budget": data.get("budget"),
        "revenue": data.get("revenue"),
        "trailers": trailers,
        "source": "TMDB",
        "region": "IN",
    }

    cache.set(
        cache_key,
        result,
        TMDB_CACHE_TIMEOUT,
    )

    return result
