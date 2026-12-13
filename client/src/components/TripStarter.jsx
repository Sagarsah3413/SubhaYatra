import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { MONTH_NAMES } from "../pages/explorer/explorerUtils";
import { track } from "../services/analytics";

/**
 * Homepage planning entry point: "Where can I go in [month]?"
 *
 * The month is the one constraint the data can answer honestly today (season
 * windows per destination), so the question is asked in exactly those terms
 * and hands off to the Explorer pre-filtered. The month select sits inline in
 * the sentence and is the single visual accent.
 */
export default function TripStarter() {
  const navigate = useNavigate();
  const [month, setMonth] = useState(new Date().getMonth() + 1); // 1..12
  const monthName = MONTH_NAMES[month - 1];

  const handleSubmit = (e) => {
    e.preventDefault();
    track("trip_starter_submit", { month });
    navigate(`/explore?month=${month}`);
  };

  return (
    <section
      aria-labelledby="trip-starter-heading"
      className="mx-auto mb-12 w-full max-w-4xl px-4"
    >
      <form
        onSubmit={handleSubmit}
        className="rounded-2xl border border-surface-200 bg-white px-6 py-8 dark:border-navy-800 dark:bg-navy-900 md:px-10 md:py-10"
      >
        <h2
          id="trip-starter-heading"
          className="font-serif text-2xl leading-snug text-navy-900 dark:text-white md:text-4xl"
        >
          <label htmlFor="trip-starter-month">Where can I go in </label>
          <span className="relative inline-block">
            <select
              id="trip-starter-month"
              value={month}
              onChange={(e) => setMonth(Number(e.target.value))}
              className="cursor-pointer appearance-none border-b-2 border-amber-500 bg-transparent pr-7 font-serif text-amber-700 focus:outline-none focus-visible:border-amber-400 focus-visible:bg-amber-50 dark:text-amber-400 dark:focus-visible:bg-navy-800"
            >
              {MONTH_NAMES.map((name, i) => (
                <option key={name} value={i + 1} className="text-base text-navy-900">
                  {name}
                </option>
              ))}
            </select>
            <svg
              aria-hidden="true"
              viewBox="0 0 20 20"
              className="pointer-events-none absolute right-0 top-1/2 h-5 w-5 -translate-y-1/2 fill-current text-amber-600 dark:text-amber-400"
            >
              <path d="M5.5 7.5 10 12l4.5-4.5" stroke="currentColor" strokeWidth="2" fill="none" />
            </svg>
          </span>
          ?
        </h2>

        <p className="mt-3 max-w-xl text-sm leading-relaxed text-surface-600 dark:text-slate-400 md:text-base">
          See destinations that are in season in {monthName}, with difficulty and
          how to get there for each one.
        </p>

        <div className="mt-6 flex flex-col gap-3 sm:flex-row sm:items-center sm:gap-6">
          <button
            type="submit"
            className="inline-flex items-center justify-center rounded-lg bg-amber-500 px-6 py-3 text-sm font-semibold text-navy-950 transition-colors duration-150 hover:bg-amber-400 focus:outline-none focus-visible:ring-2 focus-visible:ring-amber-300 focus-visible:ring-offset-2 dark:focus-visible:ring-offset-navy-900"
          >
            Show places for {monthName}
          </button>
          <Link
            to="/itinerary"
            onClick={() => track("trip_starter_itinerary_click")}
            className="text-sm font-semibold text-navy-700 underline-offset-4 hover:underline focus:outline-none focus-visible:underline dark:text-slate-300"
          >
            Or build a day-by-day itinerary
          </Link>
        </div>
      </form>
    </section>
  );
}
