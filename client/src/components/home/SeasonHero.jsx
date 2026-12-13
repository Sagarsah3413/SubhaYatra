import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useUser } from "@clerk/clerk-react";
import { MONTH_NAMES } from "../../pages/explorer/explorerUtils";
import { track } from "../../services/analytics";

/**
 * Homepage hero: "Where can I go in <month>?"
 *
 * The month is the one constraint the data answers honestly (each
 * destination's season window), so the question is the hero. The sky above
 * the ridge line takes on the season of the chosen month — pick July and the
 * monsoon rolls in, pick October and it clears — easing between palettes via
 * registered custom properties (see @property rules in index.css).
 */

const SEASONS = {
  winter: {
    name: "Winter",
    span: "December to February",
    note: "Cold, clear mornings. High passes can close; the lowland jungle parks are at their best.",
    sky: ["#152443", "#9FB6D3"], far: "#7C8FAE", mid: "#44536F", glow: "#E6EEF8", snow: 0.95,
  },
  spring: {
    name: "Spring",
    span: "March to May",
    note: "Warm days and rhododendron forests in bloom. The second trekking season.",
    sky: ["#23264F", "#E7998A"], far: "#8A7EA3", mid: "#4B4569", glow: "#FFC2A8", snow: 0.9,
  },
  monsoon: {
    name: "Monsoon",
    span: "June to August",
    note: "Green and wet; some roads close. Rain-shadow regions like Upper Mustang stay dry.",
    sky: ["#26343C", "#8EA39A"], far: "#6E817D", mid: "#3E4D4C", glow: "#C9D6CF", snow: 0.55,
  },
  autumn: {
    name: "Autumn",
    span: "September to November",
    note: "Clear skies after the monsoon and the main trekking season — book early.",
    sky: ["#0D2650", "#F0B867"], far: "#6F86AE", mid: "#3C4E72", glow: "#FFD58A", snow: 0.95,
  },
};

const seasonFor = (m) =>
  m === 12 || m <= 2 ? "winter" : m <= 5 ? "spring" : m <= 8 ? "monsoon" : "autumn";

function UserGreeting() {
  const { isSignedIn, user } = useUser();
  if (!isSignedIn) return null;
  const name = user?.firstName || user?.fullName;
  return (
    <p className="mb-4 text-[15px] font-medium text-white/75">
      {name ? `Welcome back, ${name}.` : "Welcome back."}
    </p>
  );
}

const clerkReady = Boolean(import.meta.env.VITE_CLERK_PUBLISHABLE_KEY);

/**
 * Controlled when the parent passes `month` + `onMonthChange` (the home page
 * shares the month with the in-season section below); otherwise self-contained.
 */
