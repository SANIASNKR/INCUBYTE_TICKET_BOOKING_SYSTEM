from decimal import Decimal

from django.db import transaction
from django.db.models import Q
from django.db.models.deletion import ProtectedError
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import filters, generics, status
from rest_framework.permissions import AllowAny, IsAdminUser, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Booking, Event, GiftCard, Offer
from .serializers import (
    AddSeatsSerializer,
    BookingCreateSerializer,
    BookingSerializer,
    EventListFilterSerializer,
    EventSerializer,
    EventSpecificBookingCreateSerializer,
    GiftCardPurchaseSerializer,
    GiftCardSerializer,
    GiftCardValidateSerializer,
    OfferSerializer,
    OfferValidateSerializer,
)


class StaffWritePermissionsMixin:
    def get_permissions(self):
        if self.request.method in ("POST", "PUT", "PATCH", "DELETE"):
            permission_classes = [IsAdminUser]
        else:
            permission_classes = [AllowAny]
        return [permission() for permission in permission_classes]


class EventListingQuerysetMixin:
    queryset = Event.objects.all().order_by("start_time", "id")
    serializer_class = EventSerializer
    filter_backends = [filters.SearchFilter]
    search_fields = ["title", "description", "event_code", "venue", "city"]

    CATEGORY_ALIASES = {
        "shows": ("Shows", "Concert", "Music"),
        "movies": ("Movies", "Cinema", "Film"),
        "plays": ("Plays", "Theatre", "Arts"),
        "sports": ("Sports",),
    }

    def get_queryset(self):
        queryset = super().get_queryset().filter(start_time__gt=timezone.now())
        filter_serializer = EventListFilterSerializer(data=self.request.query_params)
        filter_serializer.is_valid(raise_exception=True)
        values = filter_serializer.validated_data

        if "category" in values:
            requested = values["category"].strip()
            aliases = self.CATEGORY_ALIASES.get(requested.lower())
            if aliases:
                category_query = Q()
                for alias in aliases:
                    category_query |= Q(category__iexact=alias)
                queryset = queryset.filter(category_query)
            else:
                queryset = queryset.filter(category__iexact=requested)
        if "city" in values:
            city = values["city"].strip()
            queryset = queryset.filter(
                Q(city__iexact=city) | (Q(city="") & Q(venue__icontains=city))
            )
        if "date_from" in values:
            queryset = queryset.filter(start_time__date__gte=values["date_from"])
        if "date_to" in values:
            queryset = queryset.filter(start_time__date__lte=values["date_to"])
        if "min_price" in values:
            queryset = queryset.filter(ticket_price__gte=values["min_price"])
        if "max_price" in values:
            queryset = queryset.filter(ticket_price__lte=values["max_price"])

        return queryset


class EventListCreateView(
    StaffWritePermissionsMixin,
    EventListingQuerysetMixin,
    generics.ListCreateAPIView,
):
    pass


class EventSearchView(EventListingQuerysetMixin, generics.ListAPIView):
    pass


class EventDetailView(StaffWritePermissionsMixin, generics.RetrieveUpdateDestroyAPIView):
    queryset = Event.objects.all()
    serializer_class = EventSerializer

    def destroy(self, request, *args, **kwargs):
        try:
            return super().destroy(request, *args, **kwargs)
        except ProtectedError:
            return Response(
                {"detail": "Cannot delete an event that has existing bookings or payments."},
                status=status.HTTP_409_CONFLICT,
            )


class EventAddSeatsView(APIView):
    permission_classes = [IsAdminUser]

    def post(self, request, pk):
        input_serializer = AddSeatsSerializer(data=request.data)
        input_serializer.is_valid(raise_exception=True)
        seats = input_serializer.validated_data["seats"]

        with transaction.atomic():
            event = get_object_or_404(Event.objects.select_for_update(), pk=pk)
            event.total_seats += seats
            event.available_seats += seats
            event.save(update_fields=["total_seats", "available_seats"])

        return Response(
            {
                "id": event.pk,
                "total_seats": event.total_seats,
                "available_seats": event.available_seats,
            },
            status=status.HTTP_200_OK,
        )


def get_user_bookings(user):
    return Booking.objects.filter(user=user).select_related("event").order_by("-created_at", "-id")


