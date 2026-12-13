import { useCallback, useEffect, useRef, useState } from "react";
import { Link, useNavigate } from "react-router-dom";

/**
 * A horizontal, snap-scrolling shelf of destination tiles.
 *
 * The user drives it: swipe / trackpad / shift-wheel, or the round buttons on
 * desktop (page-sized smooth scroll). No auto-scroll — content holds still
 * until asked to move. Buttons dim at either end instead of disappearing so
 * the layout never shifts.
 */
export default function PlaceShelf({ id, title, intro, items, viewAllTo, viewAllLabel = "See all", region }) {
  const ref = useRef(null);
  const navigate = useNavigate();
  const [edge, setEdge] = useState({ start: true, end: false });

  const updateEdges = useCallback(() => {
    const el = ref.current;
    if (!el) return;
    setEdge({
      start: el.scrollLeft <= 4,
      end: el.scrollLeft + el.clientWidth >= el.scrollWidth - 4,
    });
  }, []);

  useEffect(() => {
    updateEdges();
    const el = ref.current;
    el?.addEventListener("scroll", updateEdges, { passive: true });
    window.addEventListener("resize", updateEdges);
    return () => {
      el?.removeEventListener("scroll", updateEdges);
      window.removeEventListener("resize", updateEdges);
    };
  }, [updateEdges]);

  const page = (dir) => {
    const el = ref.current;
    if (el) el.scrollBy({ left: dir * el.clientWidth * 0.85, behavior: "smooth" });
  };

  const plan = (item) =>
    navigate("/itinerary", {
      state: {
        preselectedDestination: {
          name: item.name,
          type: "Place",
          location: region,
          description: item.description,
        },
      },
    });

  const arrow = "flex h-9 w-9 items-center justify-center rounded-full bg-navy-900/[0.06] text-navy-900 hover:bg-navy-900/10 disabled:opacity-30 disabled:hover:bg-navy-900/[0.06] dark:bg-white/10 dark:text-white dark:hover:bg-white/15";

  return (
    <section aria-labelledby={`${id}-title`} className="py-14 md:py-20">
      <div className="mx-auto flex max-w-6xl items-end justify-between gap-6 px-4 sm:px-6">
        <div className="max-w-2xl">
          <h2 id={`${id}-title`} className="text-3xl font-semibold text-navy-900 md:text-[40px] dark:text-white">
            {title}
          </h2>
          {intro && (
            <p className="mt-3 text-[17px] leading-relaxed text-surface-600 dark:text-slate-400">{intro}</p>
          )}
        </div>
        <div className="hidden shrink-0 items-center gap-2 md:flex">
          <button type="button" className={arrow} onClick={() => page(-1)} disabled={edge.start} aria-label={`Scroll ${title} back`}>
            <svg viewBox="0 0 24 24" className="h-4 w-4" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d="M15 5l-7 7 7 7" /></svg>
          </button>
          <button type="button" className={arrow} onClick={() => page(1)} disabled={edge.end} aria-label={`Scroll ${title} forward`}>
            <svg viewBox="0 0 24 24" className="h-4 w-4" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d="M9 5l7 7-7 7" /></svg>
          </button>
        </div>
      </div>

      <ul
        ref={ref}
        className="shelf mt-8"
        style={{ "--shelf-inset": "max(1rem, calc((100vw - 72rem) / 2 + 1.5rem))", gridAutoColumns: "min(76vw, 18.5rem)" }}
      >
        {items.map((item) => (
          <li key={item.id ?? item.name} className="tile group">
            <Link to={viewAllTo} className="block rounded-[22px]">
              <div className="aspect-[4/3] overflow-hidden rounded-[22px] bg-surface-200 dark:bg-navy-800">
                <img
                  src={item.img}
                  alt={item.name}
                  loading="lazy"
                  decoding="async"
                  className="tile-media h-full w-full object-cover"
                />
              </div>
              <div className="px-1 pt-4">
                <p className="text-[13px] font-medium text-surface-600 dark:text-slate-400">{item.category}</p>
                <h3 className="mt-1 text-[19px] font-semibold text-navy-900 dark:text-white">{item.name}</h3>
                <p className="mt-1.5 line-clamp-2 text-[15px] leading-snug text-surface-600 dark:text-slate-400">
                  {item.description}
                </p>
              </div>
            </Link>
            <button
              type="button"
              onClick={() => plan(item)}
              className="mx-1 mt-3 inline-flex items-center gap-1.5 rounded-full text-[14px] font-medium text-navy-600 hover:text-navy-500 dark:text-navy-300 dark:hover:text-white"
            >
              <svg viewBox="0 0 24 24" className="h-4 w-4" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" aria-hidden="true"><path d="M12 5v14M5 12h14" /></svg>
              Add to a trip
            </button>
          </li>
        ))}
      </ul>

      <div className="mx-auto mt-6 max-w-6xl px-4 sm:px-6">
        <Link
          to={viewAllTo}
          className="text-[15px] font-medium text-navy-600 hover:underline hover:underline-offset-4 dark:text-navy-300"
        >
          {viewAllLabel}
        </Link>
      </div>
    </section>
  );
}
