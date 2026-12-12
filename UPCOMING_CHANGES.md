# Upcoming Changes

This document tracks all planned enhancements to the Event Ticket Booking System, strictly aligned with the **TDD Kata: Event Ticket Booking System** specification and the requested UI/feature updates.

---

## Planned Scope of Changes

1. **Navigation & Category Tabs**
   - Add clickable category options in the secondary navigation bar: **Shows**, **Movies**, **Plays**, **Sports** (plus ability to view all events).
   - Ensure backend and frontend support category filtering (`GET /api/events/?category=...` and `/api/events/search?category=...`) and category selection in the admin event editor.

2. **Location Selector & City Filtering**
   - Add a city/location selector in the top header with exactly the 5 requested cities: **Ahmedabad**, **Pune**, **Chandigarh**, **Delhi**, **Mumbai** (plus an optional All Cities reset).
   - Add `city` support on the `Event` model (with migration), serializer, and listing/search API filtering (`?city=...`), and wire the header location selector to filter displayed events dynamically.

3. **Header Right-Side Utility Links: Offers & Gift Cards**
   - Place **Offers** and **Gift Cards** exclusively on the right side of the secondary navigation bar (matching the requested clean layout).
   - Build real, interactive **Offers** (promo codes with percentage/flat discounts) and **Gift Cards** (purchasable/redeemable gift card codes with balance tracking) backed by API endpoints and validated with TDD.

4. **Moving Hero Carousel**
   - Add a smooth auto-advancing, interactive moving carousel banner right below the secondary navigation bar with previous/next controls, slide indicators, and pause-on-hover, styled cleanly without generic AI-template visuals.

5. **PDF Compliance & Gap Closure**
   - Persist `total_price` (`ticket_price * quantity`) on `Booking` and align booking status values to **`confirmed`** and **`cancelled`** (matching the PDF specification).
   - Ensure duplicate `event_code` returns a clear validation error on create and update.
   - Ensure slashless and trailing-slash API route compatibility across all PDF endpoints (`POST /api/events`, `GET /api/events`, `GET /api/events/search`, `PUT /api/events/:id`, `DELETE /api/events/:id`, `POST /api/events/:id/book`, `POST /api/events/:id/add-seats`, `GET /api/bookings/me`, `POST /api/bookings/:id/cancel`).
   - Expose **date range** and **price range** filters in the frontend.
   - Add **Admin Add Seats** UI (`POST /api/events/:id/add-seats`) alongside Add, Edit, and Delete Event controls.
   - Ensure "Book" button lets users choose ticket quantity and is disabled for sold-out or started events.

6. **Strict Test-Driven Development (TDD) Everywhere**
   - **Backend TDD**: Write failing tests first (Red), implement minimal code to pass (Green), and refactor cleanly (Refactor) across models, serializers, filters, offers/gift cards, bookings, and payment gateway.
   - **Frontend TDD**: Set up Vitest + React Testing Library (`jsdom`) and write tests before building each UI component/workflow (header, location filter, category tabs, carousel, event cards, admin controls, offers/gift cards, and payment checkout).

7. **Payment Gateway Integration (Final Feature Phase)**
   - Implement a full Payment Gateway workflow:
     - Backend `Payment` model & transactional endpoints (`POST /api/payments/create-order/`, `POST /api/payments/verify/`).
     - Support payment methods (**UPI**, **Card**, **NetBanking**), optional Offer promo code & Gift Card balance deduction, server-side signature/status verification, and atomic seat locking + booking confirmation upon successful payment.
     - Handle payment failures, tampered amounts/signatures, and refunds on booking cancellation.
     - Frontend Payment Checkout modal wired into the ticket booking flow with full unit/integration tests.

8. **Clean, Non-AI-Looking Design & Deliverables**
   - Refactor the visual design to match a grounded, real-world ticketing platform (white header, sharp search bar, coral-red sign-in CTA, neutral sub-nav bar, dark editorial carousel, clean poster-style event cards).
   - Update `README.md` (including setup, test commands, and the required `"My AI Usage"` section) and save a verified test report.

---

## Step-by-Step Progress Log

### Step 1: Create `UPCOMING_CHANGES.md` & Verify Baseline
- **Status:** Completed
- **Details:**
  - Verified existing 63 backend tests pass (`manage.py test accounts events --keepdb`).
  - Documented full scope and step-by-step execution plan in `UPCOMING_CHANGES.md`.

