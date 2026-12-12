# Test Report

## Backend Test Suite (Django + PostgreSQL)

- **Command:** `..\venv\Scripts\python.exe manage.py test accounts events payments --keepdb`
- **Result:** **78 tests ran, 78 passed (OK)**
- **Covered Suites:**
  - `accounts.tests` — User registration, JWT login/refresh, duplicate email/username, password validation, protected endpoints.
  - `events.tests` — Event model validation, staff CRUD permissions, seat booking & row-level locking, concurrency (`APITransactionTestCase`), cancellation & double-cancel protection.
  - `events.test_admin_add_seats` — Admin add-seats authorization & validation.
  - `events.test_event_search_filters` — Search, category, date range, price range, and 400 error handling.
  - `events.test_upcoming_event_listing` — Upcoming-only listing and past-event exclusion.
  - `events.test_past_event_booking` — Past-event booking rejection.
  - `events.test_assignment_api_routes` — Slashless & trailing-slash PDF API routes (`/api/events/:id/book`, `/api/bookings/me`, `/api/events/search`).
  - `events.test_city_booking_offers` — City filtering, `total_price` snapshot, `confirmed` status, duplicate `event_code` on create/update, slashless PDF routes, Offers & Gift Cards APIs.
  - `payments.tests` — Payment order creation, offer/gift-card discount calculation, UPI/Card/NetBanking verification, duplicate payment `409`, failed payment `402`, and refund + gift card balance restoration on cancellation.
- **System Checks:**
  - `manage.py check` — `System check identified no issues (0 silenced).`
  - `manage.py makemigrations --check --dry-run` — `No changes detected`

## Frontend Test Suite (Vitest + React Testing Library)

- **Command:** `npm test`
- **Result:** **3 test files, 12 tests passed**
- **Covered Suites:**
  - `src/App.test.jsx` (5 tests) — Header search bar, 5-city location dropdown (`Ahmedabad`, `Pune`, `Chandigarh`, `Delhi`, `Mumbai`), `Sign in` button, left category tabs (`Shows`, `Movies`, `Plays`, `Sports`), right-side `Offers` & `Gift Cards` only, moving carousel navigation & timer auto-advance, sold-out button state, and date/price filter forwarding.
  - `src/OffersAdmin.test.jsx` (4 tests) — Offers listing & promo validation, Gift Card purchase & balance lookup, Admin `+ Seats` modal (`addSeats`), and `My Bookings` `confirmed` status & cancellation.
  - `src/PaymentCheckout.test.jsx` (3 tests) — Payment Checkout modal order creation, promo code recalculation, UPI payment verification, gateway decline error handling, and strict integer card expiry month/year validation.
- **Production Build:**
  - `npm run build` (`vite build`) — Succeeded (`dist/` generated in 618ms).
