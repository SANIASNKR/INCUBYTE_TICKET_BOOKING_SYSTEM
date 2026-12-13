import { useCallback, useEffect, useRef, useState } from "react";
import { api, clearTokens, getAccessToken } from "./api.js";
import { EventCard } from "./components/EventCard.jsx";
import { HeaderNav } from "./components/HeaderNav.jsx";
import { HeroCarousel } from "./components/HeroCarousel.jsx";
import { AddSeatsModal, AuthModal, EventEditorModal } from "./components/Modals.jsx";
import { GiftCardsView, OffersView } from "./components/OffersAndGiftCards.jsx";
import { PaymentCheckoutModal } from "./components/PaymentCheckoutModal.jsx";
import { formatEventDate, formatINR } from "./constants.js";

function BookingRow({ booking, onCancel }) {
  const [busy, setBusy] = useState(false);
  const canCancel =
    (booking.status === "confirmed" || booking.status === "active") &&
    (!booking.event_start_time || new Date(booking.event_start_time) > new Date());

  async function handleCancel() {
    setBusy(true);
    try {
      await onCancel(booking);
    } finally {
      setBusy(false);
    }
  }

  return (
    <article className="flex flex-col justify-between gap-4 rounded-lg border border-neutral-200 bg-white p-4 sm:flex-row sm:items-center">
      <div className="min-w-0">
        <div className="flex flex-wrap items-center gap-2 text-xs text-neutral-500">
          <span className="font-mono font-semibold text-neutral-700">Booking #{booking.id}</span>
          {booking.event_category && (
            <span className="rounded bg-neutral-100 px-2 py-0.5 text-neutral-700">
              {booking.event_category}
            </span>
          )}
          {booking.event_city && <span>{booking.event_city}</span>}
        </div>
        <h3 className="mt-1 truncate text-base font-bold text-neutral-900">
          {booking.event_title}
        </h3>
        <p className="mt-1 text-xs text-neutral-600">
          {booking.quantity} {booking.quantity === 1 ? "ticket" : "tickets"} · Total{" "}
          <span className="font-semibold text-neutral-900">
            {formatINR(booking.total_price || Number(booking.price_at_booking) * booking.quantity)}
          </span>
        </p>
        {booking.payment_id && (
          <p className="mt-0.5 text-xs text-neutral-500">
            Payment: <span className="font-mono">{booking.payment_id}</span> ({booking.payment_method?.toUpperCase()} · {booking.payment_status})
          </p>
        )}
        <p className="mt-0.5 text-xs text-neutral-400">
          Booked {formatEventDate(booking.created_at)}
        </p>
      </div>
      <div className="flex items-center gap-3">
        <span
          className={`rounded px-2.5 py-1 text-xs font-semibold capitalize ${
            booking.status === "cancelled"
              ? "bg-neutral-100 text-neutral-600"
              : "bg-emerald-50 text-emerald-700"
          }`}
        >
          {booking.status}
        </span>
        {canCancel && (
          <button
            type="button"
            onClick={handleCancel}
            disabled={busy}
            className="btn-danger !text-xs"
          >
            {busy ? "Cancelling..." : "Cancel"}
          </button>
        )}
      </div>
    </article>
  );
}

