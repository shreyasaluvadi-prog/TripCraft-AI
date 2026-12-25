
from django.urls import path
from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
)

from .views import (
    RegisterView,
    ProfileView,
    LogoutView,
    SavedTripListCreateView,
    SavedTripDetailView,
)

urlpatterns = [
    # Authentication
    path("register/", RegisterView.as_view(), name="register"),
    path("login/", TokenObtainPairView.as_view(), name="login"),
    path("refresh/", TokenRefreshView.as_view(), name="token-refresh"),
    path("profile/", ProfileView.as_view(), name="profile"),
    path("logout/", LogoutView.as_view(), name="logout"),

    # Saved trips
    path(
        "saved-trips/",
        SavedTripListCreateView.as_view(),
        name="saved-trip-list-create",
    ),
    path(
        "saved-trips/<int:pk>/",
        SavedTripDetailView.as_view(),
        name="saved-trip-detail",
    ),
]
