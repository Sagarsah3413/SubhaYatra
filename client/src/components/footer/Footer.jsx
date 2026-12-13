import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { fetchWeatherData } from "../../services/weatherService";
import { fetchCurrencyData, getCurrencySymbol } from "../../services/currencyService";
import { API_URL } from "../../config/api";

/**
 * Site footer — quiet, grouped by task. A "today in Kathmandu" line shows
 * live weather and exchange rates only when the data is real; fallback
 * rates are labelled approximate, and fallback weather is never shown.
 */

const COLUMNS = [
  {
    title: "Plan",
    links: [
      { to: "/explore", label: "Explore by month" },
      { to: "/itinerary", label: "Plan a trip" },
      { to: "/recommendation", label: "Get suggestions" },
      { to: "/wishlist", label: "Saved places" },
    ],
  },
  {
    title: "Discover",
    links: [
      { to: "/provinces", label: "Province guide" },
      { to: "/all-famous-spots", label: "Famous spots" },
      { to: "/all-nature-places", label: "Nature and parks" },
      { to: "/all-places-detail", label: "Kathmandu Valley" },
    ],
  },
  {
    title: "Community",
    links: [
      { to: "/write-review", label: "Write a review" },
      { to: "/add-place", label: "Suggest a place" },
      { to: "/newsletter-archive", label: "Newsletter archive" },
    ],
  },
  {
    title: "Help",
    links: [
      { to: "/help", label: "Help centre" },
      { to: "/faq", label: "FAQ" },
      { to: "/contact", label: "Contact" },
      { to: "/about", label: "About SubhaYatra" },
    ],
  },
];

function TodayInNepal() {
  const [weather, setWeather] = useState(null);
  const [currency, setCurrency] = useState(null);

  useEffect(() => {
    let active = true;
    fetchWeatherData()
      .then((w) => active && setWeather(w))
      .catch(() => {});
    fetchCurrencyData()
      .then((c) => active && setCurrency(c))
      .catch(() => {});
    return () => {
      active = false;
    };
  }, []);

  const usd = currency?.rates?.USD ? (1 / Number(currency.rates.USD)).toFixed(0) : null;
  const eur = currency?.rates?.EUR ? (1 / Number(currency.rates.EUR)).toFixed(0) : null;
  const inr = currency?.rates?.INR ? Number(currency.rates.INR).toFixed(2) : null;

  if (!weather && !usd) return null;

  return (
    <p className="flex flex-wrap gap-x-6 gap-y-1 text-[13px] text-surface-600 dark:text-slate-400">
      {weather && (
        <span>
          Kathmandu now: <span className="text-navy-900 dark:text-white">{weather.temperature}°C, {weather.condition}</span>
        </span>
      )}
      {usd && (
        <span>
          {currency.isLive ? "Exchange" : "Approximate exchange"}:{" "}
          <span className="text-navy-900 dark:text-white">
            {getCurrencySymbol("USD")}1 = NPR {usd}
            {eur && <>, {getCurrencySymbol("EUR")}1 = NPR {eur}</>}
            {inr && <>, NPR 1 = {getCurrencySymbol("INR")}{inr}</>}
          </span>
        </span>
      )}
    </p>
  );
}

