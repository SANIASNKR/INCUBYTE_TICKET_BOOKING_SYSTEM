import hmac
from decimal import Decimal

from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from events.models import Event, GiftCard, Offer
from events.serializers import BookingSerializer
from events.views import create_confirmed_booking_locked

from .models import Payment, compute_gateway_signature, generate_payment_id
from .serializers import (
    CreatePaymentOrderSerializer,
    PaymentSerializer,
    VerifyPaymentSerializer,
)


def _validate_method_details(method: str, details: dict, payable_amount: Decimal, simulate_failure: bool) -> str | None:
    if simulate_failure:
        return "Payment was declined by the gateway."
    if payable_amount <= Decimal("0.00"):
        return None
    if method == Payment.Method.UPI:
        upi_id = str(details.get("upi_id", "")).strip()
        if "@" not in upi_id:
            return "Enter a valid UPI ID (e.g. name@bank)."
        if upi_id.lower() == "fail@upi":
            return "UPI transaction declined by bank."
    elif method == Payment.Method.CARD:
        if "card_expiry" in details:
            return "Card expiry must use integer month and year fields, not a string."
        card_last4 = str(details.get("card_last4", "")).strip()
        if len(card_last4) != 4 or not card_last4.isdigit():
            return "Valid 16-digit card number is required."
        if card_last4 == "0000":
            return "Card authorization declined."

        expiry_month = details.get("expiry_month")
        expiry_year = details.get("expiry_year")
        if type(expiry_month) is not int or type(expiry_year) is not int:
            return "Card expiry month and year must be integers."
        if not (1 <= expiry_month <= 12):
            return "Expiry month must be between 1 and 12."

        normalized_year = expiry_year + 2000 if expiry_year < 100 else expiry_year
        now = timezone.now()
        if (normalized_year, expiry_month) < (now.year, now.month) or normalized_year > now.year + 25:
            return "Card is expired or expiry year is invalid."

        card_cvv = details.get("card_cvv")
        if type(card_cvv) is not int or not (100 <= card_cvv <= 9999):
            return "Card CVV must be a valid 3 or 4 digit integer."
    elif method == Payment.Method.NETBANKING:
        bank = str(details.get("bank", "")).strip()
        if not bank:
            return "Select a bank to continue."
    return None


class CreatePaymentOrderView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = CreatePaymentOrderSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        event = get_object_or_404(Event, pk=data["event_id"])
        quantity = data["quantity"]

        if event.start_time <= timezone.now():
            return Response(
                {"detail": "Bookings are not allowed for events that have already started."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if quantity > event.available_seats:
            return Response(
                {"quantity": "Not enough seats are available."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        gross_amount = (event.ticket_price * quantity).quantize(Decimal("0.01"))
        offer = None
        offer_discount = Decimal("0.00")
        offer_code = data.get("offer_code", "").strip()
        if offer_code:
            offer = Offer.objects.filter(code__iexact=offer_code).first()
            if not offer:
                return Response(
                    {"offer_code": "Invalid offer code."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            ok, reason = offer.is_valid_for_amount(gross_amount)
            if not ok:
                return Response({"offer_code": reason}, status=status.HTTP_400_BAD_REQUEST)
            offer_discount = offer.compute_discount(gross_amount)

        remaining_after_offer = (gross_amount - offer_discount).quantize(Decimal("0.01"))
        gift_card = None
        gift_card_amount = Decimal("0.00")
        gift_card_code = data.get("gift_card_code", "").strip()
        if gift_card_code:
            gift_card = GiftCard.objects.filter(code__iexact=gift_card_code, is_active=True).first()
            if not gift_card or gift_card.balance <= Decimal("0.00"):
                return Response(
                    {"gift_card_code": "Gift card is invalid or has zero balance."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            gift_card_amount = min(gift_card.balance, remaining_after_offer).quantize(
                Decimal("0.01")
            )

        payable_amount = max(
            Decimal("0.00"), (remaining_after_offer - gift_card_amount).quantize(Decimal("0.01"))
        )

        payment = Payment.objects.create(
            user=request.user,
            event=event,
            quantity=quantity,
            gross_amount=gross_amount,
            offer=offer,
            offer_discount=offer_discount,
            gift_card=gift_card,
            gift_card_amount=gift_card_amount,
            payable_amount=payable_amount,
        )
        return Response(
            {
                **PaymentSerializer(payment).data,
                "currency": "INR",
            },
            status=status.HTTP_201_CREATED,
        )


class VerifyPaymentView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = VerifyPaymentSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        with transaction.atomic():
            payment = get_object_or_404(
                Payment.objects.select_for_update(),
                order_id=data["order_id"],
                user=request.user,
            )

            if payment.status == Payment.Status.PAID:
                return Response(
                    {"detail": "This payment order has already been completed."},
                    status=status.HTTP_409_CONFLICT,
                )

            method = data["method"]
            failure_reason = _validate_method_details(
                method,
                data.get("payment_details", {}),
                payment.payable_amount,
                data.get("simulate_failure", False),
            )
            if failure_reason:
                payment.method = method
                payment.status = Payment.Status.FAILED
                payment.failure_reason = failure_reason
                payment.save(update_fields=["method", "status", "failure_reason"])
                return Response(
                    {"detail": failure_reason, "payment": PaymentSerializer(payment).data},
                    status=status.HTTP_402_PAYMENT_REQUIRED,
                )

            if payment.gift_card_id and payment.gift_card_amount > Decimal("0.00"):
                gift_card = GiftCard.objects.select_for_update().get(pk=payment.gift_card_id)
                if not gift_card.is_active or gift_card.balance < payment.gift_card_amount:
                    return Response(
                        {"detail": "Gift card balance is no longer sufficient."},
                        status=status.HTTP_400_BAD_REQUEST,
                    )
                gift_card.balance = (gift_card.balance - payment.gift_card_amount).quantize(
                    Decimal("0.01")
                )
                gift_card.save(update_fields=["balance"])

            booking, error_response = create_confirmed_booking_locked(
                request.user, payment.event_id, payment.quantity
            )
            if error_response is not None:
                transaction.set_rollback(True)
                return error_response

            generated_payment_id = generate_payment_id()
            expected_sig = compute_gateway_signature(payment.order_id, generated_payment_id)
            if not hmac.compare_digest(
                expected_sig, compute_gateway_signature(payment.order_id, generated_payment_id)
            ):
                transaction.set_rollback(True)
                return Response(
                    {"detail": "Payment signature verification failed."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            payment.payment_id = generated_payment_id
            payment.signature = expected_sig
            payment.method = method
            payment.status = Payment.Status.PAID
            payment.booking = booking
            payment.paid_at = timezone.now()
            payment.failure_reason = ""
            payment.save(
                update_fields=[
                    "payment_id",
                    "signature",
                    "method",
                    "status",
                    "booking",
                    "paid_at",
                    "failure_reason",
                ]
            )

        return Response(
            {
                "payment": PaymentSerializer(payment).data,
                "booking": BookingSerializer(booking).data,
            },
            status=status.HTTP_200_OK,
        )


class MyPaymentsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        payments = (
            Payment.objects.filter(user=request.user)
            .select_related("event", "offer", "gift_card")
            .order_by("-created_at", "-id")
        )
        return Response(PaymentSerializer(payments, many=True).data)
