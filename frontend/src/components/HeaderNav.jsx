import { CATEGORIES, CITIES } from "../constants.js";

export function HeaderNav({
  search,
  onSearchChange,
  city,
  onCityChange,
  category,
  onCategoryChange,
  activeView,
  onViewChange,
  user,
  onOpenAuth,
  onLogout,
}) {
  return (
    <header className="sticky top-0 z-30 bg-white shadow-xs">
      {/* Primary Top Bar */}
      <div className="border-b border-neutral-200 bg-white">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-3 px-4 py-3 sm:px-6 lg:px-8">
          <div className="flex min-w-0 flex-1 items-center gap-4 sm:gap-6">
            <button
              type="button"
              onClick={() => {
                onCategoryChange("");
                onViewChange("events");
              }}
              className="flex shrink-0 items-center gap-1.5 text-left"
              aria-label="Home"
            >
              <span className="text-xl font-bold tracking-tight text-neutral-900">
                gather
              </span>
              <span className="inline-flex h-6 items-center rounded bg-[#f84464] px-1.5 text-[11px] font-bold uppercase tracking-wider text-white">
                tickets
              </span>
            </button>

            <label className="flex min-w-0 flex-1 max-w-xl items-center gap-2.5 rounded-md border border-neutral-300 bg-white px-3 py-2 text-sm focus-within:border-neutral-500">
              <svg
                className="h-4 w-4 shrink-0 text-neutral-400"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                strokeWidth="2"
                aria-hidden="true"
              >
                <circle cx="11" cy="11" r="7" />
                <path d="m20 20-4-4" />
              </svg>
              <input
                type="search"
                value={search}
                onChange={(e) => {
                  onSearchChange(e.target.value);
                  if (activeView !== "events") onViewChange("events");
                }}
                placeholder="Search for Shows, Movies, Plays, Sports and Venues"
                aria-label="Search events"
                className="w-full min-w-0 bg-transparent text-sm text-neutral-800 outline-none placeholder:text-neutral-400"
              />
            </label>
          </div>

          <div className="flex items-center gap-3">
            <div className="relative flex items-center">
              <select
                aria-label="Select location"
                value={city}
                onChange={(e) => {
                  onCityChange(e.target.value);
                  if (activeView !== "events") onViewChange("events");
                }}
                className="cursor-pointer appearance-none rounded-md border border-transparent bg-transparent py-1.5 pl-2 pr-6 text-sm font-medium text-neutral-700 outline-none hover:bg-neutral-100 focus:border-neutral-300"
              >
                <option value="">All Cities</option>
                {CITIES.map((cityName) => (
                  <option key={cityName} value={cityName}>
                    {cityName}
                  </option>
                ))}
              </select>
              <svg
                className="pointer-events-none absolute right-1.5 h-3.5 w-3.5 text-neutral-500"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                strokeWidth="2"
                aria-hidden="true"
              >
                <path d="m6 9 6 6 6-6" />
              </svg>
            </div>

            {user ? (
              <div className="flex items-center gap-2.5">
                <button
                  type="button"
                  onClick={() =>
                    onViewChange(activeView === "bookings" ? "events" : "bookings")
                  }
                  className={`rounded-md px-3 py-1.5 text-sm font-medium transition ${
                    activeView === "bookings"
                      ? "bg-neutral-900 text-white"
                      : "border border-neutral-300 bg-white text-neutral-700 hover:bg-neutral-50"
                  }`}
                >
                  My Bookings
                </button>
                <span className="hidden text-sm font-medium text-neutral-600 md:inline">
                  {user.username}
                </span>
                <button
                  type="button"
                  onClick={onLogout}
                  className="rounded-md border border-neutral-300 bg-white px-3 py-1.5 text-xs font-semibold text-neutral-700 hover:bg-neutral-50"
                >
                  Sign out
                </button>
              </div>
            ) : (
              <button
                type="button"
                onClick={onOpenAuth}
                className="rounded-md bg-[#f84464] px-4 py-1.5 text-xs font-semibold text-white transition hover:bg-[#e03554]"
              >
                Sign in
              </button>
            )}
          </div>
        </div>
      </div>

      {/* Secondary Navigation Bar */}
      <nav
        aria-label="Category and utility navigation"
        className="border-b border-neutral-200 bg-[#f5f5f5]"
      >
        <div className="mx-auto flex max-w-7xl items-center justify-between gap-4 px-4 py-2 sm:px-6 lg:px-8">
          <div
            data-testid="category-nav"
            className="flex flex-wrap items-center gap-5"
          >
            {CATEGORIES.map((item) => {
              const isSelected = activeView === "events" && category === item;
              return (
                <button
                  key={item}
                  type="button"
                  onClick={() => {
                    onCategoryChange(isSelected ? "" : item);
                    onViewChange("events");
                  }}
                  aria-pressed={isSelected}
                  className={`border-b-2 py-0.5 text-sm transition ${
                    isSelected
                      ? "border-[#f84464] font-semibold text-[#f84464]"
                      : "border-transparent font-normal text-neutral-700 hover:text-neutral-950"
                  }`}
                >
                  {item}
                </button>
              );
            })}
          </div>

          <div
            data-testid="utility-nav"
            className="flex items-center gap-5 text-xs sm:text-sm"
          >
            <button
              type="button"
              onClick={() => onViewChange("offers")}
              className={`border-b-2 py-0.5 transition ${
                activeView === "offers"
                  ? "border-[#f84464] font-semibold text-[#f84464]"
                  : "border-transparent text-neutral-600 hover:text-neutral-950"
              }`}
            >
              Offers
            </button>
            <button
              type="button"
              onClick={() => onViewChange("gift-cards")}
              className={`border-b-2 py-0.5 transition ${
                activeView === "gift-cards"
                  ? "border-[#f84464] font-semibold text-[#f84464]"
                  : "border-transparent text-neutral-600 hover:text-neutral-950"
              }`}
            >
              Gift Cards
            </button>
          </div>
        </div>
      </nav>
    </header>
  );
}
