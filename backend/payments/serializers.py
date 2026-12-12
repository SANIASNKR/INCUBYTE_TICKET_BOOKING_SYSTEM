from rest_framework import serializers

from events.serializers import StrictPositiveIntegerField

from .models import Payment


class CreatePaymentOrderSerializer(serializers.Serializer):
    event_id = serializers.IntegerField(min_value=1)
    quantity = StrictPositiveIntegerField(min_value=1)
    offer_code = serializers.CharField(max_length=40, required=False, allow_blank=True, default="")
    gift_card_code = serializers.CharField(max_length=32, required=False, allow_blank=True, default="")


class VerifyPaymentSerializer(serializers.Serializer):
    order_id = serializers.CharField(max_length=64)
    method = serializers.ChoiceField(choices=Payment.Method.choices)
    payment_details = serializers.DictField(required=False, default=dict)
    simulate_failure = serializers.BooleanField(required=False, default=False)


class PaymentSerializer(serializers.ModelSerializer):
    event_title = serializers.CharField(source="event.title", read_only=True)
    offer_code = serializers.CharField(source="offer.code", read_only=True, default=None)
    gift_card_code = serializers.CharField(source="gift_card.code", read_only=True, default=None)

    class Meta:
        model = Payment
        fields = [
            "id",
            "order_id",
            "payment_id",
            "event",
            "event_title",
            "quantity",
            "gross_amount",
            "offer_code",
            "offer_discount",
            "gift_card_code",
            "gift_card_amount",
            "payable_amount",
            "method",
            "status",
            "booking",
            "failure_reason",
            "created_at",
            "paid_at",
            "refunded_at",
        ]
        read_only_fields = fields