function Newsletter() {
  const [email, setEmail] = useState("");
  const [state, setState] = useState({ status: "idle", message: "" });

  const submit = async (e) => {
    e.preventDefault();
    if (!/^\S+@\S+\.\S+$/.test(email)) {
      setState({ status: "error", message: "Enter an email address like name@example.com." });
      return;
    }
    setState({ status: "sending", message: "" });
    try {
      const res = await fetch(`${API_URL}/api/users/subscribe`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email }),
      });
      if (!res.ok) {
        const body = await res.json().catch(() => ({}));
        throw new Error(body.error || "Subscription failed.");
      }
      setEmail("");
      setState({ status: "done", message: "Subscribed. The next issue will arrive in your inbox." });
    } catch (err) {
      setState({ status: "error", message: `${err.message} Check the address and try again.` });
    }
  };

  return (
    <form onSubmit={submit} className="max-w-md" noValidate>
      <h2 className="text-[15px] font-semibold text-navy-900 dark:text-white">Trip notes, once a month</h2>
      <p className="mt-1 text-[13px] leading-relaxed text-surface-600 dark:text-slate-400">
        Season updates, festival dates and new places. No spam; unsubscribe any time.
      </p>
      <div className="mt-4 flex gap-2">
        <label htmlFor="footer-email" className="sr-only">Email address</label>
        <input
          id="footer-email"
          type="email"
          autoComplete="email"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          placeholder="Email address"
          aria-invalid={state.status === "error"}
          aria-describedby="footer-email-status"
          className="h-10 min-w-0 flex-1 rounded-full border border-black/10 bg-white px-4 text-[14px] text-navy-900 placeholder:text-surface-500 focus:border-navy-500/50 focus:outline-none dark:border-white/10 dark:bg-navy-800 dark:text-white"
        />
        <button
          type="submit"
          disabled={state.status === "sending"}
          className="h-10 shrink-0 rounded-full bg-navy-900 px-5 text-[14px] font-medium text-white hover:bg-navy-800 disabled:opacity-60 dark:bg-white dark:text-navy-950"
        >
          {state.status === "sending" ? "Subscribing…" : "Subscribe"}
        </button>
      </div>
      <p
        id="footer-email-status"
        role="status"
        className={`mt-2 min-h-[1.25rem] text-[13px] ${
          state.status === "error" ? "text-crimson-500" : "text-success"
        }`}
      >
        {state.message}
      </p>
    </form>
  );
}

export default function Footer() {
  const { t } = useTranslation();
  const year = new Date().getFullYear();

  return (
    <footer className="border-t border-black/[0.06] bg-surface-100 text-navy-900 dark:border-white/[0.06] dark:bg-navy-900 dark:text-white">
      <div className="mx-auto max-w-6xl px-4 py-14 sm:px-6">
        <div className="grid gap-12 lg:grid-cols-[1.2fr_2fr]">
          <div>
            <p className="text-[17px] font-semibold tracking-[-0.02em]">SubhaYatra</p>
            <p className="mt-2 max-w-sm text-[14px] leading-relaxed text-surface-600 dark:text-slate-400">
              {t("footer.tagline", "Plan Nepal around the season you travel in — where to go, how hard it is, and how to get there.")}
            </p>
            <div className="mt-8">
              <Newsletter />
            </div>
          </div>

          <nav aria-label="Footer" className="grid grid-cols-2 gap-8 sm:grid-cols-4">
            {COLUMNS.map((col) => (
              <div key={col.title}>
                <h2 className="text-[13px] font-semibold text-navy-900 dark:text-white">{col.title}</h2>
                <ul className="mt-3 space-y-2.5">
                  {col.links.map((l) => (
                    <li key={l.to}>
                      <Link
                        to={l.to}
                        className="text-[13px] text-surface-600 hover:text-navy-900 hover:underline hover:underline-offset-4 dark:text-slate-400 dark:hover:text-white"
                      >
                        {l.label}
                      </Link>
                    </li>
                  ))}
                </ul>
              </div>
            ))}
          </nav>
        </div>

        <div className="mt-12 border-t border-black/[0.06] pt-6 dark:border-white/[0.08]">
          <TodayInNepal />
          <div className="mt-4 flex flex-col gap-3 text-[13px] text-surface-600 sm:flex-row sm:items-center sm:justify-between dark:text-slate-400">
            <p>© {year} SubhaYatra. Made in Nepal.</p>
            <div className="flex gap-5">
              <Link to="/privacy-policy" className="hover:text-navy-900 dark:hover:text-white">Privacy</Link>
              <Link to="/terms-of-service" className="hover:text-navy-900 dark:hover:text-white">Terms</Link>
              <Link to="/photo-credits" className="hover:text-navy-900 dark:hover:text-white">Photo credits</Link>
              <a href="/sitemap.xml" className="hover:text-navy-900 dark:hover:text-white">Site map</a>
            </div>
          </div>
        </div>
      </div>
    </footer>
  );
}
