import { useEffect, useState } from "react";

const SLIDES = [
  {
    id: "theatre-cred",
    badge: "Now in Theatres",
    title: "MR. & MRS. GREY",
    subtitle: "The perfect couple, the perfect lie! Find out what it is in theaters.",
    promoCode: "CRED100",
    promoCopy: "Pay via UPI or Card · Get assured Cashback up to ₹100* (Code: CRED100)",
    ctaLabel: "Explore Movies",
    targetCategory: "Movies",
    bgClass: "from-[#0a0a0c] via-[#1c0f13] to-[#111318]",
    accentClass: "text-rose-400",
  },
  {
    id: "weekend-shows",
    badge: "Live On Stage",
    title: "WEEKEND SHOWS & CONCERTS",
    subtitle: "Stand-up specials, acoustic tours, and arena nights across 5 cities.",
    promoCode: "MOVIES20",
    promoCopy: "Use code MOVIES20 for 20% off up to ₹150 on weekend bookings.",
    ctaLabel: "Browse Shows",
    targetCategory: "Shows",
    bgClass: "from-[#0d131f] via-[#162032] to-[#0f172a]",
    accentClass: "text-amber-300",
  },
  {
    id: "plays-sports",
    badge: "Stadiums & Auditoriums",
    title: "PLAYS & CHAMPIONSHIP SPORTS",
    subtitle: "Book confirmed seats in Ahmedabad, Pune, Chandigarh, Delhi & Mumbai.",
    promoCode: "STAGE150",
    promoCopy: "Flat ₹150 off on orders ₹800+ with promo code STAGE150.",
    ctaLabel: "View Plays",
    targetCategory: "Plays",
    bgClass: "from-[#141115] via-[#261419] to-[#121318]",
    accentClass: "text-emerald-300",
  },
];

export function HeroCarousel({ onSelectCategory, onOpenOffers }) {
  const [activeIndex, setActiveIndex] = useState(0);
  const [paused, setPaused] = useState(false);

  useEffect(() => {
    if (paused) return undefined;
    const timer = setInterval(() => {
      setActiveIndex((prev) => (prev + 1) % SLIDES.length);
    }, 4500);
    return () => clearInterval(timer);
  }, [paused]);

  function prevSlide() {
    setActiveIndex((prev) => (prev - 1 + SLIDES.length) % SLIDES.length);
  }

  function nextSlide() {
    setActiveIndex((prev) => (prev + 1) % SLIDES.length);
  }

  return (
    <section
      role="region"
      aria-label="Featured promotions"
      data-active-slide={activeIndex}
      className="bg-[#ebebeb] py-3"
      onMouseEnter={() => setPaused(true)}
      onMouseLeave={() => setPaused(false)}
    >
      <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
        <div className="relative overflow-hidden rounded-lg bg-[#0d0e12] shadow-sm">
          <div
            className="flex transition-transform duration-500 ease-out"
            style={{ transform: `translateX(-${activeIndex * 100}%)` }}
          >
            {SLIDES.map((slide) => (
              <div
                key={slide.id}
                className={`relative flex min-h-[210px] w-full shrink-0 flex-col justify-between bg-gradient-to-r ${slide.bgClass} px-12 py-7 text-white sm:min-h-[250px] sm:flex-row sm:items-center sm:px-16`}
              >
                <div className="max-w-xl">
                  <span className="inline-block rounded bg-white/10 px-2.5 py-0.5 text-[11px] font-semibold uppercase tracking-wider text-neutral-200">
                    {slide.badge}
                  </span>
                  <h2 className="mt-2.5 text-2xl font-extrabold tracking-tight sm:text-4xl">
                    {slide.title}
                  </h2>
                  <p className="mt-2 text-sm text-neutral-300 sm:text-base">
                    {slide.subtitle}
                  </p>
                  <div className="mt-4 flex flex-wrap items-center gap-3">
                    <button
                      type="button"
                      onClick={() => onSelectCategory(slide.targetCategory)}
                      className="rounded bg-[#f84464] px-4 py-1.5 text-xs font-semibold text-white transition hover:bg-[#e03554]"
                    >
                      {slide.ctaLabel}
                    </button>
                    <button
                      type="button"
                      onClick={onOpenOffers}
                      className="rounded border border-white/25 px-3.5 py-1.5 text-xs font-medium text-neutral-100 transition hover:bg-white/10"
                    >
                      See Offers
                    </button>
                  </div>
                </div>

                <div className="mt-4 border-t border-white/15 pt-3 sm:mt-0 sm:max-w-xs sm:border-l sm:border-t-0 sm:pl-6 sm:pt-0">
                  <p className="text-[11px] font-semibold uppercase tracking-wider text-neutral-400">
                    Partner Offer
                  </p>
                  <p className={`mt-1 text-base font-bold ${slide.accentClass}`}>
                    Code: {slide.promoCode}
                  </p>
                  <p className="mt-1 text-xs leading-relaxed text-neutral-300">
                    {slide.promoCopy}
                  </p>
                </div>
              </div>
            ))}
          </div>

          <button
            type="button"
            onClick={prevSlide}
            aria-label="Previous slide"
            className="absolute left-0 top-1/2 grid h-11 w-9 -translate-y-1/2 place-items-center rounded-r-md bg-black/55 text-white transition hover:bg-black/80"
          >
            <svg className="h-5 w-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2">
              <path d="m15 18-6-6 6-6" />
            </svg>
          </button>

          <button
            type="button"
            onClick={nextSlide}
            aria-label="Next slide"
            className="absolute right-0 top-1/2 grid h-11 w-9 -translate-y-1/2 place-items-center rounded-l-md bg-black/55 text-white transition hover:bg-black/80"
          >
            <svg className="h-5 w-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2">
              <path d="m9 18 6-6-6-6" />
            </svg>
          </button>

          <div className="absolute bottom-3 left-1/2 flex -translate-x-1/2 items-center gap-2">
            {SLIDES.map((slide, idx) => (
              <button
                key={slide.id}
                type="button"
                aria-label={`Go to slide ${idx + 1}`}
                onClick={() => setActiveIndex(idx)}
                className={`h-2 rounded-full transition-all ${
                  idx === activeIndex ? "w-5 bg-white" : "w-2 bg-white/45 hover:bg-white/75"
                }`}
              />
            ))}
          </div>
        </div>
      </div>
    </section>
  );
}
