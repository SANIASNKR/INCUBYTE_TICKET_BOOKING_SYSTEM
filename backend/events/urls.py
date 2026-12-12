from django.urls import path, re_path

from .views import (
    EventAddSeatsView,
    EventDetailView,
    EventListCreateView,
    EventSearchView,
    EventSpecificBookingView,
    GiftCardListCreateView,
    GiftCardValidateView,
    OfferListView,
    OfferValidateView,
)

urlpatterns = [
    re_path(r"^search/?$", EventSearchView.as_view(), name="event-search"),
    re_path(r"^offers/?$", OfferListView.as_view(), name="offer-list"),
    re_path(r"^offers/validate/?$", OfferValidateView.as_view(), name="offer-validate"),
    re_path(r"^gift-cards/?$", GiftCardListCreateView.as_view(), name="giftcard-list-create"),
    re_path(r"^gift-cards/validate/?$", GiftCardValidateView.as_view(), name="giftcard-validate"),
    path("", EventListCreateView.as_view(), name="event-list-create"),
    re_path(
        r"^(?P<pk>[0-9]+)/book/?$",
        EventSpecificBookingView.as_view(),
        name="event-book",
    ),
    re_path(
        r"^(?P<pk>[0-9]+)/add-seats/?$",
        EventAddSeatsView.as_view(),
        name="event-add-seats",
    ),
    re_path(r"^(?P<pk>[0-9]+)/?$", EventDetailView.as_view(), name="event-detail"),
]
