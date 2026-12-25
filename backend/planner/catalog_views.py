
from rest_framework import viewsets
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.exceptions import PermissionDenied, ValidationError

from planner.models import (
    Place,
    Event,
    DataSource,
    VerificationRecord,
    PriceRecord,
    ItineraryItem,
)

from planner.authentication.serializers import (
    PlaceSerializer,
    EventSerializer,
    DataSourceSerializer,
    VerificationRecordSerializer,
    PriceRecordSerializer,
    ItineraryItemSerializer,
)
from django.contrib.contenttypes.models import ContentType

class PublicReadOnlyViewSet(viewsets.ReadOnlyModelViewSet):
    permission_classes = [AllowAny]


class PlaceViewSet(PublicReadOnlyViewSet):
    queryset = Place.objects.all().order_by("name")
    serializer_class = PlaceSerializer


class EventViewSet(PublicReadOnlyViewSet):
    queryset = Event.objects.all().order_by("start_datetime")
    serializer_class = EventSerializer


class DataSourceViewSet(PublicReadOnlyViewSet):
    queryset = DataSource.objects.filter(
        is_active=True
    ).order_by("name")
    serializer_class = DataSourceSerializer


class VerificationRecordViewSet(PublicReadOnlyViewSet):
    serializer_class = VerificationRecordSerializer

    def get_queryset(self):
        allowed_types = ContentType.objects.get_for_models(
            Place,
            Event,
        ).values()

        return (
            VerificationRecord.objects
            .filter(content_type__in=allowed_types)
            .select_related("content_type", "source")
            .order_by("-checked_at")
        )


class PriceRecordViewSet(PublicReadOnlyViewSet):
    serializer_class = PriceRecordSerializer

    def get_queryset(self):
        allowed_types = ContentType.objects.get_for_models(
            Place,
            Event,
        ).values()

        return (
            PriceRecord.objects
            .filter(content_type__in=allowed_types)
            .select_related("content_type", "source")
            .order_by("-checked_at")
        )


class ItineraryItemViewSet(viewsets.ModelViewSet):
    serializer_class = ItineraryItemSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return (
            ItineraryItem.objects
            .filter(trip__user=self.request.user)
            .select_related("trip", "place", "event")
            .order_by("planned_date", "sequence")
        )

    def perform_create(self, serializer):
        trip = serializer.validated_data.get("trip")

        if trip is None:
            raise ValidationError({
                "trip": "A trip is required."
            })

        if trip.user_id != self.request.user.id:
            raise PermissionDenied(
                "You can only add items to your own trips."
            )

        serializer.save()

    def perform_update(self, serializer):
        trip = serializer.validated_data.get(
            "trip",
            serializer.instance.trip,
        )

        if trip.user_id != self.request.user.id:
            raise PermissionDenied(
                "You can only update items in your own trips."
            )

        serializer.save()
