
from django.contrib import admin
from .models import (
    SavedTrip,
    Place,
    Event,
    DataSource,
    VerificationRecord,
    PriceRecord,
    ItineraryItem,
)


@admin.register(SavedTrip)
class SavedTripAdmin(admin.ModelAdmin):
    list_display = ("title", "destination", "user", "budget", "created_at")
    search_fields = ("title", "destination", "user__username")


@admin.register(Place)
class PlaceAdmin(admin.ModelAdmin):
    list_display = ("name", "category", "city", "country")
    list_filter = ("category", "city", "country")
    search_fields = ("name", "city", "address")


@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    list_display = ("name", "category", "city", "start_datetime", "status")
    list_filter = ("category", "status", "city")
    search_fields = ("name", "venue", "city")


@admin.register(DataSource)
class DataSourceAdmin(admin.ModelAdmin):
    list_display = ("name", "source_type", "is_active")
    list_filter = ("source_type", "is_active")
    search_fields = ("name",)


@admin.register(VerificationRecord)
class VerificationRecordAdmin(admin.ModelAdmin):
    list_display = ("field_name", "status", "source", "checked_at")
    list_filter = ("status", "checked_at")
    search_fields = ("field_name", "source_url")


@admin.register(PriceRecord)
class PriceRecordAdmin(admin.ModelAdmin):
    list_display = ("price_type", "amount", "currency", "status", "source")
    list_filter = ("price_type", "status", "currency")
    search_fields = ("source_url",)


@admin.register(ItineraryItem)
class ItineraryItemAdmin(admin.ModelAdmin):
    list_display = ("title", "trip", "priority", "estimated_cost", "cost_status")
    list_filter = ("priority", "cost_status", "planned_date")
    search_fields = ("title", "trip__title")