export default function SeasonHero({ month: controlledMonth, onMonthChange }) {
  const navigate = useNavigate();
  const [ownMonth, setOwnMonth] = useState(new Date().getMonth() + 1); // 1..12
  const month = controlledMonth ?? ownMonth;
  const setMonth = onMonthChange ?? setOwnMonth;
  const monthName = MONTH_NAMES[month - 1];
  const season = SEASONS[seasonFor(month)];

  const submit = (e) => {
    e.preventDefault();
    track("trip_starter_submit", { month });
    navigate(`/explore?month=${month}`);
  };

  return (
    <section
      aria-labelledby="hero-heading"
      className="season-sky relative isolate flex min-h-[min(92svh,860px)] flex-col overflow-hidden pt-14"
      style={{
        "--sky-top": season.sky[0],
        "--sky-bottom": season.sky[1],
        "--ridge-far": season.far,
        "--ridge-mid": season.mid,
        "--sky-glow": season.glow,
      }}
    >
      {/* Horizon glow */}
      <div
        aria-hidden="true"
        className="hero-media pointer-events-none absolute inset-x-0 bottom-[14%] mx-auto h-[50%] max-w-5xl rounded-full opacity-45 blur-3xl"
        style={{ background: "radial-gradient(closest-side, var(--sky-glow), transparent)" }}
      />

      {/* Copy */}
      <form onSubmit={submit} className="hero-copy relative z-10 mx-auto w-full max-w-6xl px-5 pt-[12vh] sm:px-6 md:pt-[16vh]">
        {clerkReady && <UserGreeting />}
        <h1
          id="hero-heading"
          className="max-w-4xl text-[clamp(2.6rem,6.6vw,5.6rem)] font-semibold leading-[1.02] tracking-[-0.035em] text-white"
        >
          <label htmlFor="hero-month">Where can I go in </label>
          {/* The visible word sizes itself to the month; the real <select>
              sits invisibly on top of it, so the control is native and
              accessible but never wider than the word. */}
          <span className="relative inline-flex items-baseline whitespace-nowrap border-b-[3px] border-amber-400 has-[:focus-visible]:border-white">
            <span aria-hidden="true">{monthName}</span>
            <svg aria-hidden="true" viewBox="0 0 20 20" className="ml-[0.12em] h-[0.4em] w-[0.4em] self-center text-amber-300">
              <path d="M4 7.5 10 13.5 16 7.5" fill="none" stroke="currentColor" strokeWidth="2.6" strokeLinecap="round" strokeLinejoin="round" />
            </svg>
            <select
              id="hero-month"
              value={month}
              onChange={(e) => setMonth(Number(e.target.value))}
              className="absolute inset-0 h-full w-full cursor-pointer appearance-none opacity-0"
            >
              {MONTH_NAMES.map((name, i) => (
                <option key={name} value={i + 1} className="bg-white text-base text-navy-900">
                  {name}
                </option>
              ))}
            </select>
          </span>
          ?
        </h1>

        <p className="mt-6 max-w-xl text-[19px] leading-relaxed text-white/85 md:text-[21px]">
          <span className="font-semibold text-white">{season.name}, {season.span}.</span>{" "}
          {season.note}
        </p>

        <div className="mt-9 flex flex-col items-start gap-4 sm:flex-row sm:items-center sm:gap-7">
          <button
            type="submit"
            className="inline-flex h-12 items-center rounded-full bg-white px-7 text-[16px] font-semibold text-navy-950 shadow-lg hover:bg-white/90"
          >
            Show places for {monthName}
          </button>
          <Link
            to="/itinerary"
            onClick={() => track("trip_starter_itinerary_click")}
            className="text-[16px] font-medium text-white/90 underline-offset-4 hover:text-white hover:underline"
          >
            Plan a trip day by day
          </Link>
        </div>
      </form>

      {/* Ridge lines: far range, snow-capped main range, foothills that
          melt into the page background. */}
      <svg
        aria-hidden="true"
        viewBox="0 0 1440 400"
        preserveAspectRatio="xMidYMax slice"
        className="pointer-events-none absolute inset-x-0 bottom-0 h-[46%] w-full"
      >
        <path
          className="ridge"
          fill="var(--ridge-far)"
          fillOpacity="0.55"
          d="M0 260 L90 210 L160 235 L250 150 L330 205 L420 120 L500 190 L590 95 L680 170 L760 110 L850 185 L930 130 L1020 200 L1110 90 L1200 175 L1290 135 L1380 190 L1440 165 L1440 400 L0 400 Z"
        />
        <path
          className="ridge"
          fill="var(--ridge-mid)"
          d="M0 300 L120 250 L210 280 L330 175 L400 230 L470 200 L560 255 L700 140 L790 215 L860 190 L960 260 L1080 165 L1170 230 L1260 205 L1360 265 L1440 240 L1440 400 L0 400 Z"
        />
        <g fill="#F7F9FC" style={{ opacity: season.snow, transition: "opacity 900ms ease" }}>
          <path d="M330 175 L351 191.5 L342 189 L333 197 L322 192 L310 200 L294 206.5 Z" />
          <path d="M700 140 L727 162.5 L716 160 L705 170 L692 163 L680 171 L658 174.5 Z" />
          <path d="M1080 165 L1107 184.5 L1097 182 L1088 190 L1075 185 L1062 193 L1044 193.5 Z" />
        </g>
        <path
          fill="var(--page-bg)"
          d="M0 345 C160 320 280 330 420 345 C560 360 700 318 860 330 C1020 342 1180 312 1440 335 L1440 400 L0 400 Z"
        />
      </svg>
    </section>
  );
}
