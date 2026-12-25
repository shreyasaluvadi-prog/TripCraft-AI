
import math
import re
from datetime import datetime, timedelta, timezone as datetime_timezone
from zoneinfo import ZoneInfo

import requests

from django.conf import settings
from django.utils import timezone


# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

PREDICTHQ_API_URL = "https://api.predicthq.com/v1/events/"
PREDICTHQ_TIMEOUT = 20

INDIAN_TIMEZONE = ZoneInfo("Asia/Kolkata")

EVENT_CATEGORIES = (
    "concerts",
    "festivals",
    "performing-arts",
    "community",
    "sports",
    "expos",
    "conferences",
)


# --------------------------------------------------
# DISTANCE CALCULATION
# --------------------------------------------------

def calculate_distance_km(lat1, lon1, lat2, lon2):
    """Calculate the distance between two geographic coordinates."""

    earth_radius_km = 6371.0

    lat1 = math.radians(lat1)
    lon1 = math.radians(lon1)
    lat2 = math.radians(lat2)
    lon2 = math.radians(lon2)

    delta_lat = lat2 - lat1
    delta_lon = lon2 - lon1

    a = (
        math.sin(delta_lat / 2) ** 2
        + math.cos(lat1)
        * math.cos(lat2)
        * math.sin(delta_lon / 2) ** 2
    )

    a = min(1.0, max(0.0, a))

    return earth_radius_km * 2 * math.atan2(
        math.sqrt(a),
        math.sqrt(1 - a),
    )


# --------------------------------------------------
# DESCRIPTION CLEANING
# --------------------------------------------------

def clean_event_description(description):
    """Remove unnecessary PredictHQ attribution from descriptions."""

    if not isinstance(description, str):
        return None

    description = description.strip()

    if not description:
        return None

    description = re.sub(
        r"^\s*Sourced from predicthq\.com\s*[-:]\s*",
        "",
        description,
        flags=re.IGNORECASE,
    )

    return description.strip() or None


# --------------------------------------------------
# EVENT DATE AND TIME FORMATTING
# --------------------------------------------------

def format_event_datetime(value):
    """
    Convert an ISO datetime into Indian Standard Time.

    Returns the original timestamp, IST timestamp,
    readable date and readable time.
    """

    if not isinstance(value, str) or not value.strip():
        return {
            "ist": None,
            "date": None,
            "time": None,
        }

    try:
        parsed_datetime = datetime.fromisoformat(
            value.strip().replace("Z", "+00:00")
        )

        # PredictHQ event timestamps are expected to be
        # timezone-aware. Treat a naive timestamp as UTC
        # rather than interpreting it as local computer time.
        if parsed_datetime.tzinfo is None:
            parsed_datetime = parsed_datetime.replace(
                tzinfo=datetime_timezone.utc
            )

        ist_datetime = parsed_datetime.astimezone(
            INDIAN_TIMEZONE
        )

        return {
            "ist": ist_datetime.isoformat(),
            "date": ist_datetime.strftime("%d %b %Y"),
            "time": ist_datetime.strftime("%I:%M %p IST"),
        }

    except (ValueError, OverflowError):
        return {
            "ist": None,
            "date": None,
            "time": None,
        }


# --------------------------------------------------
# EVENT SEARCH
# --------------------------------------------------

