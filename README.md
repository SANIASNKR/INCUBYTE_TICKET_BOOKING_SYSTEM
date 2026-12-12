# Gather Tickets — Event Ticket Booking System

A full-stack Event Ticket Booking System built with **Django REST Framework**, **PostgreSQL**, **SimpleJWT**, **React**, **Vite**, and **Tailwind CSS**, following **Test-Driven Development (TDD)** across backend and frontend.

## Features

- **Authentication:** JWT registration, login, token refresh, and protected user profile endpoints.
- **Event Discovery & Filtering:**
  - Category navigation for **Shows**, **Movies**, **Plays**, and **Sports**.
  - Location filtering for **Ahmedabad**, **Pune**, **Chandigarh**, **Delhi**, and **Mumbai**.
  - Search by title, description, event code, venue, or city, plus date-range and price-range filters.
  - Public listing returns upcoming events only.
- **Offers, Gift Cards & Moving Carousel:**
  - Auto-advancing hero banner carousel with manual slide controls.
  - Active promo offers (`CRED100`, `MOVIES20`, `STAGE150`) and digital gift card purchase & balance lookup.
- **Bookings & Payment Gateway:**
  - Payment checkout flow supporting **UPI**, **Card**, **NetBanking**, promo codes, and gift card balance redemption.
  - Row-locked PostgreSQL transactions (`select_for_update`) prevent overbooking and double payments.
  - Booking records persist `total_price` (`ticket_price × quantity`) and `confirmed` / `cancelled` status.
  - Cancelling a confirmed booking before the event starts releases seats, refunds the payment, and restores any redeemed gift card balance.
- **Admin Controls:** Staff users can create, update, delete events, and add seats (`POST /api/events/:id/add-seats/`).

## Local setup

1. Create a PostgreSQL database and user, then copy `.env.example` to `.env` and set a fresh `SECRET_KEY` plus the database values:

   ```powershell
   python -c "import secrets; print(secrets.token_urlsafe(48))"
   ```

2. Create a virtual environment at the repository root, install backend dependencies, and migrate the database:

   ```powershell
   py -m venv venv
   .\venv\Scripts\python.exe -m pip install -r backend\requirements.txt
   cd backend
   ..\venv\Scripts\python.exe manage.py migrate
   ..\venv\Scripts\python.exe manage.py createsuperuser
   ..\venv\Scripts\python.exe manage.py runserver
   ```

3. In another terminal, install and start the React client:

   ```powershell
   cd frontend
   npm ci
   npm run dev
   ```

The Vite development server proxies `/api` requests to Django at `http://127.0.0.1:8000`.

## API overview

- **Auth:** `POST /api/auth/register/`, `POST /api/auth/login/`, `POST /api/auth/token/refresh/`, `GET /api/auth/protected/`
- **Events:** `GET|POST /api/events/`, `GET /api/events/search/`, `GET|PUT|PATCH|DELETE /api/events/<id>/`, `POST /api/events/<id>/add-seats/`
- **Offers & Gift Cards:** `GET /api/events/offers/`, `POST /api/events/offers/validate/`, `GET|POST /api/events/gift-cards/`, `POST /api/events/gift-cards/validate/`
- **Bookings:** `POST /api/events/<id>/book/`, `GET /api/bookings/me/`, `GET|POST /api/bookings/`, `POST /api/bookings/<id>/cancel/`
- **Payments:** `POST /api/payments/create-order/`, `POST /api/payments/verify/`, `GET /api/payments/me/`

## Tests and production build

```powershell
cd backend
..\venv\Scripts\python.exe manage.py test accounts events payments --keepdb
..\venv\Scripts\python.exe manage.py check
..\venv\Scripts\python.exe manage.py makemigrations --check --dry-run

cd ..\frontend
npm test
npm run build
```

## My AI Usage

- **AI Tools Used:** Google Antigravity (Gemini) for planning, TDD test scaffolding, UI refactoring, and payment gateway implementation.
- **How AI Was Used:**
  - Reviewed the existing Django + React codebase against the TDD Kata specification to identify gaps (`total_price` snapshot, `confirmed` status, city filtering, admin add-seats UI, and frontend tests).
  - Drafted failing RED test cases first in Django (`test_city_booking_offers.py`, `payments/tests.py`) and Vitest (`App.test.jsx`, `OffersAdmin.test.jsx`, `PaymentCheckout.test.jsx`) before implementing models, views, and React components.
  - Designed the clean header, category tabs (`Shows`, `Movies`, `Plays`, `Sports`), 5-city location selector, right-side `Offers` & `Gift Cards` views, moving carousel, and Payment Checkout modal.
- **Reflection:** Writing failing tests before implementation kept API contracts, concurrency locks, and UI state transitions predictable and prevented regressions across existing booking and search flows.
