
from rest_framework import generics, permissions
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken

from planner.models import SavedTrip
from .serializers import (
    RegisterSerializer,
    UserSerializer,
    SavedTripSerializer,
)


class RegisterView(generics.CreateAPIView):
    serializer_class = RegisterSerializer
    permission_classes = [permissions.AllowAny]


class ProfileView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        serializer = UserSerializer(request.user)
        return Response(serializer.data)


class LogoutView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        refresh_token = request.data.get("refresh")

        if not refresh_token:
            return Response(
                {"error": "Refresh token is required."},
                status=400
            )

        try:
            token = RefreshToken(refresh_token)
            token.blacklist()
            return Response({"message": "Logged out successfully."})
        except Exception:
            return Response(
                {"error": "Invalid refresh token."},
                status=400
            )


class SavedTripListCreateView(generics.ListCreateAPIView):
    serializer_class = SavedTripSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return SavedTrip.objects.filter(
            user=self.request.user
        ).order_by("-updated_at")

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class SavedTripDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = SavedTripSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return SavedTrip.objects.filter(
            user=self.request.user
        )
