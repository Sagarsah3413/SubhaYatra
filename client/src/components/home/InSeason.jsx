import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { API_URL } from "../../config/api";
import imageService from "../../services/imageService";
import { MONTH_NAMES, displayName } from "../../pages/explorer/explorerUtils";

/**
 * Home page, directly under the season hero. Replaces the three static place
 * shelves with one answer to the hero's question, driven by the same month:
 *
 *   1. "Good to go in {Month}": the best in-season place from five different
 *      provinces (one feature + four tiles), from /api/places/explore/highlights.
 *   2. "How do you want to get there?": four access types with live in-season
 *      counts, each a deep link into the Explorer with month + access set.
 *
 * Changing the month in the hero updates both. Old results stay on screen
 * (dimmed) while the next month loads, so the layout never jumps.
 */

const cache = new Map(); // month -> response, for the session

const MODES = [
  { access: "Road", title: "By road", text: "Drive or ride all the way there." },
  { access: "Road+Hike", title: "Road, then a short walk", text: "Drive in and finish on foot the same day." },
  { access: "Trek", title: "On a trek", text: "Several days on trails, often with permits." },
  { access: "Fly-in", title: "Fly in", text: "A mountain airstrip, then road or trail." },
];

function exploreLink(month, extra = {}) {
  return `/explore?${new URLSearchParams({ month: String(month), ...extra })}`;
}

function facts(p) {
  return [p.difficulty, p.access_type].filter(Boolean).join(" · ");
}

function PickTile({ pick, feature = false }) {
  const [failed, setFailed] = useState(false);
  const src = feature && pick.web_image?.url
    ? imageService.resolveWebUrl(pick.web_image.url)
    : imageService.getDestinationImageUrl(pick.image_path);

  return (
    <Link
      to={`/place/${pick.id}`}
      className={`tile group relative isolate flex overflow-hidden rounded-[22px] bg-navy-800 focus-visible:outline-offset-4 ${
        feature ? "col-span-2 aspect-[4/3] lg:row-span-2 lg:aspect-auto" : "aspect-[4/5] sm:aspect-[4/3]"
      }`}
    >
      {src && !failed ? (
        <img
          src={src}
          alt=""
          loading={feature ? "eager" : "lazy"}
          decoding="async"
          onError={() => setFailed(true)}
          className="tile-media absolute inset-0 -z-10 h-full w-full object-cover"
        />
      ) : (
        <div aria-hidden="true" className="absolute inset-0 -z-10 bg-gradient-to-br from-navy-700 to-navy-900" />
      )}
      {/* Scrim keeps text legible on any photo */}
      <div aria-hidden="true" className="absolute inset-0 -z-10 bg-gradient-to-t from-black/75 via-black/20 to-transparent" />

      <div className={`mt-auto w-full min-w-0 ${feature ? "p-5 sm:p-8" : "p-4 sm:p-5"}`}>
        <p className="text-[13px] font-medium text-white/80">{pick.province}</p>
        <h3 className={`mt-0.5 font-semibold leading-tight text-white ${feature ? "text-[26px] sm:text-[34px]" : "text-[16px] sm:text-[19px]"}`}>
          {displayName(pick.name)}
        </h3>
        {feature && pick.description && (
          <p className="mt-2 line-clamp-2 max-w-xl text-[15px] leading-relaxed text-white/85">{pick.description}</p>
        )}
        {facts(pick) && <p className="mt-1.5 text-[12px] text-white/75 sm:mt-2 sm:text-[13px]">{facts(pick)}</p>}
      </div>
    </Link>
  );
}

function SkeletonGrid() {
  return (
    <div aria-hidden="true" className="grid grid-cols-2 gap-3 sm:gap-4 lg:grid-cols-4 lg:grid-rows-2">
      <div className="col-span-2 aspect-[4/3] animate-pulse rounded-[22px] bg-surface-200 lg:row-span-2 lg:aspect-auto dark:bg-navy-800" />
      {[0, 1, 2, 3].map((i) => (
        <div key={i} className="aspect-[4/5] sm:aspect-[4/3] animate-pulse rounded-[22px] bg-surface-200 dark:bg-navy-800" />
      ))}
    </div>
  );
}

