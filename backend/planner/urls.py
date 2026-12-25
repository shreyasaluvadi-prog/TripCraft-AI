
from django.urls import include, path

from rest_framework.routers import DefaultRouter

from .views import health_check, plan_trip
from .api_views import (
    create_budget_plan,
    trip_companion_api,
    search_events_api,
    search_movies_api,
    discover_tmdb_movies_api,
    search_tmdb_movies_api,
    get_tmdb_movie_details_api,
)

from .catalog_views import (
    PlaceViewSet,
    EventViewSet,
    DataSourceViewSet,
    VerificationRecordViewSet,
    PriceRecordViewSet,
    ItineraryItemViewSet,
)

from .place_search_views import search_places_api

from .nearby_places_views import (
    nearby_places_api,
    enrich_place_api,
)
from .food_places_views import food_places_api

# --------------------------------------------------
# API ROUTER
# --------------------------------------------------

router = DefaultRouter()

router.register(
    "places",
    PlaceViewSet,
    basename="place",
)

router.register(
    "events",
    EventViewSet,
    basename="event",
)

router.register(
    "data-sources",
    DataSourceViewSet,
    basename="data-source",
)

router.register(
    "verification-records",
    VerificationRecordViewSet,
    basename="verification-record",
)

router.register(
    "price-records",
    PriceRecordViewSet,
    basename="price-record",
)

router.register(
    "itinerary-items",
    ItineraryItemViewSet,
    basename="itinerary-item",
)


# --------------------------------------------------
# URL PATTERNS
# --------------------------------------------------

urlpatterns = [

    # Health check
    path(
        "health/",
        health_check,
        name="health-check",
    ),

    # AI trip planning
    path(
        "plan/",
        plan_trip,
        name="plan-trip",
    ),

    # Budget planning
    path(
        "plan/budget/",
        create_budget_plan,
        name="create-budget-plan",
    ),

    # AI trip companion
    path(
        "companion/chat/",
        trip_companion_api,
        name="trip-companion-chat",
    ),

    # Place search
    path(
        "places/search/",
        search_places_api,
        name="place-search",
    ),

    # Nearby places
    path(
        "places/nearby/",
        nearby_places_api,
        name="nearby-places",
    ),

    # On-demand place enrichment
    path(
        "places/enrich/",
        enrich_place_api,
        name="enrich-place",
    ),

    # Authentication
    path(
        "auth/",
        include("planner.authentication.urls"),
    ),
    
        # Food places discovery
    path(
        "places/food/",
        food_places_api,
        name="food-places",
    ),

    # PredictHQ event discovery
    path(
        "events/search/",
        search_events_api,
        name="event-search",
    ),

    path("movies/search/", search_movies_api, name="search-movies"),
    # TMDB movie discovery
path(
    "movies/discover/",
    discover_tmdb_movies_api,
    name="discover-tmdb-movies",
),

# TMDB movie title search
path(
    "movies/tmdb/search/",
    search_tmdb_movies_api,
    name="search-tmdb-movies",
),

path(
    "movies/<int:movie_id>/",
    get_tmdb_movie_details_api,
    name="tmdb-movie-details",
),

    # Keep the router include LAST.
    path(
        "",
        include(router.urls),
    ),
]
    
