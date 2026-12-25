
from datetime import date
from decimal import Decimal

from django.contrib.auth.models import User

from rest_framework import status
from rest_framework.test import APITestCase

from planner.models import SavedTrip, Place, ItineraryItem


class ItineraryItemSecurityTests(APITestCase):

    def setUp(self):
        self.user1 = User.objects.create_user(
            username="user_one",
            password="StrongPassword123!",
        )

        self.user2 = User.objects.create_user(
            username="user_two",
            password="StrongPassword123!",
        )

        self.trip1 = SavedTrip.objects.create(
            user=self.user1,
            title="User One Trip",
            destination="Hyderabad",
            budget=2000,
        )

        self.trip2 = SavedTrip.objects.create(
            user=self.user2,
            title="User Two Trip",
            destination="Vijayawada",
            budget=3000,
        )

        self.place = Place.objects.create(
            name="Charminar",
            category="attraction",
            city="Hyderabad",
            country="India",
        )

        self.item1 = ItineraryItem.objects.create(
            trip=self.trip1,
            place=self.place,
            title="Visit Charminar",
            activity_type="sightseeing",
            planned_date=date(2026, 12, 10),
            sequence=1,
            priority="essential",
            estimated_cost=Decimal("50.00"),
            cost_status="estimated",
        )

        self.item2 = ItineraryItem.objects.create(
            trip=self.trip2,
            title="Explore Vijayawada",
            activity_type="sightseeing",
            planned_date=date(2026, 12, 11),
            sequence=1,
            priority="preferred",
            estimated_cost=Decimal("100.00"),
            cost_status="estimated",
        )

        self.url = "/api/itinerary-items/"

    def valid_payload(self):
        return {
            "trip": self.trip1.id,
            "title": "Visit Hussain Sagar",
            "description": "Enjoy the lake view.",
            "activity_type": "sightseeing",
            "planned_date": "2026-12-12",
            "sequence": 2,
            "priority": "preferred",
            "estimated_cost": "100.00",
            "cost_status": "estimated",
        }

    # --------------------------------------------------
    # AUTHENTICATION TESTS
    # --------------------------------------------------

    def test_unauthenticated_user_cannot_list_itinerary_items(self):
        response = self.client.get(self.url)

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_unauthenticated_user_cannot_create_itinerary_item(self):
        response = self.client.post(
            self.url,
            data=self.valid_payload(),
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    # --------------------------------------------------
    # QUERYSET OWNERSHIP TESTS
    # --------------------------------------------------

    def test_user_can_only_see_own_itinerary_items(self):
        self.client.force_authenticate(user=self.user1)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)

        self.assertEqual(
            response.data[0]["id"],
            self.item1.id,
        )

    def test_user_cannot_retrieve_another_users_item(self):
        self.client.force_authenticate(user=self.user1)

        response = self.client.get(
            f"{self.url}{self.item2.id}/"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND,
        )

    def test_user_cannot_update_another_users_item(self):
        self.client.force_authenticate(user=self.user1)

        response = self.client.patch(
            f"{self.url}{self.item2.id}/",
            data={"title": "Unauthorized update"},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND,
        )

    def test_user_cannot_delete_another_users_item(self):
        self.client.force_authenticate(user=self.user1)

        response = self.client.delete(
            f"{self.url}{self.item2.id}/"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND,
        )

        self.assertTrue(
            ItineraryItem.objects.filter(id=self.item2.id).exists()
        )

    # --------------------------------------------------
    # CREATE OWNERSHIP TESTS
    # --------------------------------------------------

    def test_user_can_create_item_in_own_trip(self):
        self.client.force_authenticate(user=self.user1)

        response = self.client.post(
            self.url,
            data=self.valid_payload(),
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
        )

        self.assertTrue(
            ItineraryItem.objects.filter(
                trip=self.trip1,
                title="Visit Hussain Sagar",
            ).exists()
        )

    def test_user_cannot_create_item_in_another_users_trip(self):
        self.client.force_authenticate(user=self.user1)

        payload = self.valid_payload()
        payload["trip"] = self.trip2.id

        response = self.client.post(
            self.url,
            data=payload,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

        self.assertFalse(
            ItineraryItem.objects.filter(
                trip=self.trip2,
                title="Visit Hussain Sagar",
            ).exists()
        )

    # --------------------------------------------------
    # UPDATE OWNERSHIP TESTS
    # --------------------------------------------------

    def test_user_cannot_move_item_to_another_users_trip(self):
        self.client.force_authenticate(user=self.user1)

        response = self.client.patch(
            f"{self.url}{self.item1.id}/",
            data={"trip": self.trip2.id},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

        self.item1.refresh_from_db()

        self.assertEqual(
            self.item1.trip_id,
            self.trip1.id,
        )

    def test_user_can_update_item_in_own_trip(self):
        self.client.force_authenticate(user=self.user1)

        response = self.client.patch(
            f"{self.url}{self.item1.id}/",
            data={"title": "Updated Charminar Visit"},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.item1.refresh_from_db()

        self.assertEqual(
            self.item1.title,
            "Updated Charminar Visit",
        )