export default function InSeason({ month }) {
  const [data, setData] = useState(() => cache.get(month) || null);
  const [status, setStatus] = useState(cache.has(month) ? "ready" : "loading");
  const monthName = MONTH_NAMES[month - 1];

  useEffect(() => {
    if (cache.has(month)) {
      setData(cache.get(month));
      setStatus("ready");
      return undefined;
    }
    const ctrl = new AbortController();
    setStatus("loading");
    fetch(`${API_URL}/api/places/explore/highlights?month=${month}`, { signal: ctrl.signal })
      .then((r) => (r.ok ? r.json() : Promise.reject(new Error(String(r.status)))))
      .then((d) => {
        cache.set(month, d);
        setData(d);
        setStatus("ready");
      })
      .catch((err) => {
        if (err.name !== "AbortError") setStatus("error");
      });
    return () => ctrl.abort();
  }, [month]);

  // Only show data that belongs to the selected month, or the previous month's while loading.
  const showing = data && (data.month === month || status === "loading") ? data : null;
  const stale = showing && showing.month !== month;

  return (
    <>
      <section aria-labelledby="in-season-heading" className="mx-auto max-w-6xl px-5 pt-16 sm:px-6 sm:pt-20">
        <div className="flex flex-wrap items-end justify-between gap-x-6 gap-y-3">
          <div>
            <h2 id="in-season-heading" className="text-3xl font-semibold tracking-tight sm:text-[40px]">
              Good to go in {monthName}
            </h2>
            <p className="mt-2 max-w-xl text-[17px] text-surface-600 dark:text-slate-400">
              Places at their best this month, each from a different province.
            </p>
          </div>
          {showing?.total > 0 && !stale && (
            <Link
              to={exploreLink(month)}
              className="rounded-full bg-surface-200/70 px-4 py-2 text-[15px] font-medium text-navy-900 transition-colors hover:bg-surface-300 dark:bg-navy-800 dark:text-white dark:hover:bg-navy-700"
            >
              See all {showing.total.toLocaleString()} places
            </Link>
          )}
        </div>

        <div className="mt-8" aria-live="polite" aria-busy={status === "loading"}>
          {status === "error" && !showing ? (
            <p className="rounded-[22px] bg-surface-100 p-6 text-[15px] text-surface-600 dark:bg-navy-800 dark:text-slate-400">
              Suggestions aren't available right now.{" "}
              <Link to={exploreLink(month)} className="font-medium text-navy-600 hover:underline dark:text-navy-300">
                Browse every place for {monthName}
              </Link>
              .
            </p>
          ) : !showing ? (
            <SkeletonGrid />
          ) : showing.picks.length === 0 ? (
            <p className="rounded-[22px] bg-surface-100 p-6 text-[15px] text-surface-600 dark:bg-navy-800 dark:text-slate-400">
              No places are listed as in season for {monthName} yet.{" "}
              <Link to="/explore" className="font-medium text-navy-600 hover:underline dark:text-navy-300">
                Browse all places
              </Link>
              .
            </p>
          ) : (
            <div
              className={`grid grid-cols-2 gap-3 transition-opacity duration-300 sm:gap-4 lg:grid-cols-4 lg:grid-rows-2 ${stale ? "opacity-50" : ""}`}
            >
              {showing.picks.map((pick, i) => (
                <PickTile key={pick.id} pick={pick} feature={i === 0} />
              ))}
            </div>
          )}
        </div>
      </section>

      <section aria-labelledby="modes-heading" className="mx-auto max-w-6xl px-5 pt-16 sm:px-6 sm:pt-20">
        <h2 id="modes-heading" className="text-2xl font-semibold tracking-tight sm:text-[28px]">
          How do you want to get there?
        </h2>
        <ul className="mt-6 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          {MODES.map((m) => {
            const n = showing && !stale ? showing.access_counts?.[m.access] : null;
            return (
              <li key={m.access}>
                <Link
                  to={exploreLink(month, { access: m.access })}
                  className="flex h-full flex-col rounded-[22px] bg-surface-100 p-5 transition-colors duration-200 hover:bg-surface-200 dark:bg-navy-800 dark:hover:bg-navy-700"
                >
                  <span className="text-[17px] font-semibold text-navy-900 dark:text-white">{m.title}</span>
                  <span className="mt-1 text-[14px] leading-snug text-surface-600 dark:text-slate-400">{m.text}</span>
                  <span className="mt-4 text-[14px] font-medium tabular-nums text-navy-600 dark:text-navy-300">
                    {n == null ? " " : n === 0 ? `None in ${monthName}` : `${n.toLocaleString()} in ${monthName}`}
                  </span>
                </Link>
              </li>
            );
          })}
        </ul>
      </section>
    </>
  );
}
