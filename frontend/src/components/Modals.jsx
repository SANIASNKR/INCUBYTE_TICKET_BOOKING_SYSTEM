import { useState } from "react";
import { api } from "../api.js";
import { ADMIN_CATEGORIES, CITIES } from "../constants.js";

export function AuthModal({ onClose, onAuthenticated, setNotice }) {
  const [mode, setMode] = useState("login");
  const [busy, setBusy] = useState(false);
  const [formError, setFormError] = useState("");

  async function submit(e) {
    e.preventDefault();
    setBusy(true);
    setFormError("");
    const form = new FormData(e.currentTarget);
    const username = form.get("username");
    const password = form.get("password");
    try {
      if (mode === "register") {
        await api.register({ username, email: form.get("email"), password });
      }
      await api.login({ username, password });
      const profile = await api.getProfile();
      await onAuthenticated(profile);
      setNotice(`Signed in as ${profile.username}.`);
      onClose();
    } catch (err) {
      setFormError(err.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div
      className="fixed inset-0 z-50 grid place-items-center bg-black/50 p-4"
      onMouseDown={(e) => e.target === e.currentTarget && onClose()}
    >
      <section
        role="dialog"
        aria-modal="true"
        aria-labelledby="auth-modal-title"
        className="w-full max-w-md rounded-lg bg-white p-6 shadow-xl"
      >
        <div className="mb-5 flex items-center justify-between border-b border-neutral-200 pb-3">
          <h2 id="auth-modal-title" className="text-lg font-bold text-neutral-900">
            {mode === "login" ? "Sign in to your account" : "Create an account"}
          </h2>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close sign in"
            className="rounded p-1 text-neutral-500 hover:bg-neutral-100"
          >
            ✕
          </button>
        </div>

        {formError && (
          <div className="mb-4 rounded border border-rose-200 bg-rose-50 px-3 py-2 text-xs font-medium text-rose-700" role="alert">
            {formError}
          </div>
        )}

        <form className="space-y-3.5" onSubmit={submit}>
          <label className="field-label">
            Username
            <input className="field-input" name="username" autoComplete="username" required />
          </label>
          {mode === "register" && (
            <label className="field-label">
              Email
              <input className="field-input" type="email" name="email" autoComplete="email" required />
            </label>
          )}
          <label className="field-label">
            Password
            <input
              className="field-input"
              type="password"
              name="password"
              minLength="8"
              autoComplete={mode === "login" ? "current-password" : "new-password"}
              required
            />
          </label>
          <button className="btn-brand w-full !py-2.5" disabled={busy}>
            {busy ? "Please wait..." : mode === "login" ? "Sign in" : "Register"}
          </button>
        </form>

        <p className="mt-4 text-center text-xs text-neutral-600">
          {mode === "login" ? "Don't have an account?" : "Already registered?"}{" "}
          <button
            type="button"
            className="font-semibold text-[#f84464] hover:underline"
            onClick={() => {
              setFormError("");
              setMode(mode === "login" ? "register" : "login");
            }}
          >
            {mode === "login" ? "Create account" : "Sign in"}
          </button>
        </p>
      </section>
    </div>
  );
}

function toLocalDatetimeInputValue(isoString) {
  if (!isoString) return "";
  const date = new Date(isoString);
  if (Number.isNaN(date.getTime())) return "";
  const pad = (n) => String(n).padStart(2, "0");
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}T${pad(date.getHours())}:${pad(date.getMinutes())}`;
}

export function EventEditorModal({ event, onSave, onClose }) {
  const [busy, setBusy] = useState(false);
  const [formError, setFormError] = useState("");
  const initial = event
    ? {
        ...event,
        start_time: toLocalDatetimeInputValue(event.start_time),
      }
    : {
        title: "",
        description: "",
        event_code: "",
        venue: "",
        city: CITIES[0],
        category: "Shows",
        start_time: "",
        ticket_price: "",
        total_seats: 100,
        available_seats: 100,
      };

  async function submit(e) {
    e.preventDefault();
    setBusy(true);
    setFormError("");
    const data = new FormData(e.currentTarget);
    const parsedStart = new Date(data.get("start_time"));
    if (Number.isNaN(parsedStart.getTime())) {
      setFormError("Please enter a valid start date and time.");
      setBusy(false);
      return;
    }
    const payload = {
      title: data.get("title"),
      description: data.get("description"),
      event_code: data.get("event_code"),
      venue: data.get("venue"),
      city: data.get("city"),
      category: data.get("category"),
      start_time: parsedStart.toISOString(),
      ticket_price: data.get("ticket_price"),
      total_seats: Number(data.get("total_seats")),
      available_seats: Number(data.get("available_seats")),
    };
    try {
      await onSave(payload);
      onClose();
    } catch (err) {
      setFormError(err.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="fixed inset-0 z-40 grid place-items-center overflow-y-auto bg-black/50 p-4">
      <form
        onSubmit={submit}
        role="dialog"
        aria-modal="true"
        aria-label={event ? "Edit event" : "Add event"}
        className="my-6 w-full max-w-2xl rounded-lg bg-white p-6 shadow-xl"
      >
        <div className="mb-4 flex items-center justify-between border-b border-neutral-200 pb-3">
          <h2 className="text-lg font-bold text-neutral-900">
            {event ? "Edit Event" : "Add New Event"}
          </h2>
          <button type="button" onClick={onClose} aria-label="Close event editor" className="rounded p-1 text-neutral-500 hover:bg-neutral-100">
            ✕
          </button>
        </div>

        {formError && (
          <div className="mb-4 rounded border border-rose-200 bg-rose-50 px-3 py-2 text-xs font-medium text-rose-700" role="alert">
            {formError}
          </div>
        )}

        <div className="grid gap-3.5 sm:grid-cols-2">
          <label className="field-label sm:col-span-2">
            Title
            <input className="field-input" name="title" defaultValue={initial.title} required maxLength="200" />
          </label>
          <label className="field-label sm:col-span-2">
            Description
            <textarea className="field-input min-h-20" name="description" defaultValue={initial.description} required />
          </label>
          <label className="field-label">
            Event Code
            <input className="field-input" name="event_code" defaultValue={initial.event_code} required maxLength="50" />
          </label>
          <label className="field-label">
            Category
            <select className="field-input" name="category" defaultValue={initial.category || "Shows"}>
              {ADMIN_CATEGORIES.map((cat) => (
                <option key={cat} value={cat}>{cat}</option>
              ))}
            </select>
          </label>
          <label className="field-label">
            Venue
            <input className="field-input" name="venue" defaultValue={initial.venue} required maxLength="200" />
          </label>
          <label className="field-label">
            City
            <select className="field-input" name="city" defaultValue={initial.city || "Chandigarh"}>
              {CITIES.map((c) => (
                <option key={c} value={c}>{c}</option>
              ))}
            </select>
          </label>
          <label className="field-label">
            Start Date &amp; Time
            <input className="field-input" type="datetime-local" name="start_time" defaultValue={initial.start_time} required />
          </label>
          <label className="field-label">
            Ticket Price (INR)
            <input className="field-input" type="number" name="ticket_price" min="0" step="0.01" defaultValue={initial.ticket_price} required />
          </label>
          <label className="field-label">
            Total Seats
            <input className="field-input" type="number" name="total_seats" min="1" defaultValue={initial.total_seats} required />
          </label>
          <label className="field-label">
            Available Seats
            <input className="field-input" type="number" name="available_seats" min="0" defaultValue={initial.available_seats} required />
          </label>
        </div>

        <div className="mt-5 flex justify-end gap-2 border-t border-neutral-200 pt-4">
          <button type="button" className="btn-secondary" onClick={onClose}>
            Cancel
          </button>
          <button className="btn-brand" disabled={busy}>
            {busy ? "Saving..." : event ? "Update Event" : "Create Event"}
          </button>
        </div>
      </form>
    </div>
  );
}

export function AddSeatsModal({ event, onConfirm, onClose }) {
  const [seats, setSeats] = useState(25);
  const [busy, setBusy] = useState(false);
  const [formError, setFormError] = useState("");

  async function submit(e) {
    e.preventDefault();
    setBusy(true);
    setFormError("");
    try {
      await onConfirm(event.id, Number(seats));
      onClose();
    } catch (err) {
      setFormError(err.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="fixed inset-0 z-40 grid place-items-center bg-black/50 p-4">
      <form
        onSubmit={submit}
        role="dialog"
        aria-modal="true"
        aria-label={`Add seats for ${event.title}`}
        className="w-full max-w-sm rounded-lg bg-white p-6 shadow-xl"
      >
        <div className="mb-4 flex items-center justify-between border-b border-neutral-200 pb-3">
          <h2 className="text-base font-bold text-neutral-900">Add Seats</h2>
          <button type="button" onClick={onClose} aria-label="Close add seats" className="rounded p-1 text-neutral-500 hover:bg-neutral-100">
            ✕
          </button>
        </div>
        <p className="text-xs text-neutral-600">
          Event: <span className="font-semibold text-neutral-900">{event.title}</span> (currently{" "}
          {event.available_seats} / {event.total_seats} seats)
        </p>

        {formError && (
          <div className="mt-3 rounded border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-700" role="alert">
            {formError}
          </div>
        )}

        <label className="field-label mt-4">
          Seats to add
          <input
            type="number"
            min="1"
            step="1"
            value={seats}
            onChange={(e) => setSeats(e.target.value)}
            required
            className="field-input"
          />
        </label>

        <div className="mt-5 flex justify-end gap-2">
          <button type="button" className="btn-secondary" onClick={onClose}>
            Cancel
          </button>
          <button className="btn-brand" disabled={busy}>
            {busy ? "Adding..." : "Add Seats"}
          </button>
        </div>
      </form>
    </div>
  );
}
