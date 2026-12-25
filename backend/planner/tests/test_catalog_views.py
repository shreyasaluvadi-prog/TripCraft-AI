
from datetime import timedelta
from decimal import Decimal

from django.contrib.auth.models import User
from django.contrib.contenttypes.models import ContentType
from django.utils import timezone

from rest_framework import status
from rest_framework.test import APITestCase

from planner.models import (
    SavedTrip,
    Place,
    Event,
    DataSource,
    VerificationRecord,
    PriceRecord,
)


class PublicCatalogAPITests(APITestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username="catalog_user",
            password="StrongPassword123!",
        )

        self.place = Place.objects.create(
            name="Charminar",
            description="Historic monument in Hyderabad.",
            category="attraction",
            address="Hyderabad",
            city="Hyderabad",
            country="India",
        )

        self.event = Event.objects.create(
            name="Hyderabad Music Festival",
            description="Live music event.",
            category="concert",
            venue="Hyderabad",
            city="Hyderabad",
            start_datetime=timezone.now() + timedelta(days=2),
        )

        self.source = DataSource.objects.create(
            name="Official Travel Source",
            source_type="official_website",
            base_url="https://example.com",
            is_active=True,
        )

        self.place_content_type = ContentType.objects.get_for_model(
            Place
        )

        self.event_content_type = ContentType.objects.get_for_model(
            Event
        )

    # --------------------------------------------------
    # VERIFICATION RECORD API TESTS
    # --------------------------------------------------

    def test_verification_records_are_publicly_readable(self):
        VerificationRecord.objects.create(
            content_type=self.place_content_type,
            object_id=self.place.id,
            field_name="description",
            source=self.source,
            status="verified",
            notes="Internal verification notes.",
        )

        response = self.client.get("/api/verification-records/")

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(len(response.data), 1)

    def test_verification_records_do_not_expose_internal_notes(self):
        VerificationRecord.objects.create(
            content_type=self.place_content_type,
            object_id=self.place.id,
            field_name="description",
            source=self.source,
            status="verified",
            notes="Confidential internal notes.",
        )

        response = self.client.get("/api/verification-records/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        record = response.data[0]

        self.assertNotIn("notes", record)
        self.assertNotIn(
            "Confidential internal notes.",
            str(response.data),
        )

    def test_verification_records_exclude_unsupported_content_types(self):
        trip = SavedTrip.objects.create(
            user=self.user,
            title="Private Trip",
            destination="Hyderabad",
            budget=2000,
        )

        VerificationRecord.objects.create(
            content_type=ContentType.objects.get_for_model(SavedTrip),
            object_id=trip.id,
            field_name="destination",
            source=self.source,
            status="verified",
        )

        response = self.client.get("/api/verification-records/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 0)

    def test_verification_records_reject_write_methods(self):
        url = "/api/verification-records/"

        for method in ("post", "put", "patch", "delete"):
            with self.subTest(method=method):
                response = getattr(self.client, method)(url, data={})

                self.assertEqual(
                    response.status_code,
                    status.HTTP_405_METHOD_NOT_ALLOWED,
                )

    # --------------------------------------------------
    # PRICE RECORD API TESTS
    # --------------------------------------------------

    def test_price_records_are_publicly_readable(self):
        PriceRecord.objects.create(
            content_type=self.place_content_type,
            object_id=self.place.id,
            price_type="entry_fee",
            amount=Decimal("50.00"),
            currency="INR",
            price_unit="per_person",
            status="verified",
            source=self.source,
            notes="Internal pricing notes.",
        )

        response = self.client.get("/api/price-records/")

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(len(response.data), 1)

    def test_price_records_do_not_expose_internal_notes(self):
        PriceRecord.objects.create(
            content_type=self.place_content_type,
            object_id=self.place.id,
            price_type="entry_fee",
            amount=Decimal("50.00"),
            currency="INR",
            price_unit="per_person",
            status="verified",
            source=self.source,
            notes="Confidential pricing notes.",
        )

        response = self.client.get("/api/price-records/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        record = response.data[0]

        self.assertNotIn("notes", record)
        self.assertNotIn(
            "Confidential pricing notes.",
            str(response.data),
        )

    def test_price_records_exclude_unsupported_content_types(self):
        trip = SavedTrip.objects.create(
            user=self.user,
            title="Private Trip",
            destination="Hyderabad",
            budget=2000,
        )

        PriceRecord.objects.create(
            content_type=ContentType.objects.get_for_model(SavedTrip),
            object_id=trip.id,
            price_type="other",
            amount=Decimal("100.00"),
            currency="INR",
            price_unit="fixed",
            status="verified",
        )

        response = self.client.get("/api/price-records/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 0)

    def test_price_records_reject_write_methods(self):
        url = "/api/price-records/"

        for method in ("post", "put", "patch", "delete"):
            with self.subTest(method=method):
                response = getattr(self.client, method)(url, data={})

                self.assertEqual(
                    response.status_code,
                    status.HTTP_405_METHOD_NOT_ALLOWED,
                )

    # --------------------------------------------------
    # AUTHENTICATED USER ACCESS TESTS
    # --------------------------------------------------

    def test_authenticated_user_cannot_modify_verification_records(self):
        self.client.force_authenticate(user=self.user)

        response = self.client.post(
            "/api/verification-records/",
            data={
                "field_name": "description",
                "status": "verified",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_405_METHOD_NOT_ALLOWED,
        )

    def test_authenticated_user_cannot_modify_price_records(self):
        self.client.force_authenticate(user=self.user)

        response = self.client.post(
            "/api/price-records/",
            data={
                "price_type": "entry_fee",
                "amount": "10.00",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_405_METHOD_NOT_ALLOWED,
        )
