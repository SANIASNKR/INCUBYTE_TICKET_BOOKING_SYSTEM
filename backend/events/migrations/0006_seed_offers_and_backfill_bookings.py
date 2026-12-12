from decimal import Decimal
from django.db import migrations


def forwards(apps, schema_editor):
    Booking = apps.get_model("events", "Booking")
    for booking in Booking.objects.all():
        updated = False
        if booking.status == "active":
            booking.status = "confirmed"
            updated = True
        if booking.total_price in (None, Decimal("0.00")) and booking.price_at_booking is not None:
            booking.total_price = Decimal(booking.price_at_booking) * booking.quantity
            updated = True
        if updated:
            booking.save(update_fields=["status", "total_price"])

    Offer = apps.get_model("events", "Offer")
    default_offers = [
        {
            "code": "CRED100",
            "title": "CRED Pay Instant Cashback",
            "description": "Flat ₹100 off on ticket orders of ₹500 or more.",
            "discount_type": "flat",
            "discount_value": Decimal("100.00"),
            "min_amount": Decimal("500.00"),
            "max_discount": None,
            "is_active": True,
        },
        {
            "code": "MOVIES20",
            "title": "Weekend Cinema Deal",
            "description": "20% off up to ₹150 on movie and show tickets.",
            "discount_type": "percent",
            "discount_value": Decimal("20.00"),
            "min_amount": Decimal("300.00"),
            "max_discount": Decimal("150.00"),
            "is_active": True,
        },
        {
            "code": "STAGE150",
            "title": "Live Plays & Sports Pass",
            "description": "Flat ₹150 off on orders above ₹800.",
            "discount_type": "flat",
            "discount_value": Decimal("150.00"),
            "min_amount": Decimal("800.00"),
            "max_discount": None,
            "is_active": True,
        },
    ]
    for item in default_offers:
        Offer.objects.get_or_create(code=item["code"], defaults=item)


def backwards(apps, schema_editor):
    pass


class Migration(migrations.Migration):

    dependencies = [
        ("events", "0005_offer_booking_total_price_event_city_and_more"),
    ]

    operations = [
        migrations.RunPython(forwards, backwards),
    ]
