# Project Handoff

## Project

Event Ticket Booking System for the Incubyte assessment. Backend: Django REST Framework, PostgreSQL, and SimpleJWT. Frontend: React, Vite, and Tailwind CSS.

## Current implementation

- Registration, JWT login/refresh, and an authenticated profile endpoint are present.
- Events have public list/detail/search routes and staff-only create/update/delete operations.
- Staff can add seats through `POST /api/events/{id}/add-seats/`. The endpoint accepts a positive JSON integer `seats` value and returns the event ID plus updated `total_seats` and `available_seats`.
- The add-seats endpoint uses DRF `IsAdminUser` (authenticated staff users only). A strict serializer rejects missing, null, non-integer, boolean, zero, and negative values before any inventory change.
- Seat additions run inside `transaction.atomic()` and lock the event row with `select_for_update()` before incrementing both seat counters. Unknown event IDs return HTTP 404.
- Events have a `category` character field (maximum length 100, default `Other`) exposed by the event serializer and supported on create/update. Migration `events.0004_event_category` adds it safely for existing rows.
- The public event list at `GET /api/events/` supports `search` across the existing title, description, event-code, and venue fields, plus `category`, `date_from`, `date_to`, `min_price`, and `max_price`. These filters combine with AND logic; date bounds apply inclusively to `start_time` and price bounds apply inclusively to `ticket_price`.
- The public event list first restricts results to `start_time > timezone.now()` in `EventListCreateView.get_queryset()`, then applies search and category/date/price filters. The restriction is local to listing; the Event default manager, event detail/update views, and booking views are unchanged.
- Assignment-compatible routes accept both slashless and trailing-slash forms: `POST /api/events/{id}/book` takes `{"tickets": n}`; `GET /api/bookings/me` returns the current user's bookings; and `GET /api/events/search` uses the same upcoming-event queryset, search backend, and category/date/price filters as `GET /api/events/`.
- Event-specific booking validates `tickets` as a strict positive JSON integer, then delegates to the same transactional, row-locked booking creation path used by `POST /api/bookings/` with its existing `{"event": id, "quantity": n}` request format. The existing booking collection routes remain available.
- Invalid dates, malformed or negative prices, and reversed date or price ranges return HTTP 400 with field-specific messages. Listing retains the existing ordering, search behavior, pagination configuration, and response format.
- Booking creation is authenticated and uses a PostgreSQL transaction plus `select_for_update()` on the event row to protect seat availability.
- Booking creation rejects events whose `start_time` is at or before `timezone.now()` with HTTP 400 and the detail message `Bookings are not allowed for events that have already started.`
- Booking cancellation is restricted to the owning user and to events that have not started. The cancellation view locks the booking and event rows.
- A second cancellation now returns HTTP 409 with `This booking has already been cancelled.` before acquiring the event lock or changing seat availability.
- The React client includes registration/login, event search/listing, booking, a My Tickets view, and staff event create/edit/delete controls.

## Verification status

- `test_cancellation_restores_seats_only_once` passes and asserts HTTP 409 on the second attempt while preserving the seat-count assertions.
- `test_booking_cannot_be_cancelled_twice` passes.
- The latest full backend test run, `manage.py test --keepdb`, passed all 63 tests.
- `manage.py check` reports no issues, and `manage.py makemigrations --check --dry-run` reports no changes.
- Existing event search, cancellation, ownership, booking, and concurrency tests remain in place. The duplicate-cancellation test conflict is resolved; the full suite is green.
- Admin add-seats GREEN phase: all five tests in `events/test_admin_add_seats.py` pass, covering admin success and exact inventory increments, ordinary-user 403, unauthenticated 401, and invalid seat values returning 400 without changing inventory.
- Admin add-seats verification: `python manage.py test events.test_admin_add_seats --keepdb` ran 5 tests and passed.
- Category/filter verification: `python manage.py test events.test_event_search_filters --keepdb` ran 10 tests and passed. The latest full backend suite ran 43 tests and passed. `python manage.py check` reports no issues, `python manage.py makemigrations --check --dry-run` reports `No changes detected`, and `python manage.py migrate` applied `events.0004_event_category` successfully to the local development database.
- Upcoming-only listing RED phase: added five tests in `events/test_upcoming_event_listing.py` and ran only that test module with `--keepdb`. One test passed (future events appear); four failed because past and exact-now events are still listed, including a past event matching existing search/category/date/price filters and a staff-created past event. The staff create, update, and detail requests themselves succeeded before the listing assertion failed. No production code was changed in this RED phase.
- Upcoming-only listing GREEN phase: changed `backend/events/views.py` only. `python manage.py test events.test_upcoming_event_listing --keepdb` passed all 5 tests; `python manage.py test accounts events --keepdb` passed all 48 tests; `python manage.py check` reported no issues; `python manage.py makemigrations --check --dry-run` reported `No changes detected` (no migration generated).
- Assignment-compatible route GREEN phase: updated event/booking URLs, views, and serializers; `python manage.py test events.test_assignment_api_routes --keepdb` passed 15 tests; relevant existing event/booking/search tests passed 29 tests; `python manage.py test --keepdb` passed all 63 tests; `python manage.py check` reported no issues; `python manage.py makemigrations --check --dry-run` reported `No changes detected`.

## Known assessment gaps

- No category or advanced event filter gap remains in the backend. The frontend does not yet expose all category/date/price filters.
- Admin-only add-seats backend operation is implemented and verified. A frontend control for adding seats is not implemented.
- The public event listing now returns upcoming events only. Past events remain accessible through the separate detail/update paths as permitted, and booking past/started events remains rejected.
- Booking total-price snapshot remains incomplete; `price_at_booking` is the per-ticket snapshot. Other route aliases required by the current assignment list are now present.
- Booking stores the unit price snapshot rather than a persisted total price, and uses `active` rather than the assignment's `confirmed` status value.
- Assignment deliverables such as AI usage documentation, screenshots, test report, and unedited chat history under `prompts/` are not present.

## Local commands

From `backend/`, use the repository virtual environment on Windows:

```powershell
..\venv\Scripts\python.exe manage.py migrate
..\venv\Scripts\python.exe manage.py runserver
..\venv\Scripts\python.exe manage.py test accounts events --keepdb
..\venv\Scripts\python.exe manage.py check
```

From `frontend/`:

```powershell
npm ci
npm run dev
```

Keep `.env` private and do not add secrets to this handoff file.
