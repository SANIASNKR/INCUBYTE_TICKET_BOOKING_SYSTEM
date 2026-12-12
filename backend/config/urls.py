from django.contrib import admin
from django.urls import include, path, re_path

from events.views import EventListCreateView

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/auth/", include("accounts.urls")),
    re_path(r"^api/events$", EventListCreateView.as_view(), name="event-list-create-noslash"),
    path("api/events/", include("events.urls")),
    path("api/bookings/", include("events.booking_urls")),
    path("api/payments/", include("payments.urls")),
]
