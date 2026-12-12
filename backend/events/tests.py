from django.test import TestCase
from django.utils import timezone
from datetime import timedelta
from decimal import Decimal
from .models import Booking, Event
from django.core.exceptions import ValidationError
from django.contrib.auth import get_user_model
from django.db import connections
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from rest_framework.test import APITransactionTestCase, APITestCase


class EventModelTests(TestCase):
    def test_available_seats_cannot_exceed_total_seats(self):

        event = Event(
            title="Python Conference",
            description="Python development event",
            event_code="PYCONF2029",
            venue="Chandigarh",
            start_time=timezone.now() + timedelta(days=7),
            ticket_price=Decimal("499.00"),
            total_seats=100,
            available_seats=120
        )

        with self.assertRaises(ValidationError):
            event.full_clean()

    def test_event_has_creation_timestamp(self):
        event = Event.objects.create(
            title="Python Conference",
            description="Python development event",
            event_code="PYCONF2028",
            venue="Chandigarh",
            start_time=timezone.now() + timedelta(days=7),
            ticket_price=Decimal("499.00"),
            total_seats=100,
            available_seats=100
        )

        self.assertIsNotNone(event.created_at)

    def test_event_can_be_created(self):
        event = Event.objects.create(
            title="Python Developer Conference",
            description="A conference for Python developers",
            event_code="PYCONF2027",
            venue="Chandigarh",
            start_time=timezone.now() + timedelta(days=7),
            ticket_price=Decimal("499.00"),
            total_seats=100,
            available_seats=100
        )

        self.assertEqual(event.title, "Python Developer Conference")
        self.assertEqual(event.available_seats, 100)


