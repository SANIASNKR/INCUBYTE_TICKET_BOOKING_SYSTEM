import hashlib
import hmac
import secrets
from decimal import Decimal

from django.conf import settings
from django.db import models

from events.models import Booking, Event, GiftCard, Offer


def generate_order_id() -> str:
    return f"order_{secrets.token_hex(8)}"


def generate_payment_id() -> str:
    return f"pay_{secrets.token_hex(8)}"


def compute_gateway_signature(order_id: str, payment_id: str) -> str:
    payload = f"{order_id}:{payment_id}".encode("utf-8")
    secret = settings.SECRET_KEY.encode("utf-8")
    return hmac.new(secret, payload, hashlib.sha256).hexdigest()


class Payment(models.Model):
    class Status(models.TextChoices):
        CREATED = "created", "Created"
        PAID = "paid", "Paid"
        FAILED = "failed", "Failed"
        REFUNDED = "refunded", "Refunded"

    class Method(models.TextChoices):
        UPI = "upi", "UPI"
        CARD = "card", "Card"
        NETBANKING = "netbanking", "NetBanking"
        GIFT_CARD = "gift_card", "Gift Card"

    order_id = models.CharField(max_length=64, unique=True, default=generate_order_id)
    payment_id = models.CharField(max_length=64, blank=True, default="")
    signature = models.CharField(max_length=128, blank=True, default="")
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="payments"
    )
    event = models.ForeignKey(
        Event, on_delete=models.PROTECT, related_name="payments"
    )
    quantity = models.PositiveIntegerField()
    gross_amount = models.DecimalField(max_digits=10, decimal_places=2)
    offer = models.ForeignKey(
        Offer, on_delete=models.SET_NULL, null=True, blank=True, related_name="payments"
    )
    offer_discount = models.DecimalField(
        max_digits=10, decimal_places=2, default=Decimal("0.00")
    )
    gift_card = models.ForeignKey(
        GiftCard, on_delete=models.SET_NULL, null=True, blank=True, related_name="payments"
    )
    gift_card_amount = models.DecimalField(
        max_digits=10, decimal_places=2, default=Decimal("0.00")
    )
    payable_amount = models.DecimalField(max_digits=10, decimal_places=2)
    method = models.CharField(
        max_length=20, choices=Method.choices, blank=True, default=""
    )
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.CREATED
    )
    booking = models.OneToOneField(
        Booking, on_delete=models.SET_NULL, null=True, blank=True, related_name="payment"
    )
    failure_reason = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)
    paid_at = models.DateTimeField(null=True, blank=True)
    refunded_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"{self.order_id} ({self.status})"