def search_events(
    latitude,
    longitude,
    radius_km=25,
    category=None,
    days=30,
):
    """
    Search for events near the supplied coordinates
    using the PredictHQ Events API.
    """

    token = settings.PREDICTHQ_API_TOKEN

    if not token:
        raise RuntimeError(
            "PredictHQ API token is not configured."
        )

    if isinstance(latitude, bool) or isinstance(longitude, bool):
        raise ValueError("Coordinates must be valid numbers.")

    try:
        latitude = float(latitude)
        longitude = float(longitude)
        radius_km = float(radius_km)

    except (TypeError, ValueError, OverflowError):
        raise ValueError("Invalid coordinates or radius.")

    if not math.isfinite(latitude) or not math.isfinite(longitude):
        raise ValueError("Coordinates must be finite.")

    if not -90 <= latitude <= 90:
        raise ValueError("Invalid latitude.")

    if not -180 <= longitude <= 180:
        raise ValueError("Invalid longitude.")

    if not math.isfinite(radius_km) or not 1 <= radius_km <= 100:
        raise ValueError("Radius must be between 1 and 100 km.")

    if isinstance(days, bool) or not isinstance(days, int):
        raise ValueError("Days must be an integer.")

    if not 1 <= days <= 90:
        raise ValueError("Days must be between 1 and 90.")

    if category is not None and category not in EVENT_CATEGORIES:
        raise ValueError("Invalid event category.")

    today = timezone.localdate()
    end_date = today + timedelta(days=days)

    params = {
        "within": f"{radius_km:g}km@{latitude},{longitude}",
        "active.gte": today.isoformat(),
        "active.lte": end_date.isoformat(),
        "active.tz": "Asia/Kolkata",
        "sort": "start",
        "limit": 20,
    }

    if category:
        params["category"] = category

    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/json",
    }

    try:
        response = requests.get(
            PREDICTHQ_API_URL,
            headers=headers,
            params=params,
            timeout=PREDICTHQ_TIMEOUT,
        )

        response.raise_for_status()
        data = response.json()

    except requests.RequestException as exc:
        raise RuntimeError(
            "Unable to retrieve events from PredictHQ."
        ) from exc

    except ValueError as exc:
        raise RuntimeError(
            "PredictHQ returned an invalid JSON response."
        ) from exc

    if not isinstance(data, dict):
        raise RuntimeError(
            "Unexpected response from PredictHQ."
        )

    raw_events = data.get("results", [])

    if not isinstance(raw_events, list):
        raise RuntimeError(
            "Invalid event results received from PredictHQ."
        )

    # --------------------------------------------------
    # PROCESS EVENTS
    # --------------------------------------------------

    events = []

    for item in raw_events:

        if not isinstance(item, dict):
            continue

        title = item.get("title")

        if not isinstance(title, str) or not title.strip():
            continue

        # PredictHQ location format: [longitude, latitude].
        coordinates = item.get("location")

        if (
            not isinstance(coordinates, list)
            or len(coordinates) != 2
        ):
            continue

        try:
            event_lon = float(coordinates[0])
            event_lat = float(coordinates[1])

        except (TypeError, ValueError, OverflowError):
            continue

        if (
            not math.isfinite(event_lat)
            or not math.isfinite(event_lon)
            or not -90 <= event_lat <= 90
            or not -180 <= event_lon <= 180
        ):
            continue

        distance_km = calculate_distance_km(
            latitude,
            longitude,
            event_lat,
            event_lon,
        )

        if distance_km > radius_km:
            continue

        geo = item.get("geo")
        geo = geo if isinstance(geo, dict) else {}

        address = geo.get("address")
        address = address if isinstance(address, dict) else {}

        venue = address.get("name")
        formatted_address = address.get("formatted_address")

        # Clean description.
        description = clean_event_description(
            item.get("description")
        )

        # Format start and end timestamps.
        start_info = format_event_datetime(
            item.get("start")
        )

        end_info = format_event_datetime(
            item.get("end")
        )

        events.append({
            "id": item.get("id"),
            "title": title.strip(),
            "description": description,
            "category": item.get("category"),

            # Original timestamps are preserved.
            "start": item.get("start"),
            "end": item.get("end"),

            # Additional IST fields for the frontend.
            "start_ist": start_info["ist"],
            "start_date": start_info["date"],
            "start_time": start_info["time"],

            "end_ist": end_info["ist"],
            "end_date": end_info["date"],
            "end_time": end_info["time"],

            "venue": venue or formatted_address,
            "address": formatted_address,
            "city": address.get("locality"),
            "location": coordinates,
            "distance_km": round(distance_km, 2),
            "source": "PredictHQ",
        })

    # --------------------------------------------------
    # RETURN RESULTS
    # --------------------------------------------------

    return {
        "count": len(events),
        "events": events,
        "source": "PredictHQ",
    }
