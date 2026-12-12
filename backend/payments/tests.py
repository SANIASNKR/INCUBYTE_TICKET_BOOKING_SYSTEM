from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework.test import APITestCase

from events.models import Booking, Event, GiftCard, Offer


class PaymentGatewayAPITests(APITestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username="payuser", password="StrongPass123!"
        )
        self.other_user = get_user_model().objects.create_user(
            username="otherpayuser", password="StrongPass123!"
        )
        self.event = Event.objects.create(
            title="Mumbai Symphony Live",
            description="Orchestra concert",
            event_code="PAYMUM01",
            venue="NCPA",
            city="Mumbai",
            category="Shows",
            start_time=timezone.now() + timedelta(days=5),
            ticket_price=Decimal("500.00"),
            total_seats=50,
            available_seats=20,
        )
        self.offer = Offer.objects.create(
            code="PAYSAVE100",
            title="Save 100",
            discount_type="flat",
            discount_value=Decimal("100.00"),
            min_amount=Decimal("500.00"),
            is_active=True,
        )
        self.gift_card = GiftCard.objects.create(
            code="GIFT-TEST-1000",
            initial_balance=Decimal("300.00"),
            balance=Decimal("300.00"),
            purchased_by=self.user,
            is_active=True,
        )

    def test_create_payment_order_applies_offer_and_gift_card(self):
        self.client.force_authenticate(user=self.user)
        response = self.client.post(
            "/api/payments/create-order/",
            {
                "event_id": self.event.pk,
                "quantity": 2,
                "offer_code": "PAYSAVE100",
                "gift_card_code": "GIFT-TEST-1000",
            },
            format="json",
        )
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(response.data["gross_amount"], "1000.00")
        self.assertEqual(response.data["offer_discount"], "100.00")
        self.assertEqual(response.data["gift_card_amount"], "300.00")
        self.assertEqual(response.data["payable_amount"], "600.00")
        self.assertEqual(response.data["status"], "created")
        self.assertTrue(response.data["order_id"].startswith("order_"))

    def test_verify_payment_confirms_booking_deducts_seats_and_gift_card(self):
        self.client.force_authenticate(user=self.user)
        order_resp = self.client.post(
            "/api/payments/create-order/",
            {
                "event_id": self.event.pk,
                "quantity": 2,
                "offer_code": "PAYSAVE100",
                "gift_card_code": "GIFT-TEST-1000",
            },
            format="json",
        )
        order_id = order_resp.data["order_id"]

        verify_resp = self.client.post(
            "/api/payments/verify/",
            {
                "order_id": order_id,
                "method": "upi",
                "payment_details": {"upi_id": "sania@okicici"},
            },
            format="json",
        )
        self.assertEqual(verify_resp.status_code, 200, verify_resp.data)
        self.assertEqual(verify_resp.data["payment"]["status"], "paid")
        self.assertTrue(verify_resp.data["payment"]["payment_id"].startswith("pay_"))
        self.assertEqual(verify_resp.data["booking"]["status"], "confirmed")
        self.assertEqual(verify_resp.data["booking"]["quantity"], 2)
        self.assertEqual(verify_resp.data["booking"]["total_price"], "1000.00")

        self.event.refresh_from_db()
        self.gift_card.refresh_from_db()
        self.assertEqual(self.event.available_seats, 18)
        self.assertEqual(self.gift_card.balance, Decimal("0.00"))

    def test_duplicate_verification_returns_409_without_double_booking(self):
        self.client.force_authenticate(user=self.user)
        order_resp = self.client.post(
            "/api/payments/create-order/",
            {"event_id": self.event.pk, "quantity": 1},
            format="json",
        )
        order_id = order_resp.data["order_id"]

        first = self.client.post(
            "/api/payments/verify/",
            {
                "order_id": order_id,
                "method": "card",
                "payment_details": {
                    "card_last4": "4242",
                    "expiry_month": 12,
                    "expiry_year": 2028,
                    "card_cvv": 123,
                },
            },
            format="json",
        )
        self.assertEqual(first.status_code, 200)

        second = self.client.post(
            "/api/payments/verify/",
            {
                "order_id": order_id,
                "method": "card",
                "payment_details": {
                    "card_last4": "4242",
                    "expiry_month": 12,
                    "expiry_year": 2028,
                    "card_cvv": 123,
                },
            },
            format="json",
        )
        self.assertEqual(second.status_code, 409)
        self.event.refresh_from_db()
        self.assertEqual(self.event.available_seats, 19)
        self.assertEqual(Booking.objects.filter(event=self.event).count(), 1)

    def test_failed_payment_returns_402_without_reserving_seats(self):
        self.client.force_authenticate(user=self.user)
        order_resp = self.client.post(
            "/api/payments/create-order/",
            {"event_id": self.event.pk, "quantity": 3},
            format="json",
        )
        order_id = order_resp.data["order_id"]

        fail_resp = self.client.post(
            "/api/payments/verify/",
            {
                "order_id": order_id,
                "method": "upi",
                "payment_details": {"upi_id": "fail@upi"},
            },
            format="json",
        )
        self.assertEqual(fail_resp.status_code, 402)
        self.event.refresh_from_db()
        self.assertEqual(self.event.available_seats, 20)
        self.assertEqual(Booking.objects.filter(event=self.event).count(), 0)

    def test_cancelling_paid_booking_refunds_payment_and_restores_gift_card(self):
        self.client.force_authenticate(user=self.user)
        order_resp = self.client.post(
            "/api/payments/create-order/",
            {
                "event_id": self.event.pk,
                "quantity": 1,
                "gift_card_code": "GIFT-TEST-1000",
            },
            format="json",
        )
        verify_resp = self.client.post(
            "/api/payments/verify/",
            {
                "order_id": order_resp.data["order_id"],
                "method": "netbanking",
                "payment_details": {"bank": "HDFC Bank"},
            },
            format="json",
        )
        booking_id = verify_resp.data["booking"]["id"]

        cancel_resp = self.client.post(f"/api/bookings/{booking_id}/cancel/")
        self.assertEqual(cancel_resp.status_code, 200)

        self.gift_card.refresh_from_db()
        self.assertEqual(self.gift_card.balance, Decimal("300.00"))

        history_resp = self.client.get("/api/payments/me/")
        self.assertEqual(history_resp.status_code, 200)
        self.assertEqual(history_resp.data[0]["status"], "refunded")

    def test_card_payment_rejects_string_expiry_and_requires_integer_month_year(self):
        self.client.force_authenticate(user=self.user)
        order_resp = self.client.post(
            "/api/payments/create-order/",
            {"event_id": self.event.pk, "quantity": 1},
            format="json",
        )
        order_id = order_resp.data["order_id"]

        invalid_details = [
            {"card_last4": "4242", "card_expiry": "DEEEP", "card_cvv": 123},
            {"card_last4": "4242", "expiry_month": "12", "expiry_year": "2028", "card_cvv": 123},
            {"card_last4": "4242", "expiry_month": True, "expiry_year": 2028, "card_cvv": 123},
            {"card_last4": "4242", "expiry_month": 13, "expiry_year": 2028, "card_cvv": 123},
            {"card_last4": "4242", "expiry_month": 1, "expiry_year": 2020, "card_cvv": 123},
        ]
        for details in invalid_details:
            with self.subTest(details=details):
                resp = self.client.post(
                    "/api/payments/verify/",
                    {"order_id": order_id, "method": "card", "payment_details": details},
                    format="json",
                )
                self.assertEqual(resp.status_code, 402)

        ok_resp = self.client.post(
            "/api/payments/verify/",
            {
                "order_id": order_id,
                "method": "card",
                "payment_details": {
                    "card_last4": "4242",
                    "expiry_month": 12,
                    "expiry_year": 2028,
                    "card_cvv": 123,
                },
            },
            format="json",
        )
        self.assertEqual(ok_resp.status_code, 200)
