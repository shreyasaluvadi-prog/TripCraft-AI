
from unittest.mock import patch

from django.test import SimpleTestCase

from planner.services.tmdb_service import (
    TMDBServiceError,
    discover_movies,
)
from planner.services.tmdb_service import search_tmdb_movies

class DiscoverMoviesTests(SimpleTestCase):

    def setUp(self):
        self.movie_response = {
            "page": 1,
            "total_pages": 1,
            "total_results": 1,
            "results": [
                {
                    "id": 123,
                    "title": "Test Movie",
                    "overview": "A test movie.",
                    "poster_path": None,
                    "backdrop_path": None,
                    "release_date": "2026-12-23",
                    "vote_average": 8.0,
                    "vote_count": 100,
                    "original_language": "en",
                    "genre_ids": [28],
                    "popularity": 50,
                    "adult": False,
                }
            ],
        }

    @patch("planner.services.tmdb_service.cache.set")
    @patch("planner.services.tmdb_service.cache.get", return_value=None)
    @patch(
        "planner.services.tmdb_service.get_movie_genres",
        side_effect=TMDBServiceError("Genre request timed out."),
    )
    @patch(
        "planner.services.tmdb_service._make_request",
    )
    def test_movies_are_returned_when_genre_request_fails(
        self,
        mock_request,
        mock_genres,
        mock_cache_get,
        mock_cache_set,
    ):
        mock_request.return_value = self.movie_response

        result = discover_movies("now_playing", 1)

        self.assertEqual(len(result["results"]), 1)
        self.assertEqual(
            result["results"][0]["title"],
            "Test Movie",
        )
        self.assertEqual(
            result["results"][0]["genres"],
            [],
        )

        mock_genres.assert_called_once()
        mock_cache_set.assert_called_once()

    @patch("planner.services.tmdb_service.cache.set")
    @patch("planner.services.tmdb_service.cache.get", return_value=None)
    @patch(
        "planner.services.tmdb_service.get_movie_genres",
        return_value={28: "Action"},
    )
    @patch(
        "planner.services.tmdb_service._make_request",
    )
    def test_movies_include_genres_when_genre_request_succeeds(
        self,
        mock_request,
        mock_genres,
        mock_cache_get,
        mock_cache_set,
    ):
        mock_request.return_value = self.movie_response

        result = discover_movies("now_playing", 1)

        self.assertEqual(len(result["results"]), 1)
        self.assertEqual(
            result["results"][0]["genres"],
            ["Action"],
        )

    @patch("planner.services.tmdb_service.cache.set")
    @patch("planner.services.tmdb_service.cache.get", return_value=None)
    @patch(
        "planner.services.tmdb_service.get_movie_genres",
        side_effect=TMDBServiceError("Genre request timed out."),
    )
    
    @patch("planner.services.tmdb_service._make_request")
    def test_search_returns_movies_when_genres_fail(
        self,
        mock_request,
        mock_genres,
        mock_cache_get,
        mock_cache_set,
    ):
        mock_request.return_value = self.movie_response

        result = search_tmdb_movies("Test Movie")

        self.assertEqual(len(result["results"]), 1)
        self.assertEqual(
            result["results"][0]["title"],
            "Test Movie",
        )
        self.assertEqual(
            result["results"][0]["genres"],
            [],
        )

        mock_genres.assert_called_once()
        mock_cache_set.assert_called_once()

    @patch("planner.services.tmdb_service.cache.set")
    @patch("planner.services.tmdb_service.cache.get", return_value=None)
    @patch(
        "planner.services.tmdb_service.get_movie_genres",
        return_value={28: "Action"},
    )
    @patch("planner.services.tmdb_service._make_request")
    def test_search_includes_genres_when_available(
        self,
        mock_request,
        mock_genres,
        mock_cache_get,
        mock_cache_set,
    ):
        mock_request.return_value = self.movie_response

        result = search_tmdb_movies("Test Movie")

        self.assertEqual(len(result["results"]), 1)
        self.assertEqual(
            result["results"][0]["genres"],
            ["Action"],
        )
