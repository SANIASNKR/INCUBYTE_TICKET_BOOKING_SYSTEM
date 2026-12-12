from django.urls import path, re_path

from .views import (
    BookingCancelView,
    BookingDetailView,
    BookingListCreateView,
    MyBookingsView,
)

urlpatterns = [
    re_path(r"^me/?$", MyBookingsView.as_view(), name="my-bookings"),
    path("", BookingListCreateView.as_view(), name="booking-list-create"),
    re_path(r"^(?P<pk>[0-9]+)/?$", BookingDetailView.as_view(), name="booking-detail"),
    re_path(r"^(?P<pk>[0-9]+)/cancel/?$", BookingCancelView.as_view(), name="booking-cancel"),
]
