import secrets
from decimal import Decimal

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q
from django.utils import timezone


class Event(models.Model):
    title = models.CharField(max_length=200)
    description = models.TextField()
    event_code = models.CharField(max_length=50, unique=True)
    venue = models.CharField(max_length=200)
    city = models.CharField(max_length=100, blank=True, default="")
    category = models.CharField(max_length=100, default="Other")
    start_time = models.DateTimeField()
    ticket_price = models.DecimalField(max_digits=10, decimal_places=2)
    total_seats = models.PositiveIntegerField()
    available_seats = models.PositiveIntegerField()
    created_at = models.DateTimeField(auto_now_add=True)

    def clean(self):
        if self.available_seats > self.total_seats:
            raise ValidationError({
                "available_seats": "Available seats cannot exceed total seats."
            })

    def __str__(self):
        return self.title


class Booking(models.Model):
    class Status(models.TextChoices):
        CONFIRMED = "confirmed", "Confirmed"
        CANCELLED = "cancelled", "Cancelled"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="bookings"
    )
    event = models.ForeignKey(
        Event, on_delete=models.PROTECT, related_name="bookings"
    )
    quantity = models.PositiveIntegerField()
    price_at_booking = models.DecimalField(max_digits=10, decimal_places=2)
    total_price = models.DecimalField(
        max_digits=10, decimal_places=2, default=Decimal("0.00")
    )
    status = models.CharField(
        max_length=10, choices=Status.choices, default=Status.CONFIRMED
    )
    created_at = models.DateTimeField(auto_now_add=True)
    cancelled_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=Q(quantity__gt=0), name="booking_quantity_gt_zero"
            )
        ]

    def save(self, *args, **kwargs):
        if (
            self.total_price in (None, Decimal("0.00"))
            and self.price_at_booking is not None
            and self.quantity
        ):
            self.total_price = (Decimal(self.price_at_booking) * self.quantity).quantize(
                Decimal("0.01")
            )
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.quantity} ticket(s) for {self.event}"


class Offer(models.Model):
    class DiscountType(models.TextChoices):
        FLAT = "flat", "Flat"
        PERCENT = "percent", "Percent"

    code = models.CharField(max_length=40, unique=True)
    title = models.CharField(max_length=120)
    description = models.TextField(blank=True, default="")
    discount_type = models.CharField(
        max_length=10, choices=DiscountType.choices, default=DiscountType.FLAT
    )
    discount_value = models.DecimalField(max_digits=10, decimal_places=2)
    min_amount = models.DecimalField(
        max_digits=10, decimal_places=2, default=Decimal("0.00")
    )
    max_discount = models.DecimalField(
        max_digits=10, decimal_places=2, null=True, blank=True
    )
    is_active = models.BooleanField(default=True)
    valid_until = models.DateTimeField(null=True, blank=True)

    def is_valid_for_amount(self, amount: Decimal) -> tuple[bool, str]:
        if not self.is_active:
            return False, "This offer is no longer active."
        if self.valid_until and self.valid_until <= timezone.now():
            return False, "This offer has expired."
        if amount < self.min_amount:
            return False, f"Minimum order amount of ₹{self.min_amount} is required."
        return True, ""

    def compute_discount(self, amount: Decimal) -> Decimal:
        if self.discount_type == self.DiscountType.PERCENT:
            discount = (amount * self.discount_value / Decimal("100")).quantize(
                Decimal("0.01")
            )
            if self.max_discount is not None:
                discount = min(discount, self.max_discount)
        else:
            discount = self.discount_value
        return min(discount, amount).quantize(Decimal("0.01"))

    def __str__(self):
        return self.code


def generate_gift_card_code() -> str:
    token = secrets.token_hex(4).upper()
    return f"GIFT-{token[:4]}-{token[4:]}"


class GiftCard(models.Model):
    code = models.CharField(
        max_length=32, unique=True, default=generate_gift_card_code
    )
    initial_balance = models.DecimalField(max_digits=10, decimal_places=2)
    balance = models.DecimalField(max_digits=10, decimal_places=2)
    purchased_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="gift_cards",
    )
    recipient_email = models.EmailField(blank=True, default="")
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.code} (₹{self.balance})"
