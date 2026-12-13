from decimal import Decimal

from rest_framework import serializers

from .models import Booking, Event, GiftCard, Offer


class EventSerializer(serializers.ModelSerializer):
    class Meta:
        model = Event
        fields = [
            "id",
            "title",
            "description",
            "event_code",
            "venue",
            "city",
            "category",
            "start_time",
            "ticket_price",
            "total_seats",
            "available_seats",
            "created_at",
        ]
        read_only_fields = ["id", "created_at"]
        extra_kwargs = {
            "ticket_price": {"min_value": Decimal("0.00")},
        }

    def validate(self, attrs):
        total_seats = attrs.get(
            "total_seats", getattr(self.instance, "total_seats", None)
        )
        available_seats = attrs.get(
            "available_seats", getattr(self.instance, "available_seats", None)
        )
        if (
            total_seats is not None
            and available_seats is not None
            and available_seats > total_seats
        ):
            raise serializers.ValidationError({
                "available_seats": "Available seats cannot exceed total seats."
            })
        return attrs


class EventListFilterSerializer(serializers.Serializer):
    date_from = serializers.DateField(required=False)
    date_to = serializers.DateField(required=False)
    min_price = serializers.DecimalField(
        required=False, max_digits=10, decimal_places=2, min_value=Decimal("0")
    )
    max_price = serializers.DecimalField(
        required=False, max_digits=10, decimal_places=2, min_value=Decimal("0")
    )
    category = serializers.CharField(required=False, allow_blank=False)
    city = serializers.CharField(required=False, allow_blank=False)

    def validate(self, attrs):
        date_from = attrs.get("date_from")
        date_to = attrs.get("date_to")
        if date_from and date_to and date_from > date_to:
            raise serializers.ValidationError({
                "date_from": "Must be on or before date_to."
            })

        min_price = attrs.get("min_price")
        max_price = attrs.get("max_price")
        if min_price is not None and max_price is not None and min_price > max_price:
            raise serializers.ValidationError({
                "min_price": "Must be less than or equal to max_price."
            })
        return attrs


class BookingCreateSerializer(serializers.Serializer):
    event = serializers.PrimaryKeyRelatedField(queryset=Event.objects.all())
    quantity = serializers.IntegerField(min_value=1)


class StrictPositiveIntegerField(serializers.IntegerField):
    """Accept JSON integers only, excluding booleans and coercible values."""

    def to_internal_value(self, data):
        if type(data) is not int:
            self.fail("invalid")
        return super().to_internal_value(data)


class AddSeatsSerializer(serializers.Serializer):
    seats = StrictPositiveIntegerField(min_value=1)


class EventSpecificBookingCreateSerializer(serializers.Serializer):
    tickets = StrictPositiveIntegerField(min_value=1)


class BookingSerializer(serializers.ModelSerializer):
    event_title = serializers.CharField(source="event.title", read_only=True)
    event_venue = serializers.CharField(source="event.venue", read_only=True)
    event_city = serializers.CharField(source="event.city", read_only=True)
    event_category = serializers.CharField(source="event.category", read_only=True)
    event_start_time = serializers.DateTimeField(
        source="event.start_time", read_only=True
    )
    payment_id = serializers.SerializerMethodField()
    payment_status = serializers.SerializerMethodField()
    payment_method = serializers.SerializerMethodField()
    amount_paid = serializers.SerializerMethodField()

    def get_payment_id(self, obj):
        payment = getattr(obj, "payment", None)
        return payment.payment_id if payment else None

    def get_payment_status(self, obj):
        payment = getattr(obj, "payment", None)
        return payment.status if payment else None

    def get_payment_method(self, obj):
        payment = getattr(obj, "payment", None)
        return payment.method if payment else None

    def get_amount_paid(self, obj):
        payment = getattr(obj, "payment", None)
        return f"{payment.payable_amount:.2f}" if payment else None

    class Meta:
        model = Booking
        fields = [
            "id",
            "event",
            "event_title",
            "event_venue",
            "event_city",
            "event_category",
            "event_start_time",
            "quantity",
            "price_at_booking",
            "total_price",
            "status",
            "payment_id",
            "payment_status",
            "payment_method",
            "amount_paid",
            "created_at",
            "cancelled_at",
        ]
        read_only_fields = fields


class OfferSerializer(serializers.ModelSerializer):
    class Meta:
        model = Offer
        fields = [
            "id",
            "code",
            "title",
            "description",
            "discount_type",
            "discount_value",
            "min_amount",
            "max_discount",
            "valid_until",
        ]


class OfferValidateSerializer(serializers.Serializer):
    code = serializers.CharField(max_length=40)
    amount = serializers.DecimalField(
        max_digits=10, decimal_places=2, min_value=Decimal("0.01")
    )


class GiftCardSerializer(serializers.ModelSerializer):
    class Meta:
        model = GiftCard
        fields = [
            "id",
            "code",
            "initial_balance",
            "balance",
            "recipient_email",
            "is_active",
            "created_at",
        ]
        read_only_fields = fields


class GiftCardPurchaseSerializer(serializers.Serializer):
    amount = serializers.DecimalField(
        max_digits=10,
        decimal_places=2,
        min_value=Decimal("100.00"),
        max_value=Decimal("50000.00"),
    )
    recipient_email = serializers.EmailField(required=False, allow_blank=True, default="")


class GiftCardValidateSerializer(serializers.Serializer):
    code = serializers.CharField(max_length=32)
