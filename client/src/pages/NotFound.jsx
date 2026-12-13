import { Link } from "react-router-dom";
import { Header } from "../components/header/Header";
import Footer from "../components/footer/Footer";

/**
 * 404 page — shown for any unknown route so users never land on a blank screen.
 * Offers the two main jobs (explore, plan) plus home.
 */
export default function NotFound() {
  return (
    <div className="min-h-screen flex flex-col bg-surface-50 text-navy-900 dark:bg-navy-950 dark:text-white">
      <title>Page not found · SubhaYatra</title>
      <meta name="robots" content="noindex" />
      <Header />
      <main className="flex-1 flex items-center justify-center px-6 py-24">
        <div className="max-w-lg text-center">
          <p className="text-xs font-semibold uppercase tracking-[0.2em] text-amber-600 dark:text-amber-400">
            404
          </p>
          <h1 className="mt-4 text-3xl md:text-4xl font-semibold">
            This trail doesn&apos;t lead anywhere
          </h1>
          <p className="mt-4 text-base text-slate-600 dark:text-slate-300">
            The page you&apos;re looking for has moved or never existed. Pick up
            your journey from one of these instead.
          </p>
          <div className="mt-8 flex flex-col sm:flex-row gap-3 justify-center">
            <Link
              to="/explore"
              className="inline-flex items-center justify-center rounded-lg bg-amber-500 px-6 py-3 text-sm font-semibold text-navy-950 hover:bg-amber-400 focus:outline-none focus-visible:ring-2 focus-visible:ring-amber-300"
            >
              Explore destinations
            </Link>
            <Link
              to="/itinerary"
              className="inline-flex items-center justify-center rounded-lg border border-navy-900/20 dark:border-white/30 px-6 py-3 text-sm font-semibold hover:bg-navy-900/5 dark:hover:bg-white/10 focus:outline-none focus-visible:ring-2 focus-visible:ring-amber-300"
            >
              Plan a trip
            </Link>
            <Link
              to="/"
              className="inline-flex items-center justify-center px-6 py-3 text-sm font-semibold text-slate-600 dark:text-slate-300 hover:underline"
            >
              Home
            </Link>
          </div>
        </div>
      </main>
      <Footer />
    </div>
  );
}
