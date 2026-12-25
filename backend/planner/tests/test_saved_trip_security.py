
from django.contrib.auth.models import User

from rest_framework import status
from rest_framework.test import APITestCase

from planner.models import SavedTrip


class SavedTripSecurityTests(APITestCase):

    def setUp(self):
        self.user1 = User.objects.create_user(
            username="saved_trip_user_one",
            password="StrongPassword123!",
        )

        self.user2 = User.objects.create_user(
            username="saved_trip_user_two",
            password="StrongPassword123!",
        )

        self.trip1 = SavedTrip.objects.create(
            user=self.user1,
            title="User One Trip",
            destination="Hyderabad",
            budget=2000,
            activities=[],
        )

        self.trip2 = SavedTrip.objects.create(
            user=self.user2,
            title="User Two Trip",
            destination="Vijayawada",
            budget=3000,
            activities=[],
        )

        self.list_url = "/api/auth/saved-trips/"

    def valid_payload(self):
        return {
            "title": "New Hyderabad Trip",
            "destination": "Hyderabad",
            "user_request": "Explore Hyderabad",
            "budget": 2500,
            "estimated_total": 500,
            "activities": [],
        }

    # AUTHENTICATION

    def test_unauthenticated_user_cannot_list_saved_trips(self):
        response = self.client.get(self.list_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_unauthenticated_user_cannot_create_saved_trip(self):
        response = self.client.post(
            self.list_url,
            self.valid_payload(),
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    # LIST OWNERSHIP

    def test_user_can_only_see_own_saved_trips(self):
        self.client.force_authenticate(user=self.user1)

        response = self.client.get(self.list_url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]["id"], self.trip1.id)

    # DETAIL OWNERSHIP

    def test_user_cannot_retrieve_another_users_trip(self):
        self.client.force_authenticate(user=self.user1)

        response = self.client.get(
            f"{self.list_url}{self.trip2.id}/"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND,
        )

    def test_user_cannot_update_another_users_trip(self):
        self.client.force_authenticate(user=self.user1)

        response = self.client.patch(
            f"{self.list_url}{self.trip2.id}/",
            {"title": "Unauthorized Update"},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND,
        )

        self.trip2.refresh_from_db()
        self.assertEqual(self.trip2.title, "User Two Trip")

    def test_user_cannot_delete_another_users_trip(self):
        self.client.force_authenticate(user=self.user1)

        response = self.client.delete(
            f"{self.list_url}{self.trip2.id}/"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND,
        )

        self.assertTrue(
            SavedTrip.objects.filter(id=self.trip2.id).exists()
        )

    # CREATE OWNERSHIP

    def test_user_can_create_own_saved_trip(self):
        self.client.force_authenticate(user=self.user1)

        response = self.client.post(
            self.list_url,
            self.valid_payload(),
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
        )

        created_trip = SavedTrip.objects.get(
            id=response.data["id"]
        )

        self.assertEqual(created_trip.user, self.user1)

    def test_user_cannot_assign_another_user_as_owner(self):
        self.client.force_authenticate(user=self.user1)

        payload = self.valid_payload()
        payload["user"] = self.user2.id

        response = self.client.post(
            self.list_url,
            payload,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
        )

        created_trip = SavedTrip.objects.get(
            id=response.data["id"]
        )

        self.assertEqual(created_trip.user, self.user1)

    def test_user_cannot_change_owner_during_update(self):
        self.client.force_authenticate(user=self.user1)

        response = self.client.patch(
            f"{self.list_url}{self.trip1.id}/",
            {
                "title": "Updated My Trip",
                "user": self.user2.id,
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.trip1.refresh_from_db()

        self.assertEqual(self.trip1.user, self.user1)
        self.assertEqual(self.trip1.title, "Updated My Trip")
