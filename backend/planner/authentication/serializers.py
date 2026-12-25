
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers

from planner.models import (
    SavedTrip,
    Place,
    Event,
    DataSource,
    VerificationRecord,
    PriceRecord,
    ItineraryItem,
)


# ==================================================
# AUTHENTICATION SERIALIZERS
# ==================================================

class RegisterSerializer(serializers.ModelSerializer):

    email = serializers.EmailField(
        required=False,
        allow_blank=True,
    )

    password = serializers.CharField(
        write_only=True,
        min_length=8,
        trim_whitespace=False,
    )

    class Meta:
        model = User
        fields = [
            "id",
            "username",
            "email",
            "password",
        ]

        read_only_fields = ["id"]

    def validate_password(self, value):
        validate_password(
            value,
            user=User(
                username=self.initial_data.get("username", ""),
                email=self.initial_data.get("email", ""),
            ),
        )

        return value

    def create(self, validated_data):
        return User.objects.create_user(**validated_data)


class UserSerializer(serializers.ModelSerializer):

    class Meta:
        model = User
        fields = [
            "id",
            "username",
            "email",
        ]

        read_only_fields = [
            "id",
            "username",
            "email",
        ]


# ==================================================
# SAVED TRIP SERIALIZER
# ==================================================

class SavedTripSerializer(serializers.ModelSerializer):

    class Meta:
        model = SavedTrip

        fields = [
            "id",
            "title",
            "destination",
            "user_request",
            "budget",
            "estimated_total",
            "activities",
            "created_at",
            "updated_at",
        ]

        read_only_fields = [
            "id",
            "created_at",
            "updated_at",
        ]

    def validate_budget(self, value):
        if value <= 0:
            raise serializers.ValidationError(
                "Budget must be greater than zero."
            )

        return value

    def validate_estimated_total(self, value):
        if value is not None and value < 0:
            raise serializers.ValidationError(
                "Estimated total cannot be negative."
            )

        return value

    def validate_activities(self, value):
        if not isinstance(value, list):
            raise serializers.ValidationError(
                "Activities must be provided as a list."
            )

        if not all(isinstance(item, dict) for item in value):
            raise serializers.ValidationError(
                "Every activity must be an object."
            )

        return value


# ==================================================
# PLACE SERIALIZER
# ==================================================

class PlaceSerializer(serializers.ModelSerializer):

    class Meta:
        model = Place

        fields = [
            "id",
            "name",
            "description",
            "category",
            "address",
            "city",
            "country",
            "latitude",
            "longitude",
            "website_url",
            "phone",
            "created_at",
            "updated_at",
        ]

        read_only_fields = [
            "id",
            "created_at",
            "updated_at",
        ]

    def validate(self, attrs):
        attrs = super().validate(attrs)

        latitude = attrs.get(
            "latitude",
            getattr(self.instance, "latitude", None),
        )

        longitude = attrs.get(
            "longitude",
            getattr(self.instance, "longitude", None),
        )

        if latitude is not None and not -90 <= latitude <= 90:
            raise serializers.ValidationError({
                "latitude": "Latitude must be between -90 and 90."
            })

        if longitude is not None and not -180 <= longitude <= 180:
            raise serializers.ValidationError({
                "longitude": "Longitude must be between -180 and 180."
            })

        if (latitude is None) != (longitude is None):
            raise serializers.ValidationError(
                "Latitude and longitude must both be provided or both be empty."
            )

        return attrs


# ==================================================
# EVENT SERIALIZER
# ==================================================

class EventSerializer(serializers.ModelSerializer):

    class Meta:
        model = Event

        fields = [
            "id",
            "name",
            "description",
            "category",
            "venue",
            "place",
            "city",
            "start_datetime",
            "end_datetime",
            "organiser_name",
            "booking_url",
            "status",
            "created_at",
            "updated_at",
        ]

        read_only_fields = [
            "id",
            "created_at",
            "updated_at",
        ]

    def validate(self, attrs):
        attrs = super().validate(attrs)

        start_datetime = attrs.get(
            "start_datetime",
            getattr(self.instance, "start_datetime", None),
        )

        end_datetime = attrs.get(
            "end_datetime",
            getattr(self.instance, "end_datetime", None),
        )

        if (
            start_datetime is not None
            and end_datetime is not None
            and end_datetime < start_datetime
        ):
            raise serializers.ValidationError({
                "end_datetime": (
                    "Event end date and time cannot be earlier "
                    "than its start date and time."
                )
            })

        return attrs


# ==================================================
# DATA SOURCE SERIALIZER
# ==================================================

class DataSourceSerializer(serializers.ModelSerializer):

    class Meta:
        model = DataSource

        fields = [
            "id",
            "name",
            "source_type",
            "base_url",
            "description",
            "is_active",
            "created_at",
            "updated_at",
        ]

        read_only_fields = [
            "id",
            "created_at",
            "updated_at",
        ]


# ==================================================
# VERIFICATION RECORD SERIALIZER
# ==================================================

class VerificationRecordSerializer(serializers.ModelSerializer):

    class Meta:
        model = VerificationRecord

        fields = [
            "id",
            "content_type",
            "object_id",
            "field_name",
            "source",
            "source_url",
            "status",
            "checked_at",
            "provider_updated_at",
        ]

        read_only_fields = fields



# ==================================================
# PRICE RECORD SERIALIZER
# ==================================================

class PriceRecordSerializer(serializers.ModelSerializer):

    class Meta:
        model = PriceRecord

        fields = [
            "id",
            "content_type",
            "object_id",
            "price_type",
            "amount",
            "currency",
            "price_unit",
            "status",
            "source",
            "source_url",
            "checked_at",
            "valid_until",
        ]

        read_only_fields = fields

    def validate_amount(self, value):
        if value is not None and value < 0:
            raise serializers.ValidationError(
                "Price amount cannot be negative."
            )

        return value



# ==================================================
# ITINERARY ITEM SERIALIZER
# ==================================================

class ItineraryItemSerializer(serializers.ModelSerializer):

    class Meta:
        model = ItineraryItem

        fields = [
            "id",
            "trip",
            "place",
            "event",
            "title",
            "description",
            "activity_type",
            "planned_date",
            "start_time",
            "end_time",
            "sequence",
            "priority",
            "estimated_cost",
            "cost_status",
            "notes",
            "created_at",
            "updated_at",
        ]

        read_only_fields = [
            "id",
            "created_at",
            "updated_at",
        ]

    def validate_estimated_cost(self, value):
        if value is not None and value < 0:
            raise serializers.ValidationError(
                "Estimated cost cannot be negative."
            )

        return value

    def validate(self, attrs):
        attrs = super().validate(attrs)

        place = attrs.get(
            "place",
            getattr(self.instance, "place", None),
        )

        event = attrs.get(
            "event",
            getattr(self.instance, "event", None),
        )

        start_time = attrs.get(
            "start_time",
            getattr(self.instance, "start_time", None),
        )

        end_time = attrs.get(
            "end_time",
            getattr(self.instance, "end_time", None),
        )

        if place is not None and event is not None:
            raise serializers.ValidationError(
                "An itinerary item cannot be linked to both a place and an event."
            )

        if (
            start_time is not None
            and end_time is not None
            and end_time < start_time
        ):
            raise serializers.ValidationError({
                "end_time": (
                    "End time cannot be earlier than start time."
                )
            })

        return attrs
