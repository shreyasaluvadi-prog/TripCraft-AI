
import requests

from django.conf import settings
from django.core.cache import cache


OMDB_API_URL = "https://www.omdbapi.com/"
OMDB_TIMEOUT = 10


def search_movies(search_term, page=1, year=None):
    """
    Search movies using the OMDb API.

    Returns normalized movie information.
    """

    api_key = getattr(settings, "OMDB_API_KEY", "")

    if not api_key:
        raise RuntimeError("OMDb API key is not configured.")

    search_term = str(search_term).strip()

    if len(search_term) < 2:
        raise ValueError("Please enter at least 2 characters to search.")

    try:
        page = int(page)
    except (TypeError, ValueError):
        raise ValueError("Page must be a valid number.")

    if page < 1 or page > 100:
        raise ValueError("Page must be between 1 and 100.")

    params = {
        "apikey": api_key,
        "s": search_term,
        "type": "movie",
        "page": page,
    }

    if year:
        year = str(year).strip()

        if not year.isdigit() or len(year) != 4:
            raise ValueError("Year must be a valid four-digit year.")

        params["y"] = year

    cache_key = (
        f"omdb_movie_search_{search_term.lower()}_{page}_{year or 'all'}"
    )

    cached_result = cache.get(cache_key)

    if cached_result is not None:
        return cached_result

    try:
        response = requests.get(
            OMDB_API_URL,
            params=params,
            timeout=OMDB_TIMEOUT,
        )

        response.raise_for_status()
        data = response.json()

    except requests.Timeout:
        raise RuntimeError("Movie service timed out. Please try again.")

    except requests.RequestException:
        raise RuntimeError("Unable to connect to the movie service.")

    except ValueError:
        raise RuntimeError("Invalid response received from the movie service.")

    if data.get("Response") == "False":
        error = data.get("Error", "No movies found.")

        if "Invalid API key" in error:
            raise RuntimeError("OMDb API key is invalid or not activated.")

        if "limit" in error.lower():
            raise RuntimeError("OMDb daily request limit has been reached.")

        return {
            "count": 0,
            "total_results": 0,
            "page": page,
            "movies": [],
            "message": error,
            "source": "OMDb",
        }

    movies = []

    for item in data.get("Search", []):
        movies.append({
            "title": item.get("Title"),
            "year": item.get("Year"),
            "imdb_id": item.get("imdbID"),
            "type": item.get("Type"),
            "poster": (
                item.get("Poster")
                if item.get("Poster") != "N/A"
                else None
            ),
            "source": "OMDb",
        })

    result = {
        "count": len(movies),
        "total_results": int(data.get("totalResults", 0)),
        "page": page,
        "movies": movies,
        "source": "OMDb",
    }

    cache.set(cache_key, result, timeout=60 * 30)

    return result
