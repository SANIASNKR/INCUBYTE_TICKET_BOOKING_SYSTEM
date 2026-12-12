import { useState } from "react";
import { formatEventDate, formatINR } from "../constants.js";

const CATEGORY_TONES = {
  Movies: "bg-[#1a1c26]",
  Shows: "bg-[#221924]",
  Plays: "bg-[#2b171d]",
  Sports: "bg-[#14231e]",
};

export function EventCard({
  event,
  user,
  onBook,
  onSignIn,
  onEdit,
  onAddSeats,
  onDelete,
}) {
  const [quantity, setQuantity] = useState(1);
  const noSeats = event.available_seats < 1;
  const hasStarted = new Date(event.start_time) <= new Date();
  const bookDisabled = noSeats || hasStarted;
  const headerTone = CATEGORY_TONES[event.category] || "bg-[#1f242d]";

  return (
    <article className="flex flex-col overflow-hidden rounded-lg border border-neutral-200 bg-white shadow-xs transition hover:shadow-md">
      <div className={`relative flex h-36 flex-col justify-between p-4 text-white ${headerTone}`}>
        <div className="flex items-center justify-between gap-2 text-[11px] font-medium">
          <span className="rounded bg-white/15 px-2 py-0.5 text-neutral-100">
            {event.category || "Event"}
          </span>
          {event.city && (
            <span className="rounded bg-black/35 px-2 py-0.5 text-neutral-200">
              {event.city}
            </span>
          )}
        </div>
        <div className="flex items-end justify-between gap-3">
          <span className="font-mono text-xs text-neutral-300">{event.event_code}</span>
          <span className="text-lg font-bold text-white">{formatINR(event.ticket_price)}</span>
        </div>
      </div>

      <div className="flex flex-1 flex-col p-4">
        <p className="text-xs font-medium text-[#d63352]">{formatEventDate(event.start_time)}</p>
        <h3 className="mt-1.5 line-clamp-2 text-base font-bold text-neutral-900">
          {event.title}
        </h3>
        <p className="mt-1 text-xs font-medium text-neutral-600">
          {event.venue}
          {event.city ? `, ${event.city}` : ""}
        </p>
        <p className="mt-2 line-clamp-2 flex-1 text-xs leading-relaxed text-neutral-500">
          {event.description}
        </p>

        <div className="mt-4 flex items-center justify-between border-t border-neutral-100 pt-3 text-xs text-neutral-600">
          <span>
            {noSeats ? "Sold out" : `${event.available_seats} seats available`}
          </span>
          <span className="text-neutral-400">{event.total_seats} total</span>
        </div>

        {user?.is_staff ? (
          <div className="mt-3 grid grid-cols-3 gap-2">
            <button type="button" className="btn-secondary !px-2 !py-1.5 !text-xs" onClick={() => onEdit(event)}>
              Edit
            </button>
            <button type="button" className="btn-secondary !px-2 !py-1.5 !text-xs" onClick={() => onAddSeats(event)}>
              + Seats
            </button>
            <button type="button" className="btn-danger !px-2 !py-1.5 !text-xs" onClick={() => onDelete(event)}>
              Delete
            </button>
          </div>
        ) : (
          <div className="mt-3 flex items-center gap-2">
            {user && !bookDisabled && (
              <input
                type="number"
                min="1"
                max={event.available_seats}
                value={quantity}
                onChange={(e) =>
                  setQuantity(
                    Math.min(
                      event.available_seats,
                      Math.max(1, Number(e.target.value) || 1)
                    )
                  )
                }
                aria-label={`Ticket quantity for ${event.title}`}
                className="h-9 w-16 rounded-md border border-neutral-300 bg-white px-2 text-center text-sm font-semibold text-neutral-900 outline-none focus:border-[#f84464]"
              />
            )}
            <button
              type="button"
              disabled={bookDisabled}
              onClick={() => (user ? onBook(event, quantity) : onSignIn())}
              className="btn-brand flex-1 !py-2"
            >
              {noSeats
                ? "Sold Out"
                : hasStarted
                  ? "Event Started"
                  : user
                    ? "Book"
                    : "Sign in to Book"}
            </button>
          </div>
        )}
      </div>
    </article>
  );
}
