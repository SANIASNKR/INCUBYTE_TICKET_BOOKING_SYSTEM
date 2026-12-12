from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework.test import APITestCase

from .models import Event


class AdminAddSeatsAPITests(APITestCase):
    def setUp(self):
        self.event = Event.objects.create(
            title="Seat Expansion Conference",
            description="An event for testing admin seat additions",
            event_code="ADDSEATS2030",
            venue="Chandigarh",
            start_time=timezone.now() + timedelta(days=7),
            ticket_price=Decimal("499.00"),
            total_seats=100,
            available_seats=80,
        )
        self.admin_user = get_user_model().objects.create_user(
            username="seatadmin",
            password="StrongPass123!",
            is_staff=True,
        )
        self.regular_user = get_user_model().objects.create_user(
            username="seatuser",
            password="StrongPass123!",
        )

    def test_admin_can_add_seats(self):
        self.client.force_authenticate(user=self.admin_user)

        response = self.client.post(
            f"/api/events/{self.event.pk}/add-seats/",
            {"seats": 50},
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.event.refresh_from_db()
        self.assertEqual(self.event.total_seats, 150)
        self.assertEqual(self.event.available_seats, 130)

    def test_ordinary_user_cannot_add_seats(self):
        self.client.force_authenticate(user=self.regular_user)

        response = self.client.post(
            f"/api/events/{self.event.pk}/add-seats/",
            {"seats": 50},
            format="json",
        )

        self.assertEqual(response.status_code, 403)

    def test_unauthenticated_user_cannot_add_seats(self):
        response = self.client.post(
            f"/api/events/{self.event.pk}/add-seats/",
            {"seats": 50},
            format="json",
        )

        self.assertEqual(response.status_code, 401)

    def test_add_seats_rejects_zero_and_negative_values(self):
        self.client.force_authenticate(user=self.admin_user)

        for seats in (0, -5):
            with self.subTest(seats=seats):
                response = self.client.post(
                    f"/api/events/{self.event.pk}/add-seats/",
                    {"seats": seats},
                    format="json",
                )
                self.assertEqual(response.status_code, 400)

        self.event.refresh_from_db()
        self.assertEqual(self.event.total_seats, 100)
        self.assertEqual(self.event.available_seats, 80)

    def test_add_seats_requires_integer_seats_value(self):
        self.client.force_authenticate(user=self.admin_user)

        for payload in ({}, {"seats": "many"}):
            with self.subTest(payload=payload):
                response = self.client.post(
                    f"/api/events/{self.event.pk}/add-seats/",
                    payload,
                    format="json",
                )
                self.assertEqual(response.status_code, 400)

        self.event.refresh_from_db()
        self.assertEqual(self.event.total_seats, 100)
        self.assertEqual(self.event.available_seats, 80)
