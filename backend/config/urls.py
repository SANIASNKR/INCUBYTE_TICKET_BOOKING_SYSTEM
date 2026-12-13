from django.conf import settings
from django.contrib import admin
from django.http import HttpResponse, JsonResponse
from django.urls import include, path, re_path
from django.views.static import serve

from events.views import EventListCreateView


def health_check(_request):
    return JsonResponse({"status": "ok"})


def serve_frontend_asset(request, path):
    return serve(request, path, document_root=settings.FRONTEND_DIST_DIR / "assets")


def spa_index(_request):
    index_path = settings.FRONTEND_DIST_DIR / "index.html"
    if index_path.exists():
        return HttpResponse(index_path.read_text(encoding="utf-8"), content_type="text/html")
    return JsonResponse({"status": "ok", "service": "event-ticket-booking-api"})


urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/health/", health_check, name="health-check"),
    path("api/auth/", include("accounts.urls")),
    re_path(r"^api/events$", EventListCreateView.as_view(), name="event-list-create-noslash"),
    path("api/events/", include("events.urls")),
    path("api/bookings/", include("events.booking_urls")),
    path("api/payments/", include("payments.urls")),
    re_path(r"^assets/(?P<path>.*)$", serve_frontend_asset),
    re_path(
        r"^(?!api(?:/|$)|admin(?:/|$)|static(?:/|$)|assets(?:/|$)).*$",
        spa_index,
        name="spa-index",
    ),
]
