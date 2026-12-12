from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework.test import APITestCase

from .models import Booking, Event


class PastEventBookingTests(APITestCase):
    def test_booking_past_event_is_rejected_without_changing_seats(self):
        user = get_user_model().objects.create_user(
            username="past_event_user",
            password="StrongPass123!",
        )
        event = Event.objects.create(
            title="Past Python Conference",
            description="An event that has already started",
            event_code="PASTEVENT2030",
            venue="Chandigarh",
            start_time=timezone.now() - timedelta(hours=1),
            ticket_price=Decimal("499.00"),
            total_seats=10,
            available_seats=10,
        )
        self.client.force_authenticate(user=user)

        response = self.client.post(
            "/api/bookings/",
            {"event": event.pk, "quantity": 1},
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(Booking.objects.filter(event=event).count(), 0)
        event.refresh_from_db()
        self.assertEqual(event.available_seats, 10)
