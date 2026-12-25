
from django.db import models
from django.db.models import Q, F
from django.contrib.auth.models import User
from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType


# ==========================================================
# SAVED TRIP
# ==========================================================

class SavedTrip(models.Model):

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="saved_trips",
    )

    title = models.CharField(max_length=200)
    destination = models.CharField(max_length=150)
    user_request = models.TextField(blank=True)

    budget = models.PositiveIntegerField(default=0)

    estimated_total = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
    )

    activities = models.JSONField(default=list, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=(
                    Q(estimated_total__isnull=True)
                    | Q(estimated_total__gte=0)
                ),
                name="saved_trip_total_non_negative",
            ),
        ]

    def __str__(self):
        return f"{self.title} - {self.user.username}"


# ==========================================================
# PLACE
# ==========================================================

class Place(models.Model):

    CATEGORY_CHOICES = [
        ("attraction", "Attraction"),
        ("restaurant", "Restaurant"),
        ("cafe", "Cafe"),
        ("museum", "Museum"),
        ("shopping", "Shopping"),
        ("entertainment", "Entertainment"),
        ("other", "Other"),
    ]

    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)

    category = models.CharField(
        max_length=30,
        choices=CATEGORY_CHOICES,
        default="other",
    )

    address = models.TextField(blank=True)
    city = models.CharField(max_length=100)

    country = models.CharField(
        max_length=100,
        default="India",
    )

    latitude = models.DecimalField(
        max_digits=9,
        decimal_places=6,
        null=True,
        blank=True,
    )

    longitude = models.DecimalField(
        max_digits=9,
        decimal_places=6,
        null=True,
        blank=True,
    )

    website_url = models.URLField(blank=True)
    phone = models.CharField(max_length=30, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=(
                    Q(latitude__isnull=True)
                    | Q(latitude__gte=-90, latitude__lte=90)
                ),
                name="place_valid_latitude",
            ),
            models.CheckConstraint(
                condition=(
                    Q(longitude__isnull=True)
                    | Q(longitude__gte=-180, longitude__lte=180)
                ),
                name="place_valid_longitude",
            ),
            models.CheckConstraint(
                condition=(
                    Q(latitude__isnull=True, longitude__isnull=True)
                    | Q(latitude__isnull=False, longitude__isnull=False)
                ),
                name="place_coordinates_together",
            ),
        ]

    def __str__(self):
        return self.name


# ==========================================================
# EVENT
# ==========================================================

class Event(models.Model):

    CATEGORY_CHOICES = [
        ("concert", "Concert"),
        ("festival", "Festival"),
        ("workshop", "Workshop"),
        ("exhibition", "Exhibition"),
        ("food_event", "Food Event"),
        ("performance", "Live Performance"),
        ("other", "Other"),
    ]

    STATUS_CHOICES = [
        ("scheduled", "Scheduled"),
        ("postponed", "Postponed"),
        ("cancelled", "Cancelled"),
        ("completed", "Completed"),
        ("unknown", "Unknown"),
    ]

    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)

    category = models.CharField(
        max_length=30,
        choices=CATEGORY_CHOICES,
        default="other",
    )

    venue = models.CharField(max_length=200, blank=True)

    place = models.ForeignKey(
        Place,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="events",
    )

    city = models.CharField(max_length=100)
    start_datetime = models.DateTimeField()

    end_datetime = models.DateTimeField(
        null=True,
        blank=True,
    )

    organiser_name = models.CharField(max_length=200, blank=True)
    booking_url = models.URLField(blank=True)

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="unknown",
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=(
                    Q(end_datetime__isnull=True)
                    | Q(end_datetime__gte=F("start_datetime"))
                ),
                name="event_end_after_start",
            ),
        ]

    def __str__(self):
        return self.name


# ==========================================================
# DATA SOURCE
# ==========================================================

class DataSource(models.Model):

    SOURCE_TYPE_CHOICES = [
        ("official_website", "Official Website"),
        ("ticketing_platform", "Ticketing Platform"),
        ("maps_provider", "Maps Provider"),
        ("tourism_authority", "Tourism Authority"),
        ("cinema_provider", "Cinema Provider"),
        ("transport_provider", "Transport Provider"),
        ("restaurant_website", "Restaurant Website"),
        ("other", "Other"),
    ]

    name = models.CharField(max_length=200)

    source_type = models.CharField(
        max_length=30,
        choices=SOURCE_TYPE_CHOICES,
        default="other",
    )

    base_url = models.URLField(blank=True)
    description = models.TextField(blank=True)

    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name


# ==========================================================
# VERIFICATION RECORD
# ==========================================================