export default function App() {
  const [events, setEvents] = useState([]);
  const [bookings, setBookings] = useState([]);
  const [offers, setOffers] = useState([]);
  const [giftCards, setGiftCards] = useState([]);
  const [user, setUser] = useState(null);

  const [search, setSearch] = useState("");
  const [city, setCity] = useState("");
  const [category, setCategory] = useState("");
  const [dateFrom, setDateFrom] = useState("");
  const [dateTo, setDateTo] = useState("");
  const [minPrice, setMinPrice] = useState("");
  const [maxPrice, setMaxPrice] = useState("");

  const [activeView, setActiveView] = useState("events");
  const [showAuth, setShowAuth] = useState(false);
  const [editorEvent, setEditorEvent] = useState(null);
  const [seatsEvent, setSeatsEvent] = useState(null);
  const [checkoutTarget, setCheckoutTarget] = useState(null);
  const [notice, setNotice] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  const buildCurrentFilters = useCallback(
    () => ({
      search,
      city,
      category,
      date_from: dateFrom,
      date_to: dateTo,
      min_price: minPrice,
      max_price: maxPrice,
    }),
    [search, city, category, dateFrom, dateTo, minPrice, maxPrice]
  );

  const isInitialFilterMount = useRef(true);

  const loadEvents = useCallback(async () => {
    const data = await api.listEvents(buildCurrentFilters());
    setEvents(data);
    setError("");
  }, [buildCurrentFilters]);

  const loadUserCollections = useCallback(async () => {
    if (!getAccessToken()) {
      setBookings([]);
      setGiftCards([]);
      return;
    }
    try {
      const [bookingData, cardData] = await Promise.all([
        api.listBookings(),
        api.listGiftCards().catch(() => []),
      ]);
      setBookings(bookingData);
      setGiftCards(cardData);
    } catch (err) {
      if (!getAccessToken()) {
        setUser(null);
        setBookings([]);
        setGiftCards([]);
      }
      throw err;
    }
  }, []);

  useEffect(() => {
    let active = true;
    Promise.all([
      api.listEvents({}),
      api.listOffers().catch(() => []),
      getAccessToken() ? api.getProfile().catch(() => null) : Promise.resolve(null),
    ])
      .then(async ([eventData, offerData, profile]) => {
        if (!active) return;
        setEvents(eventData);
        setOffers(offerData);
        setUser(profile);
        if (profile) {
          await loadUserCollections().catch(() => {});
        }
      })
      .catch((err) => {
        if (active) setError(err.message);
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [loadUserCollections]);

  useEffect(() => {
    if (isInitialFilterMount.current) {
      isInitialFilterMount.current = false;
      return undefined;
    }
    const timer = setTimeout(() => {
      loadEvents().catch((err) => setError(err.message));
    }, 150);
    return () => clearTimeout(timer);
  }, [loadEvents]);

  async function authenticate(profile) {
    setUser(profile);
    await loadUserCollections();
  }

  function handleBook(event, quantity) {
    setError("");
    setCheckoutTarget({ event, quantity });
  }

  async function handlePaymentSuccess(result) {
    setNotice(
      `Booking confirmed for ${checkoutTarget?.event?.title || "event"} (Payment ID: ${result.payment.payment_id}).`
    );
    await Promise.all([loadEvents(), loadUserCollections()]);
  }

  async function handleCancelBooking(booking) {
    setError("");
    try {
      await api.cancelBooking(booking.id);
      setNotice("Booking cancelled and seats restored.");
      await Promise.all([loadEvents(), loadUserCollections()]);
    } catch (err) {
      setError(err.message);
    }
  }

  async function handleSaveEvent(payload) {
    if (editorEvent?.id) {
      await api.updateEvent(editorEvent.id, payload);
      setNotice("Event updated.");
    } else {
      await api.createEvent(payload);
      setNotice("Event created.");
    }
    await loadEvents();
  }

  async function handleAddSeats(eventId, seats) {
    await api.addSeats(eventId, seats);
    setNotice(`Added ${seats} seats.`);
    await loadEvents();
  }

  async function handleDeleteEvent(event) {
    if (!window.confirm(`Delete "${event.title}"?`)) return;
    setError("");
    try {
      await api.deleteEvent(event.id);
      setNotice("Event deleted.");
      await loadEvents();
    } catch (err) {
      setError(err.message);
    }
  }

  function clearFilters() {
    setSearch("");
    setCity("");
    setCategory("");
    setDateFrom("");
    setDateTo("");
    setMinPrice("");
    setMaxPrice("");
  }

  function logout() {
    clearTokens();
    setUser(null);
    setBookings([]);
    setGiftCards([]);
    setActiveView("events");
    setNotice("Signed out.");
  }

  const hasActiveFilters = Boolean(
    search || city || category || dateFrom || dateTo || minPrice || maxPrice
  );

  return (
    <div className="flex min-h-screen flex-col bg-[#f5f5f5] text-neutral-900">
      <HeaderNav
        search={search}
        onSearchChange={setSearch}
        city={city}
        onCityChange={setCity}
        category={category}
        onCategoryChange={setCategory}
        activeView={activeView}
        onViewChange={setActiveView}
        user={user}
        onOpenAuth={() => setShowAuth(true)}
        onLogout={logout}
      />

      <main className="flex-1">
        {activeView === "events" && (
          <HeroCarousel
            onSelectCategory={(cat) => setCategory(cat)}
            onOpenOffers={() => setActiveView("offers")}
          />
        )}

        {(notice || error) && (
          <div className="mx-auto mt-4 max-w-7xl px-4 sm:px-6 lg:px-8">
            {notice && (
              <div
                role="status"
                className="flex items-center justify-between rounded-md border border-emerald-200 bg-emerald-50 px-4 py-2.5 text-sm text-emerald-800"
              >
                <span>{notice}</span>
                <button type="button" onClick={() => setNotice("")} aria-label="Dismiss message">
                  ✕
                </button>
              </div>
            )}
            {error && (
              <div
                role="alert"
                className="mt-2 flex items-center justify-between rounded-md border border-rose-200 bg-rose-50 px-4 py-2.5 text-sm text-rose-800"
              >
                <span>{error}</span>
                <button type="button" onClick={() => setError("")} aria-label="Dismiss error">
                  ✕
                </button>
              </div>
            )}
          </div>
        )}

        {activeView === "offers" && (
          <OffersView
            offers={offers}
            onUseCode={(code) => setNotice(`Promo code ${code} copied.`)}
            onBack={() => setActiveView("events")}
          />
        )}

        {activeView === "gift-cards" && (
          <GiftCardsView
            user={user}
            giftCards={giftCards}
            onPurchased={loadUserCollections}
            onOpenAuth={() => setShowAuth(true)}
            onBack={() => setActiveView("events")}
          />
        )}

        {activeView === "bookings" && (
          <section className="mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:px-8">
            <div className="mb-6 flex items-center justify-between">
              <div>
                <h1 className="text-2xl font-bold text-neutral-900">My Bookings</h1>
                <p className="mt-1 text-sm text-neutral-600">
                  View confirmed tickets or cancel before the event starts.
                </p>
              </div>
              <button type="button" className="btn-secondary" onClick={() => setActiveView("events")}>
                Browse Events
              </button>
            </div>
            {bookings.length ? (
              <div className="space-y-3">
                {bookings.map((booking) => (
                  <BookingRow
                    key={booking.id}
                    booking={booking}
                    onCancel={handleCancelBooking}
                  />
                ))}
              </div>
            ) : (
              <div className="rounded-lg border border-dashed border-neutral-300 bg-white p-10 text-center">
                <p className="text-sm font-semibold text-neutral-700">No bookings yet</p>
                <button
                  type="button"
                  onClick={() => setActiveView("events")}
                  className="btn-brand mt-3"
                >
                  Explore Events
                </button>
              </div>
            )}
          </section>
        )}

        {activeView === "events" && (
          <section className="mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:px-8">
            <div className="mb-5 flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
              <div>
                <h1 className="text-2xl font-bold text-neutral-900">
                  {category || "Upcoming Events"}
                  {city ? ` in ${city}` : ""}
                </h1>
                <p className="mt-0.5 text-sm text-neutral-600">
                  {events.length} {events.length === 1 ? "event" : "events"} available
                </p>
              </div>
              {user?.is_staff && (
                <button
                  type="button"
                  onClick={() => setEditorEvent(false)}
                  className="btn-brand self-start sm:self-auto"
                >
                  + Add Event
                </button>
              )}
            </div>

            <div className="mb-6 flex flex-wrap items-end gap-3 rounded-lg border border-neutral-200 bg-white p-4">
              <label className="field-label w-40">
                From Date
                <input
                  type="date"
                  aria-label="From date"
                  value={dateFrom}
                  onChange={(e) => setDateFrom(e.target.value)}
                  className="field-input"
                />
              </label>
              <label className="field-label w-40">
                To Date
                <input
                  type="date"
                  aria-label="To date"
                  value={dateTo}
                  onChange={(e) => setDateTo(e.target.value)}
                  className="field-input"
                />
              </label>
              <label className="field-label w-32">
                Min Price
                <input
                  type="number"
                  min="0"
                  aria-label="Min price"
                  value={minPrice}
                  onChange={(e) => setMinPrice(e.target.value)}
                  placeholder="0"
                  className="field-input"
                />
              </label>
              <label className="field-label w-32">
                Max Price
                <input
                  type="number"
                  min="0"
                  aria-label="Max price"
                  value={maxPrice}
                  onChange={(e) => setMaxPrice(e.target.value)}
                  placeholder="5000"
                  className="field-input"
                />
              </label>
              {hasActiveFilters && (
                <button type="button" onClick={clearFilters} className="btn-secondary">
                  Clear Filters
                </button>
              )}
            </div>

            {loading ? (
              <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
                {[1, 2, 3, 4].map((n) => (
                  <div key={n} className="h-80 animate-pulse rounded-lg bg-neutral-200" />
                ))}
              </div>
            ) : events.length ? (
              <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
                {events.map((event) => (
                  <EventCard
                    key={event.id}
                    event={event}
                    user={user}
                    onBook={handleBook}
                    onSignIn={() => setShowAuth(true)}
                    onEdit={setEditorEvent}
                    onAddSeats={setSeatsEvent}
                    onDelete={handleDeleteEvent}
                  />
                ))}
              </div>
            ) : (
              <div className="rounded-lg border border-dashed border-neutral-300 bg-white p-10 text-center">
                <p className="text-sm font-semibold text-neutral-700">
                  No upcoming events match your filters.
                </p>
                {hasActiveFilters && (
                  <button type="button" onClick={clearFilters} className="btn-secondary mt-3">
                    Reset Filters
                  </button>
                )}
              </div>
            )}
          </section>
        )}
      </main>

      <footer className="border-t border-neutral-200 bg-white py-5 text-center text-xs text-neutral-500">
        © {new Date().getFullYear()} Event Ticket Booking System · Shows, Movies, Plays &amp; Sports
      </footer>

      {showAuth && (
        <AuthModal
          onClose={() => setShowAuth(false)}
          onAuthenticated={authenticate}
          setNotice={setNotice}
        />
      )}
      {editorEvent !== null && (
        <EventEditorModal
          event={editorEvent || null}
          onSave={handleSaveEvent}
          onClose={() => setEditorEvent(null)}
        />
      )}
      {seatsEvent && (
        <AddSeatsModal
          event={seatsEvent}
          onConfirm={handleAddSeats}
          onClose={() => setSeatsEvent(null)}
        />
      )}
      {checkoutTarget && (
        <PaymentCheckoutModal
          event={checkoutTarget.event}
          quantity={checkoutTarget.quantity}
          onSuccess={handlePaymentSuccess}
          onClose={() => setCheckoutTarget(null)}
        />
      )}
    </div>
  );
}