### Step 2: Backend PDF Compliance, City Field & Category/Offer/GiftCard Support (TDD)
- **Status:** Completed
- **Tasks:**
  - [x] Write failing backend tests (RED) for `Event.city` filtering, `Booking.total_price` snapshot, `Booking.Status.CONFIRMED`, duplicate `event_code` errors, slashless/slashed PDF routes, and `Offer` / `GiftCard` APIs.
  - [x] Implement models, migrations, serializers, and views (GREEN).
  - [x] Refactor & verify full backend test suite passes (REFACTOR — 71/71 tests passing, `makemigrations --check --dry-run` clean).

### Step 3: Frontend Test Harness Setup (Vitest + React Testing Library)
- **Status:** Completed
- **Tasks:**
  - [x] Install and configure Vitest, `@testing-library/react`, `@testing-library/jest-dom`, `@testing-library/user-event`, and `jsdom`.
  - [x] Add `npm test` script and verify test runner works.

### Step 4: Frontend Layout, Categories, Locations & Moving Carousel (TDD)
- **Status:** Completed
- **Tasks:**
  - [x] Write failing frontend tests (RED) for header search/location (`Ahmedabad`, `Pune`, `Chandigarh`, `Delhi`, `Mumbai`), category tabs (`Shows`, `Movies`, `Plays`, `Sports`), right-side `Offers`/`Gift Cards`, moving carousel, sold-out disabling, and date/price filters.
  - [x] Implement components (`HeaderNav`, `HeroCarousel`, `EventCard`, `Modals`) and non-AI-template visual styling (GREEN — 5/5 frontend tests passing).

### Step 5: Offers, Gift Cards & Admin Seat Management UI (TDD)
- **Status:** Completed
- **Tasks:**
  - [x] Write frontend tests (RED -> GREEN) for Offers view, Gift Cards purchase & lookup view, My Bookings status/cancel, and Admin Add Seats UI (`POST /api/events/:id/add-seats`).
  - [x] Verify all 9 frontend tests pass (`npm test`).

### Step 6: Payment Gateway Backend (TDD)
- **Status:** Completed
- **Tasks:**
  - [x] Write failing backend tests (RED) for payment order creation, offer/gift-card discount calculation, gateway verification, atomic booking confirmation, failure handling (`402`), duplicate verification (`409`), and refund on cancellation.
  - [x] Implement `payments` Django app (`Payment` model, migration, HMAC-SHA256 verification, refund hook in `BookingCancelView`) (GREEN — 5/5 tests passing).

### Step 7: Payment Gateway Frontend Checkout Flow (TDD)
- **Status:** Completed
- **Tasks:**
  - [x] Write failing frontend tests (RED) for the Payment Checkout modal (promo/gift card apply, UPI/Card/NetBanking selection, verification, and error handling).
  - [x] Implement `PaymentCheckoutModal` integrated with `Book` action and payment receipt details in `My Bookings` (GREEN — 11/11 frontend tests passing).

### Step 8: Final Verification, Test Report & Documentation
- **Status:** Completed
- **Tasks:**
  - [x] Run full backend test suite (`manage.py test accounts events payments --keepdb` — **78/78 tests passed**), `manage.py check` (0 issues), and `manage.py makemigrations --check --dry-run` (No changes detected).
  - [x] Run full frontend test suite (`npm test` — **12/12 tests passed across 3 test files**) and production build (`npm run build`).
  - [x] Update `README.md` with setup instructions, API overview, payment gateway docs, and `"My AI Usage"` section, plus `TEST_REPORT.md`.
  - [x] Update `UPCOMING_CHANGES.md` marking all steps complete.

### Step 9: Category Backfill & Strict Integer Card Expiry Fix (TDD)
- **Status:** Completed
- **Tasks:**
  - [x] Backfilled existing `SAMPLE-2027-*` DB rows from `Other` into `Shows`/`Plays` with `city` mapped from venue (`0007_backfill_sample_event_categories`), added `seed_demo_events` command so `Shows`, `Movies`, `Plays`, `Sports`, and all 5 cities have upcoming events, and added category alias mapping (`Shows` → `Shows`/`Concert`/`Music`, `Plays` → `Plays`/`Theatre`/`Arts`).
  - [x] Enforced strict integer `expiry_month`, `expiry_year`, and `card_cvv` (rejecting string `card_expiry` / non-integer values on backend and stripping non-digits in `PaymentCheckoutModal` on frontend).
  - [x] Verified with RED → GREEN TDD across `payments.tests`, `events.test_city_booking_offers`, and `PaymentCheckout.test.jsx`.