class EventAPITests(APITestCase):
    def setUp(self):
        self.event = Event.objects.create(
            title="Python Developer Conference",
            description="A conference for Python developers",
            event_code="PYCONF2030",
            venue="Chandigarh",
            start_time=timezone.now() + timedelta(days=7),
            ticket_price=Decimal("499.00"),
            total_seats=100,
            available_seats=100,
        )

    def test_events_are_publicly_listed_and_searchable(self):
        response = self.client.get("/api/events/?search=Python")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]["event_code"], "PYCONF2030")

    def test_event_detail_is_public(self):
        response = self.client.get(f"/api/events/{self.event.pk}/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["title"], self.event.title)

    def test_only_staff_can_create_update_or_delete_events(self):
        payload = {
            "title": "New Event",
            "description": "Details",
            "event_code": "NEW2030",
            "venue": "Delhi",
            "start_time": (timezone.now() + timedelta(days=10)).isoformat(),
            "ticket_price": "100.00",
            "total_seats": 50,
            "available_seats": 50,
        }

        regular_user = get_user_model().objects.create_user(
            username="eventuser", password="StrongPass123!"
        )
        self.client.force_authenticate(user=regular_user)
        self.assertEqual(
            self.client.post("/api/events/", payload, format="json").status_code,
            403,
        )

        user = get_user_model().objects.create_user(
            username="eventadmin",
            password="StrongPass123!",
            is_staff=True,
        )
        self.client.force_authenticate(user=user)

        create_response = self.client.post(
            "/api/events/", payload, format="json"
        )
        self.assertEqual(create_response.status_code, 201)
        event_id = create_response.data["id"]

        update_response = self.client.patch(
            f"/api/events/{event_id}/", {"title": "Updated Event"}, format="json"
        )
        self.assertEqual(update_response.status_code, 200)

        delete_response = self.client.delete(f"/api/events/{event_id}/")
        self.assertEqual(delete_response.status_code, 204)


class BookingCreationAPITests(APITestCase):
    def setUp(self):
        self.event = Event.objects.create(
            title="Python Conference",
            description="Python development event",
            event_code="PYBOOK2030",
            venue="Chandigarh",
            start_time=timezone.now() + timedelta(days=7),
            ticket_price=Decimal("499.00"),
            total_seats=10,
            available_seats=10,
        )
        self.user = get_user_model().objects.create_user(
            username="bookinguser", password="StrongPass123!"
        )
        self.client.force_authenticate(user=self.user)

    def test_booking_reserves_seats_and_captures_price(self):
        response = self.client.post(
            "/api/bookings/",
            {"event": self.event.pk, "quantity": 3},
            format="json",
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["quantity"], 3)
        self.assertEqual(response.data["price_at_booking"], "499.00")
        self.event.refresh_from_db()
        self.assertEqual(self.event.available_seats, 7)

    def test_booking_cannot_exceed_available_seats(self):
        response = self.client.post(
            "/api/bookings/",
            {"event": self.event.pk, "quantity": 11},
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.event.refresh_from_db()
        self.assertEqual(self.event.available_seats, 10)

    def test_booking_requires_authentication(self):
        self.client.force_authenticate(user=None)
        response = self.client.post(
            "/api/bookings/",
            {"event": self.event.pk, "quantity": 1},
            format="json",
        )

        self.assertEqual(response.status_code, 401)


class BookingOwnershipAndCancellationAPITests(APITestCase):
    def setUp(self):
        self.event = Event.objects.create(
            title="Python Conference",
            description="Python development event",
            event_code="PYCANCEL2030",
            venue="Chandigarh",
            start_time=timezone.now() + timedelta(days=7),
            ticket_price=Decimal("499.00"),
            total_seats=10,
            available_seats=8,
        )
        self.user = get_user_model().objects.create_user(
            username="canceluser", password="StrongPass123!"
        )
        self.other_user = get_user_model().objects.create_user(
            username="otheruser", password="StrongPass123!"
        )
        self.booking = Booking.objects.create(
            user=self.user,
            event=self.event,
            quantity=2,
            price_at_booking=Decimal("499.00"),
        )
        self.client.force_authenticate(user=self.user)

    def test_users_only_see_their_own_bookings(self):
        other_booking = Booking.objects.create(
            user=self.other_user,
            event=self.event,
            quantity=1,
            price_at_booking=Decimal("499.00"),
        )

        response = self.client.get("/api/bookings/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual([row["id"] for row in response.data], [self.booking.pk])
        self.assertNotIn(other_booking.pk, [row["id"] for row in response.data])

    def test_users_can_view_only_their_own_booking(self):
        response = self.client.get(f"/api/bookings/{self.booking.pk}/")
        self.assertEqual(response.status_code, 200)

        self.client.force_authenticate(user=self.other_user)
        response = self.client.get(f"/api/bookings/{self.booking.pk}/")
        self.assertEqual(response.status_code, 404)

    def test_cancellation_restores_seats_only_once(self):
        first = self.client.post(f"/api/bookings/{self.booking.pk}/cancel/")
        self.assertEqual(first.status_code, 200)
        self.assertEqual(first.data["status"], Booking.Status.CANCELLED)
        self.event.refresh_from_db()
        self.assertEqual(self.event.available_seats, 10)

        second = self.client.post(f"/api/bookings/{self.booking.pk}/cancel/")
        self.assertEqual(second.status_code, 409)
        self.event.refresh_from_db()
        self.assertEqual(self.event.available_seats, 10)

    def test_booking_cannot_be_cancelled_twice(self):
        event = Event.objects.create(
            title="Double Cancellation Conference",
            description="An event for testing repeated cancellation",
            event_code="PYCANCELTWICE2030",
            venue="Chandigarh",
            start_time=timezone.now() + timedelta(days=7),
            ticket_price=Decimal("499.00"),
            total_seats=5,
            available_seats=5,
        )
        booking_response = self.client.post(
            "/api/bookings/",
            {"event": event.pk, "quantity": 2},
            format="json",
        )
        self.assertEqual(booking_response.status_code, 201)
        booking_id = booking_response.data["id"]

        first_cancellation = self.client.post(
            f"/api/bookings/{booking_id}/cancel/"
        )
        self.assertEqual(first_cancellation.status_code, 200)
        self.assertEqual(first_cancellation.data["status"], Booking.Status.CANCELLED)

        second_cancellation = self.client.post(
            f"/api/bookings/{booking_id}/cancel/"
        )

        booking = Booking.objects.get(pk=booking_id)
        event.refresh_from_db()
        self.assertEqual(booking.status, Booking.Status.CANCELLED)
        self.assertEqual(event.available_seats, 5)
        self.assertIn(second_cancellation.status_code, (400, 409))

    def test_cancellation_is_rejected_after_event_starts(self):
        self.event.start_time = timezone.now() - timedelta(minutes=1)
        self.event.save(update_fields=["start_time"])

        response = self.client.post(f"/api/bookings/{self.booking.pk}/cancel/")

        self.assertEqual(response.status_code, 400)
        self.event.refresh_from_db()
        self.assertEqual(self.event.available_seats, 8)

    def test_users_cannot_cancel_another_users_booking(self):
        self.client.force_authenticate(user=self.other_user)

        response = self.client.post(f"/api/bookings/{self.booking.pk}/cancel/")

        self.assertEqual(response.status_code, 404)
        self.event.refresh_from_db()
        self.assertEqual(self.event.available_seats, 8)


class BookingConcurrencyAPITests(APITransactionTestCase):
    def setUp(self):
        self.event = Event.objects.create(
            title="Concurrency Conference",
            description="Concurrent booking test",
            event_code="PYRACE2030",
            venue="Chandigarh",
            start_time=timezone.now() + timedelta(days=7),
            ticket_price=Decimal("499.00"),
            total_seats=10,
            available_seats=10,
        )
        self.user = get_user_model().objects.create_user(
            username="raceuser", password="StrongPass123!"
        )

    def test_concurrent_requests_cannot_overbook(self):
        barrier = Barrier(2)

        def attempt_booking():
            try:
                client = self.client_class()
                client.force_authenticate(user=self.user)
                barrier.wait()
                return client.post(
                    "/api/bookings/",
                    {"event": self.event.pk, "quantity": 6},
                    format="json",
                ).status_code
            finally:
                connections.close_all()

        with ThreadPoolExecutor(max_workers=2) as executor:
            statuses = list(executor.map(lambda _: attempt_booking(), range(2)))

        self.assertCountEqual(statuses, [201, 400])
        self.event.refresh_from_db()
        self.assertEqual(self.event.available_seats, 4)
        self.assertEqual(Booking.objects.filter(event=self.event).count(), 1)

# Create your tests here.