class VerificationRecord(models.Model):

    STATUS_CHOICES = [
        ("verified", "Verified"),
        ("estimated", "Estimated"),
        ("unverified", "Unverified"),
        ("unavailable", "Unavailable"),
        ("demo", "Demo"),
    ]

    content_type = models.ForeignKey(
        ContentType,
        on_delete=models.CASCADE,
    )

    object_id = models.PositiveBigIntegerField()

    content_object = GenericForeignKey(
        "content_type",
        "object_id",
    )

    field_name = models.CharField(max_length=100)

    source = models.ForeignKey(
        DataSource,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="verification_records",
    )

    source_url = models.URLField(blank=True)

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="unverified",
    )

    checked_at = models.DateTimeField(auto_now_add=True)

    provider_updated_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    notes = models.TextField(blank=True)

    class Meta:
        indexes = [
            models.Index(
                fields=["content_type", "object_id"],
            ),
        ]

    def __str__(self):
        return f"{self.field_name} - {self.status}"


# ==========================================================
# PRICE RECORD
# ==========================================================

class PriceRecord(models.Model):

    PRICE_TYPE_CHOICES = [
        ("ticket", "Ticket"),
        ("entry_fee", "Entry Fee"),
        ("meal", "Meal"),
        ("transport", "Transport"),
        ("activity", "Activity"),
        ("other", "Other"),
    ]

    STATUS_CHOICES = [
        ("verified", "Verified"),
        ("estimated", "Estimated"),
        ("unverified", "Unverified"),
        ("unavailable", "Unavailable"),
    ]

    PRICE_UNIT_CHOICES = [
        ("per_person", "Per Person"),
        ("per_ticket", "Per Ticket"),
        ("per_vehicle", "Per Vehicle"),
        ("per_meal", "Per Meal"),
        ("per_group", "Per Group"),
        ("fixed", "Fixed Price"),
        ("other", "Other"),
    ]

    content_type = models.ForeignKey(
        ContentType,
        on_delete=models.CASCADE,
    )

    object_id = models.PositiveBigIntegerField()

    content_object = GenericForeignKey(
        "content_type",
        "object_id",
    )

    price_type = models.CharField(
        max_length=30,
        choices=PRICE_TYPE_CHOICES,
        default="other",
    )

    amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
    )

    currency = models.CharField(
        max_length=3,
        default="INR",
    )

    price_unit = models.CharField(
        max_length=20,
        choices=PRICE_UNIT_CHOICES,
        default="other",
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="unverified",
    )

    source = models.ForeignKey(
        DataSource,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="price_records",
    )

    source_url = models.URLField(blank=True)

    checked_at = models.DateTimeField(auto_now_add=True)

    valid_until = models.DateTimeField(
        null=True,
        blank=True,
    )

    notes = models.TextField(blank=True)

    class Meta:
        indexes = [
            models.Index(
                fields=["content_type", "object_id"],
            ),
        ]

        constraints = [
            models.CheckConstraint(
                condition=(
                    Q(amount__isnull=True)
                    | Q(amount__gte=0)
                ),
                name="price_record_amount_non_negative",
            ),
        ]

    def __str__(self):
        return f"{self.price_type} - {self.amount} {self.currency}"


# ==========================================================
# ITINERARY ITEM
# ==========================================================

class ItineraryItem(models.Model):

    PRIORITY_CHOICES = [
        ("essential", "Essential"),
        ("preferred", "Preferred"),
        ("optional", "Optional"),
    ]

    COST_STATUS_CHOICES = [
        ("verified", "Verified"),
        ("estimated", "Estimated"),
        ("unknown", "Unknown"),
        ("user_provided", "User Provided"),
    ]

    trip = models.ForeignKey(
        SavedTrip,
        on_delete=models.CASCADE,
        related_name="itinerary_items",
    )

    place = models.ForeignKey(
        Place,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="itinerary_items",
    )

    event = models.ForeignKey(
        Event,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="itinerary_items",
    )

    title = models.CharField(max_length=200)

    description = models.TextField(blank=True)

    activity_type = models.CharField(
        max_length=50,
        default="other",
    )

    planned_date = models.DateField(
        null=True,
        blank=True,
    )

    start_time = models.TimeField(
        null=True,
        blank=True,
    )

    end_time = models.TimeField(
        null=True,
        blank=True,
    )

    sequence = models.PositiveIntegerField(default=0)

    priority = models.CharField(
        max_length=20,
        choices=PRIORITY_CHOICES,
        default="preferred",
    )

    estimated_cost = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
    )

    cost_status = models.CharField(
        max_length=20,
        choices=COST_STATUS_CHOICES,
        default="unknown",
    )

    notes = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["planned_date", "sequence"]

        constraints = [
            models.CheckConstraint(
                condition=(
                    Q(place__isnull=True)
                    | Q(event__isnull=True)
                ),
                name="itinerary_item_one_source_only",
            ),
            models.CheckConstraint(
                condition=(
                    Q(estimated_cost__isnull=True)
                    | Q(estimated_cost__gte=0)
                ),
                name="itinerary_cost_non_negative",
            ),
            models.CheckConstraint(
                condition=(
                    Q(start_time__isnull=True)
                    | Q(end_time__isnull=True)
                    | Q(end_time__gte=F("start_time"))
                ),
                name="itinerary_end_after_start",
            ),
        ]

    def __str__(self):
        return f"{self.title} - {self.trip.title}"
