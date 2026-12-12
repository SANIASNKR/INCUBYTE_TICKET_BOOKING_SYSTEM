from datetime import timedelta
from decimal import Decimal
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework.test import APITestCase

from .models import Event


class UpcomingEventListingAPITests(APITestCase):
    def setUp(self):
        self.now = timezone.now()
        self.future_event = self.create_event(
            title="Future Design Conference",
            event_code="UPCOMINGFUTURE2030",
            start_time=self.now + timedelta(days=7),
        )
        self.past_event = self.create_event(
            title="Past Design Conference",
            event_code="UPCOMINGPAST2030",
            start_time=self.now - timedelta(days=7),
        )

    def create_event(
        self,
        *,
        title,
        event_code,
        start_time,
        venue="Chandigarh Convention Hall",
        category="Conference",
        ticket_price=Decimal("150.00"),
    ):
        return Event.objects.create(
            title=title,
            description=f"Details for {title}",
            event_code=event_code,
            venue=venue,
            category=category,
            start_time=start_time,
            ticket_price=ticket_price,
            total_seats=100,
            available_seats=100,
        )

    def listed_event_codes(self, response):
        self.assertEqual(response.status_code, 200, response.data)
        return {event["event_code"] for event in response.data}

    def test_future_event_appears_in_public_listing(self):
        response = self.client.get("/api/events/")

        self.assertIn(
            self.future_event.event_code, self.listed_event_codes(response)
        )

    def test_past_event_is_excluded_from_public_listing(self):
        response = self.client.get("/api/events/")

        self.assertNotIn(
            self.past_event.event_code, self.listed_event_codes(response)
        )

    def test_event_starting_exactly_now_is_excluded(self):
        event = self.create_event(
            title="Opening Moment Concert",
            event_code="UPCOMINGEXACT2030",
            start_time=self.now,
            category="Concert",
        )

        with patch("django.utils.timezone.now", return_value=self.now):
            response = self.client.get("/api/events/")

        self.assertNotIn(event.event_code, self.listed_event_codes(response))

    def test_search_and_filters_return_only_matching_upcoming_events(self):
        past_match = self.create_event(
            title="Jazz Under the Stars",
            event_code="UPCOMINGJAZZPAST2030",
            start_time=self.now - timedelta(days=1),
            venue="Riverside Amphitheatre",
            category="Concert",
            ticket_price=Decimal("125.00"),
        )
        future_match = self.create_event(
            title="Jazz Under the Stars",
            event_code="UPCOMINGJAZZFUTURE2030",
            start_time=self.now + timedelta(days=1),
            venue="Riverside Amphitheatre",
            category="Concert",
            ticket_price=Decimal("125.00"),
        )
        params = {
            "search": "Jazz Under the Stars",
            "category": "Concert",
            "date_from": (self.now.date() - timedelta(days=2)).isoformat(),
            "date_to": (self.now.date() + timedelta(days=2)).isoformat(),
            "min_price": "100.00",
            "max_price": "150.00",
        }

        response = self.client.get("/api/events/", params)

        listed_codes = self.listed_event_codes(response)
        self.assertEqual(listed_codes, {future_match.event_code})
        self.assertNotIn(past_match.event_code, listed_codes)

    def test_staff_can_create_and_update_past_events_while_listing_hides_them(self):
        admin = get_user_model().objects.create_user(
            username="upcomingadmin",
            password="StrongPass123!",
            is_staff=True,
        )
        self.client.force_authenticate(user=admin)
        payload = {
            "title": "Archived Staff Conference",
            "description": "A staff-managed event in the past",
            "event_code": "UPCOMINGADMIN2030",
            "venue": "City Conference Center",
            "category": "Conference",
            "start_time": (self.now - timedelta(days=2)).isoformat(),
            "ticket_price": "200.00",
            "total_seats": 80,
            "available_seats": 80,
        }

        create_response = self.client.post(
            "/api/events/", payload, format="json"
        )
        self.assertEqual(create_response.status_code, 201, create_response.data)
        event_id = create_response.data["id"]

        update_response = self.client.patch(
            f"/api/events/{event_id}/", {"title": "Updated Archived Conference"},
            format="json",
        )
        self.assertEqual(update_response.status_code, 200, update_response.data)

        detail_response = self.client.get(f"/api/events/{event_id}/")
        self.assertEqual(detail_response.status_code, 200)
        self.assertEqual(detail_response.data["title"], "Updated Archived Conference")

        list_response = self.client.get("/api/events/")
        self.assertNotIn(
            "UPCOMINGADMIN2030", self.listed_event_codes(list_response)
        )
