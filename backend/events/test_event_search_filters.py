from datetime import timedelta
from decimal import Decimal

from django.utils import timezone
from rest_framework.test import APITestCase

from .models import Event


class EventSearchAndFilterAPITests(APITestCase):
    def setUp(self):
        today = timezone.localdate()
        self.events = {}
        event_data = [
            {
                "key": "music",
                "title": "Northern Lights Live",
                "event_code": "FILTERMUSIC2030",
                "venue": "Cedar Hall",
                "category": "Music",
                "days": 10,
                "price": "100.00",
            },
            {
                "key": "summit",
                "title": "Cloud Native Summit",
                "event_code": "FILTERTECH2030",
                "venue": "Grand Harbor Convention Center",
                "category": "Technology",
                "days": 20,
                "price": "250.00",
            },
            {
                "key": "theatre",
                "title": "Modern Theatre Gala",
                "event_code": "FILTERARTS2030",
                "venue": "Cedar Hall",
                "category": "Arts",
                "days": 30,
                "price": "400.00",
            },
            {
                "key": "forum",
                "title": "Data Science Forum",
                "event_code": "FILTERDATA2030",
                "venue": "Innovation Center",
                "category": "Technology",
                "days": 40,
                "price": "150.00",
            },
        ]

        category_supported = any(
            field.name == "category" for field in Event._meta.get_fields()
        )
        for item in event_data:
            values = {
                "title": item["title"],
                "description": f"A memorable {item['category'].lower()} event.",
                "event_code": item["event_code"],
                "venue": item["venue"],
                "start_time": timezone.make_aware(
                    timezone.datetime.combine(
                        today + timedelta(days=item["days"]),
                        timezone.datetime.min.time(),
                    )
                ),
                "ticket_price": Decimal(item["price"]),
                "total_seats": 200,
                "available_seats": 200,
            }
            if category_supported:
                values["category"] = item["category"]

            event = Event.objects.create(**values)
            self.events[item["key"]] = event

        self.expected_from = (today + timedelta(days=30)).isoformat()
        self.expected_to = (today + timedelta(days=20)).isoformat()
        self.combined_from = (today + timedelta(days=15)).isoformat()
        self.combined_to = (today + timedelta(days=45)).isoformat()

    def event_codes(self, response):
        self.assertEqual(response.status_code, 200, response.data)
        return {item["event_code"] for item in response.data}

    def test_events_expose_category(self):
        response = self.client.get("/api/events/")

        self.assertEqual(response.status_code, 200)
        event = next(
            item
            for item in response.data
            if item["event_code"] == self.events["music"].event_code
        )
        self.assertIn("category", event)
        self.assertEqual(event["category"], "Music")

    def test_search_matches_event_title(self):
        response = self.client.get("/api/events/", {"search": "Cloud Native Summit"})

        self.assertEqual(
            self.event_codes(response), {self.events["summit"].event_code}
        )

    def test_search_matches_venue(self):
        response = self.client.get("/api/events/", {"search": "Grand Harbor"})

        self.assertEqual(
            self.event_codes(response), {self.events["summit"].event_code}
        )

    def test_filter_by_category(self):
        response = self.client.get("/api/events/", {"category": "Technology"})

        self.assertEqual(
            self.event_codes(response),
            {self.events["summit"].event_code, self.events["forum"].event_code},
        )

    def test_filter_by_start_date_from(self):
        response = self.client.get(
            "/api/events/", {"date_from": self.expected_from}
        )

        self.assertEqual(
            self.event_codes(response),
            {self.events["theatre"].event_code, self.events["forum"].event_code},
        )

    def test_filter_by_start_date_to(self):
        response = self.client.get("/api/events/", {"date_to": self.expected_to})

        self.assertEqual(
            self.event_codes(response),
            {self.events["music"].event_code, self.events["summit"].event_code},
        )

    def test_filter_by_minimum_ticket_price(self):
        response = self.client.get("/api/events/", {"min_price": "200.00"})

        self.assertEqual(
            self.event_codes(response),
            {self.events["summit"].event_code, self.events["theatre"].event_code},
        )

    def test_filter_by_maximum_ticket_price(self):
        response = self.client.get("/api/events/", {"max_price": "150.00"})

        self.assertEqual(
            self.event_codes(response),
            {self.events["music"].event_code, self.events["forum"].event_code},
        )

    def test_combine_category_date_and_price_filters(self):
        response = self.client.get(
            "/api/events/",
            {
                "category": "Technology",
                "date_from": self.combined_from,
                "date_to": self.combined_to,
                "min_price": "200.00",
                "max_price": "300.00",
            },
        )

        self.assertEqual(
            self.event_codes(response), {self.events["summit"].event_code}
        )

    def test_invalid_date_and_price_filters_return_useful_400_errors(self):
        invalid_filters = (
            ("date_from", "not-a-date"),
            ("date_to", "2026-99-99"),
            ("min_price", "free"),
            ("max_price", "expensive"),
        )
        for parameter, value in invalid_filters:
            with self.subTest(parameter=parameter, value=value):
                response = self.client.get(
                    "/api/events/", {parameter: value}
                )

                self.assertEqual(response.status_code, 400, response.data)
                self.assertIn(parameter, response.data)
                self.assertTrue(str(response.data[parameter]).strip())