def create_confirmed_booking_locked(user, event_id, quantity):
    """Create a confirmed booking while holding a row lock on the Event."""
    with transaction.atomic():
        event = get_object_or_404(Event.objects.select_for_update(), pk=event_id)
        if event.start_time <= timezone.now():
            return None, Response(
                {"detail": "Bookings are not allowed for events that have already started."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if quantity > event.available_seats:
            return None, Response(
                {"quantity": "Not enough seats are available."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        total_price = (event.ticket_price * quantity).quantize(Decimal("0.01"))
        booking = Booking.objects.create(
            user=user,
            event=event,
            quantity=quantity,
            price_at_booking=event.ticket_price,
            total_price=total_price,
            status=Booking.Status.CONFIRMED,
        )
        event.available_seats -= quantity
        event.save(update_fields=["available_seats"])

    return booking, None


class BookingCreationMixin:
    def create_booking(self, request, event_id, quantity):
        booking, error_response = create_confirmed_booking_locked(
            request.user, event_id, quantity
        )
        if error_response is not None:
            return error_response

        return Response(
            BookingSerializer(booking).data,
            status=status.HTTP_201_CREATED,
        )


class BookingListCreateView(BookingCreationMixin, APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        bookings = get_user_bookings(request.user)
        return Response(BookingSerializer(bookings, many=True).data)

    def post(self, request):
        input_serializer = BookingCreateSerializer(data=request.data)
        input_serializer.is_valid(raise_exception=True)
        event_id = input_serializer.validated_data["event"].pk
        quantity = input_serializer.validated_data["quantity"]
        return self.create_booking(request, event_id, quantity)


class EventSpecificBookingView(BookingCreationMixin, APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        input_serializer = EventSpecificBookingCreateSerializer(data=request.data)
        input_serializer.is_valid(raise_exception=True)
        tickets = input_serializer.validated_data["tickets"]
        return self.create_booking(request, pk, tickets)


class MyBookingsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        bookings = get_user_bookings(request.user)
        return Response(BookingSerializer(bookings, many=True).data)


class BookingDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        booking = get_object_or_404(
            Booking.objects.select_related("event"), pk=pk, user=request.user
        )
        return Response(BookingSerializer(booking).data)


class BookingCancelView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        with transaction.atomic():
            booking = get_object_or_404(
                Booking.objects.select_for_update(), pk=pk, user=request.user
            )

            if booking.status == Booking.Status.CANCELLED:
                return Response(
                    {"detail": "This booking has already been cancelled."},
                    status=status.HTTP_409_CONFLICT,
                )

            if booking.status in (Booking.Status.CONFIRMED, "active"):
                event = Event.objects.select_for_update().get(pk=booking.event_id)
                if event.start_time <= timezone.now():
                    return Response(
                        {"detail": "Bookings can only be cancelled before the event starts."},
                        status=status.HTTP_400_BAD_REQUEST,
                    )

                event.available_seats += booking.quantity
                event.save(update_fields=["available_seats"])
                booking.status = Booking.Status.CANCELLED
                booking.cancelled_at = timezone.now()
                booking.save(update_fields=["status", "cancelled_at"])

                from django.apps import apps
                PaymentModel = apps.get_model("payments", "Payment")
                payment = PaymentModel.objects.select_for_update().filter(booking=booking).first()
                if payment and payment.status == "paid":
                    if payment.gift_card_id and payment.gift_card_amount > Decimal("0.00"):
                        gift_card = GiftCard.objects.select_for_update().get(
                            pk=payment.gift_card_id
                        )
                        gift_card.balance = (
                            gift_card.balance + payment.gift_card_amount
                        ).quantize(Decimal("0.01"))
                        gift_card.save(update_fields=["balance"])
                    payment.status = "refunded"
                    payment.refunded_at = timezone.now()
                    payment.save(update_fields=["status", "refunded_at"])

        return Response(BookingSerializer(booking).data)


class OfferListView(generics.ListAPIView):
    permission_classes = [AllowAny]
    serializer_class = OfferSerializer

    def get_queryset(self):
        now = timezone.now()
        return Offer.objects.filter(is_active=True).filter(
            Q(valid_until__isnull=True) | Q(valid_until__gt=now)
        ).order_by("id")


class OfferValidateView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = OfferValidateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        code = serializer.validated_data["code"].strip().upper()
        amount = serializer.validated_data["amount"]

        offer = Offer.objects.filter(code__iexact=code).first()
        if not offer:
            return Response(
                {"code": "Invalid offer code."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        is_valid, reason = offer.is_valid_for_amount(amount)
        if not is_valid:
            return Response({"code": reason}, status=status.HTTP_400_BAD_REQUEST)

        discount_amount = offer.compute_discount(amount)
        return Response({
            "offer": OfferSerializer(offer).data,
            "discount_amount": f"{discount_amount:.2f}",
            "final_amount": f"{(amount - discount_amount):.2f}",
        })


class GiftCardListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        cards = GiftCard.objects.filter(purchased_by=request.user).order_by("-created_at")
        return Response(GiftCardSerializer(cards, many=True).data)

    def post(self, request):
        serializer = GiftCardPurchaseSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        amount = serializer.validated_data["amount"]
        card = GiftCard.objects.create(
            initial_balance=amount,
            balance=amount,
            purchased_by=request.user,
            recipient_email=serializer.validated_data.get("recipient_email", ""),
        )
        return Response(GiftCardSerializer(card).data, status=status.HTTP_201_CREATED)


class GiftCardValidateView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = GiftCardValidateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        code = serializer.validated_data["code"].strip().upper()
        card = GiftCard.objects.filter(code__iexact=code, is_active=True).first()
        if not card:
            return Response(
                {"code": "Gift card not found or inactive."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if card.balance <= Decimal("0.00"):
            return Response(
                {"code": "This gift card has zero remaining balance."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response(GiftCardSerializer(card).data)
