from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework.test import APITestCase

from .models import Booking, Event


class AssignmentCompatibleAPIRouteTests(APITestCase):
    def setUp(self):
        self.now = timezone.now()
        self.user = get_user_model().objects.create_user(
            username="routeuser", password="StrongPass123!"
        )
        self.other_user = get_user_model().objects.create_user(
            username="routeother", password="StrongPass123!"
        )
        self.conference = self.create_event(
            title="Cloud Summit",
            event_code="ROUTECLOUD2030",
            venue="Innovation Hall",
            category="Technology",
            days=10,
            price="200.00",
        )
        self.concert = self.create_event(
            title="Jazz Festival",
            event_code="ROUTEJAZZ2030",
            venue="Grand Harbor",
            category="Concert",
            days=20,
            price="150.00",
        )
        self.sports_event = self.create_event(
            title="City Tennis Open",
            event_code="ROUTESPORT2030",
            venue="Central Stadium",
            category="Sports",
            days=30,
            price="250.00",
        )
        self.past_event = self.create_event(
            title="Cloud Summit Past",
            event_code="ROUTEPAST2030",
            venue="Old Innovation Hall",
            category="Technology",
            days=-2,
            price="200.00",
        )

    def create_event(self, *, title, event_code, venue, category, days, price):
        return Event.objects.create(
            title=title,
            description=f"Details for {title}",
            event_code=event_code,
            venue=venue,
            category=category,
            start_time=self.now + timedelta(days=days),
            ticket_price=Decimal(price),
            total_seats=10,
            available_seats=5,
        )

    @staticmethod
    def path_forms(path):
        return (path, f"{path}/")

    def assert_search_route_results(self, params, expected_codes):
        for path in self.path_forms("/api/events/search"):
            with self.subTest(path=path, params=params):
                response = self.client.get(path, params)
                self.assertEqual(
                    response.status_code,
                    200,
                    getattr(response, "data", response.content),
                )
                self.assertEqual(
                    {item["event_code"] for item in response.data}, expected_codes
                )

    def test_event_specific_booking_creates_two_tickets_and_decreases_seats(self):
        self.client.force_authenticate(user=self.user)

        for path in self.path_forms(f"/api/events/{self.conference.pk}/book"):
            with self.subTest(path=path):
                before = Event.objects.get(pk=self.conference.pk).available_seats
                response = self.client.post(path, {"tickets": 2}, format="json")

                self.assertEqual(
                    response.status_code,
                    201,
                    getattr(response, "data", response.content),
                )
                booking = Booking.objects.get(pk=response.data["id"])
                self.assertEqual(booking.event_id, self.conference.pk)
                self.assertEqual(booking.quantity, 2)
                self.assertEqual(
                    Event.objects.get(pk=self.conference.pk).available_seats,
                    before - 2,
                )

    def test_event_specific_booking_requires_authentication(self):
        for path in self.path_forms(f"/api/events/{self.conference.pk}/book"):
            with self.subTest(path=path):
                response = self.client.post(
                    path, {"tickets": 2}, format="json"
                )
                self.assertEqual(
                    response.status_code,
                    401,
                    getattr(response, "data", response.content),
                )

    def test_event_specific_booking_rejects_invalid_ticket_quantities(self):
        self.client.force_authenticate(user=self.user)
        invalid_payloads = (
            {},
            {"tickets": 0},
            {"tickets": -1},
            {"tickets": 1.5},
            {"tickets": "many"},
            {"tickets": True},
        )

        for path in self.path_forms(f"/api/events/{self.conference.pk}/book"):
            for payload in invalid_payloads:
                with self.subTest(path=path, payload=payload):
                    response = self.client.post(path, payload, format="json")
                    self.assertEqual(
                        response.status_code,
                        400,
                        getattr(response, "data", response.content),
                    )

        self.assertEqual(
            Event.objects.get(pk=self.conference.pk).available_seats, 5
        )
        self.assertFalse(Booking.objects.filter(event=self.conference).exists())

    def test_event_specific_booking_rejects_insufficient_seats_without_update(self):
        self.client.force_authenticate(user=self.user)

        for path in self.path_forms(f"/api/events/{self.conference.pk}/book"):
            with self.subTest(path=path):
                response = self.client.post(
                    path, {"tickets": 6}, format="json"
                )
                self.assertEqual(
                    response.status_code,
                    400,
                    getattr(response, "data", response.content),
                )
                self.assertEqual(
                    Event.objects.get(pk=self.conference.pk).available_seats, 5
                )

    def test_event_specific_booking_rejects_past_events(self):
        self.client.force_authenticate(user=self.user)

        for path in self.path_forms(f"/api/events/{self.past_event.pk}/book"):
            with self.subTest(path=path):
                response = self.client.post(path, {"tickets": 1}, format="json")
                self.assertEqual(
                    response.status_code,
                    400,
                    getattr(response, "data", response.content),
                )
                self.assertEqual(
                    Event.objects.get(pk=self.past_event.pk).available_seats, 5
                )
                self.assertFalse(Booking.objects.filter(event=self.past_event).exists())

    def test_my_bookings_returns_only_the_authenticated_users_bookings(self):
        own_booking = Booking.objects.create(
            user=self.user,
            event=self.conference,
            quantity=1,
            price_at_booking=self.conference.ticket_price,
        )
        other_booking = Booking.objects.create(
            user=self.other_user,
            event=self.concert,
            quantity=1,
            price_at_booking=self.concert.ticket_price,
        )
        self.client.force_authenticate(user=self.user)

        for path in self.path_forms("/api/bookings/me"):
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assertEqual(
                    response.status_code,
                    200,
                    getattr(response, "data", response.content),
                )
                booking_ids = {item["id"] for item in response.data}
                self.assertEqual(booking_ids, {own_booking.pk})
                self.assertNotIn(other_booking.pk, booking_ids)

    def test_my_bookings_requires_authentication(self):
        for path in self.path_forms("/api/bookings/me"):
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assertEqual(
                    response.status_code,
                    401,
                    getattr(response, "data", response.content),
                )

    def test_event_search_by_name(self):
        self.assert_search_route_results(
            {"search": "Cloud Summit"}, {self.conference.event_code}
        )

    def test_event_search_by_venue(self):
        self.assert_search_route_results(
            {"search": "Grand Harbor"}, {self.concert.event_code}
        )

    def test_event_search_category_filter(self):
        self.assert_search_route_results(
            {"category": "Technology"}, {self.conference.event_code}
        )

    def test_event_search_date_range_filter(self):
        self.assert_search_route_results(
            {
                "date_from": (self.now.date() + timedelta(days=9)).isoformat(),
                "date_to": (self.now.date() + timedelta(days=11)).isoformat(),
            },
            {self.conference.event_code},
        )

    def test_event_search_price_range_filter(self):
        self.assert_search_route_results(
            {"min_price": "175.00", "max_price": "225.00"},
            {self.conference.event_code},
        )

    def test_event_search_combined_filters(self):
        self.assert_search_route_results(
            {
                "search": "Cloud Summit",
                "category": "Technology",
                "date_from": (self.now.date() + timedelta(days=9)).isoformat(),
                "date_to": (self.now.date() + timedelta(days=11)).isoformat(),
                "min_price": "200.00",
                "max_price": "200.00",
            },
            {self.conference.event_code},
        )

    def test_event_search_returns_only_upcoming_events(self):
        self.assert_search_route_results(
            {},
            {
                self.conference.event_code,
                self.concert.event_code,
                self.sports_event.event_code,
            },
        )

    def test_existing_event_list_search_route_remains_available(self):
        response = self.client.get(
            "/api/events/", {"search": "Cloud Summit"}
        )

        self.assertEqual(
            response.status_code,
            200,
            getattr(response, "data", response.content),
        )
        self.assertEqual(
            {item["event_code"] for item in response.data},
            {self.conference.event_code},
        )

