from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.utils import timezone
from rest_framework.test import APITestCase

from .models import Booking, Event, Offer


class CityFilteringAndPDFComplianceTests(APITestCase):
    def setUp(self):
        self.now = timezone.now()
        self.admin = get_user_model().objects.create_user(
            username="cityadmin", password="StrongPass123!", is_staff=True
        )
        self.user = get_user_model().objects.create_user(
            username="cityuser", password="StrongPass123!"
        )
        self.mumbai_show = Event.objects.create(
            title="Indie Acoustic Night",
            description="Live show in Mumbai",
            event_code="MUMSHOW01",
            venue="NCPA",
            city="Mumbai",
            category="Shows",
            start_time=self.now + timedelta(days=5),
            ticket_price=Decimal("750.00"),
            total_seats=100,
            available_seats=100,
        )
        self.pune_play = Event.objects.create(
            title="Waiting for Godot",
            description="Classic theatre play",
            event_code="PUNPLAY01",
            venue="Bal Gandharva",
            city="Pune",
            category="Plays",
            start_time=self.now + timedelta(days=6),
            ticket_price=Decimal("400.00"),
            total_seats=80,
            available_seats=80,
        )
        self.delhi_movie = Event.objects.create(
            title="Mr. & Mrs. Grey",
            description="Thriller premiere",
            event_code="DELMOV01",
            venue="PVR Saket",
            city="Delhi",
            category="Movies",
            start_time=self.now + timedelta(days=3),
            ticket_price=Decimal("320.00"),
            total_seats=150,
            available_seats=150,
        )
        self.chandigarh_sports = Event.objects.create(
            title="North T20 Cup",
            description="Cricket match",
            event_code="CHDSPT01",
            venue="PCA Stadium",
            city="Chandigarh",
            category="Sports",
            start_time=self.now + timedelta(days=8),
            ticket_price=Decimal("1200.00"),
            total_seats=500,
            available_seats=500,
        )

    def test_filter_events_by_city(self):
        response = self.client.get("/api/events/", {"city": "Mumbai"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            [item["event_code"] for item in response.data],
            ["MUMSHOW01"],
        )

    def test_search_events_combines_city_and_category(self):
        response = self.client.get(
            "/api/events/search", {"city": "Pune", "category": "Plays"}
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            [item["event_code"] for item in response.data],
            ["PUNPLAY01"],
        )

    def test_category_tabs_include_mapped_legacy_categories(self):
        Event.objects.create(
            title="Legacy Concert",
            description="Music concert",
            event_code="LEGCON01",
            venue="Arena",
            city="Mumbai",
            category="Concert",
            start_time=self.now + timedelta(days=4),
            ticket_price=Decimal("600.00"),
            total_seats=50,
            available_seats=50,
        )
        response = self.client.get("/api/events/", {"category": "Shows"})
        self.assertEqual(response.status_code, 200)
        codes = {item["event_code"] for item in response.data}
        self.assertIn("MUMSHOW01", codes)
        self.assertIn("LEGCON01", codes)

    def test_booking_stores_total_price_and_confirmed_status(self):
        self.client.force_authenticate(user=self.user)
        response = self.client.post(
            f"/api/events/{self.mumbai_show.pk}/book",
            {"tickets": 3},
            format="json",
        )
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(response.data["total_price"], "2250.00")
        self.assertEqual(response.data["status"], "confirmed")

        booking = Booking.objects.get(pk=response.data["id"])
        self.assertEqual(booking.total_price, Decimal("2250.00"))
        self.assertEqual(booking.status, "confirmed")

    def test_duplicate_event_code_rejected_on_create_and_update(self):
        self.client.force_authenticate(user=self.admin)
        dup_create = self.client.post(
            "/api/events/",
            {
                "title": "Duplicate",
                "description": "Dup desc",
                "event_code": "MUMSHOW01",
                "venue": "Other Venue",
                "city": "Ahmedabad",
                "category": "Shows",
                "start_time": (self.now + timedelta(days=10)).isoformat(),
                "ticket_price": "500.00",
                "total_seats": 50,
                "available_seats": 50,
            },
            format="json",
        )
        self.assertEqual(dup_create.status_code, 400)
        self.assertIn("event_code", dup_create.data)

        dup_update = self.client.put(
            f"/api/events/{self.pune_play.pk}",
            {
                "title": self.pune_play.title,
                "description": self.pune_play.description,
                "event_code": "MUMSHOW01",
                "venue": self.pune_play.venue,
                "city": "Pune",
                "category": "Plays",
                "start_time": self.pune_play.start_time.isoformat(),
                "ticket_price": "400.00",
                "total_seats": 80,
                "available_seats": 80,
            },
            format="json",
        )
        self.assertEqual(dup_update.status_code, 400)
        self.assertIn("event_code", dup_update.data)

    def test_slashless_pdf_routes_work(self):
        self.client.force_authenticate(user=self.admin)
        add_seats = self.client.post(
            f"/api/events/{self.pune_play.pk}/add-seats",
            {"seats": 20},
            format="json",
        )
        self.assertEqual(add_seats.status_code, 200)
        self.assertEqual(add_seats.data["total_seats"], 100)

        self.client.force_authenticate(user=self.user)
        booked = self.client.post(
            f"/api/events/{self.pune_play.pk}/book",
            {"tickets": 2},
            format="json",
        )
        self.assertEqual(booked.status_code, 201)
        booking_id = booked.data["id"]

        cancelled = self.client.post(f"/api/bookings/{booking_id}/cancel")
        self.assertEqual(cancelled.status_code, 200)
        self.assertEqual(cancelled.data["status"], "cancelled")

    def test_delete_event_with_bookings_returns_409_instead_of_500(self):
        self.client.force_authenticate(user=self.user)
        booked = self.client.post(
            f"/api/events/{self.mumbai_show.pk}/book",
            {"tickets": 1},
            format="json",
        )
        self.assertEqual(booked.status_code, 201)

        self.client.force_authenticate(user=self.admin)
        delete_resp = self.client.delete(f"/api/events/{self.mumbai_show.pk}/")
        self.assertEqual(delete_resp.status_code, 409)
        self.assertIn("detail", delete_resp.data)

    def test_negative_ticket_price_rejected(self):
        self.client.force_authenticate(user=self.admin)
        resp = self.client.post(
            "/api/events/",
            {
                "title": "Negative Price Event",
                "description": "Invalid price",
                "event_code": "NEGPRICE01",
                "venue": "Venue",
                "city": "Mumbai",
                "category": "Shows",
                "start_time": (self.now + timedelta(days=5)).isoformat(),
                "ticket_price": "-10.00",
                "total_seats": 10,
                "available_seats": 10,
            },
            format="json",
        )
        self.assertEqual(resp.status_code, 400)
        self.assertIn("ticket_price", resp.data)

    def test_health_check_and_seed_demo_events(self):
        health = self.client.get("/api/health/")
        self.assertEqual(health.status_code, 200)
        self.assertEqual(health.json(), {"status": "ok"})

        call_command("seed_demo_events")
        for category in ("Shows", "Movies", "Plays", "Sports"):
            resp = self.client.get("/api/events/", {"category": category})
            self.assertEqual(resp.status_code, 200)
            self.assertGreaterEqual(len(resp.data), 1, f"Missing seeded {category}")


class OfferAndGiftCardAPITests(APITestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username="offeruser", password="StrongPass123!"
        )
        self.offer = Offer.objects.create(
            code="CRED100",
            title="CRED Pay Cashback",
            description="Flat 100 off",
            discount_type="flat",
            discount_value=Decimal("100.00"),
            min_amount=Decimal("500.00"),
            is_active=True,
        )

    def test_list_and_validate_offers(self):
        list_resp = self.client.get("/api/events/offers/")
        self.assertEqual(list_resp.status_code, 200)
        self.assertGreaterEqual(len(list_resp.data), 1)

        code = list_resp.data[0]["code"]
        val_resp = self.client.post(
            "/api/events/offers/validate/",
            {"code": code, "amount": "1000.00"},
            format="json",
        )
        self.assertEqual(val_resp.status_code, 200)
        self.assertIn("discount_amount", val_resp.data)
        self.assertGreater(Decimal(val_resp.data["discount_amount"]), Decimal("0"))

    def test_invalid_offer_code_returns_400(self):
        resp = self.client.post(
            "/api/events/offers/validate/",
            {"code": "DOESNOTEXIST", "amount": "1000.00"},
            format="json",
        )
        self.assertEqual(resp.status_code, 400)

    def test_purchase_and_validate_gift_card(self):
        self.client.force_authenticate(user=self.user)
        create_resp = self.client.post(
            "/api/events/gift-cards/",
            {"amount": "1000.00"},
            format="json",
        )
        self.assertEqual(create_resp.status_code, 201, create_resp.data)
        code = create_resp.data["code"]
        self.assertEqual(create_resp.data["balance"], "1000.00")

        val_resp = self.client.post(
            "/api/events/gift-cards/validate/",
            {"code": code},
            format="json",
        )
        self.assertEqual(val_resp.status_code, 200)
        self.assertEqual(val_resp.data["balance"], "1000.00")
