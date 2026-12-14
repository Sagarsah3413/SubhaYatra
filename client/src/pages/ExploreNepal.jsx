import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Header } from '../components/header/Header';
import Footer from '../components/footer/Footer';
import Seo from '../components/Seo';
import { API_URL } from '../config/api';
import imageService from '../services/imageService';
import { MONTH_NAMES, displayName } from './explorer/explorerUtils';

/**
 * Province guide. Answers "which part of Nepal, and when?" with live data:
 * per province, how many places SubhaYatra lists, how many are in season each
 * month, how they are reached, and the best-known places, each linking into
 * the place page or a province-filtered Explorer.
 *
 * Data: GET /api/places/explore/provinces (derived facets, same source as the
 * Explorer). Only the capital and the one-line summary are written here.
 */

const PROVINCE_COPY = {
  Koshi: { capital: 'Biratnagar', summary: 'The far east: Everest and Kanchenjunga, Sherpa villages and the Ilam tea hills.' },
  Madhesh: { capital: 'Janakpur', summary: 'Flat, warm Terai with temple towns and Mithila art, centred on Janakpur.' },
  Bagmati: { capital: 'Hetauda', summary: 'The Kathmandu Valley’s heritage sites, nearby hill viewpoints and Chitwan National Park.' },
  Gandaki: { capital: 'Pokhara', summary: 'Pokhara’s lakes, the Annapurna treks and the high desert of Mustang.' },
  Lumbini: { capital: 'Deukhuri', summary: 'The Buddha’s birthplace, Bardiya’s jungle and the old hill town of Tansen.' },
  Karnali: { capital: 'Birendranagar', summary: 'Remote and high: Rara Lake, Shey Phoksundo and the Dolpo trails.' },
  Sudurpashchim: { capital: 'Godawari', summary: 'The far west: Khaptad’s grasslands, Shuklaphanta and quiet hill towns.' },
};

const ACCESS_LABELS = { Road: 'road', 'Road+Hike': 'road then a walk', Trek: 'trek', 'Fly-in': 'flight' };

function exploreLink(params) {
  return `/explore?${new URLSearchParams(params)}`;
}

/** 12 bars, one per month: the share of the province's places in season. */
function SeasonStrip({ counts, total, currentMonth, province }) {
  const max = Math.max(1, total);
  return (
    <figure className="mt-5">
      <figcaption className="text-[13px] font-medium text-surface-600 dark:text-slate-400">Places in season, by month</figcaption>
      <div
        className="mt-2 grid grid-cols-12 items-end gap-[2px]"
        role="img"
        aria-label={`${province}: ${counts.map((n, i) => `${MONTH_NAMES[i]} ${n}`).join(', ')} of ${total} places in season`}
      >
        {counts.map((n, i) => (
          <div key={i} className="flex h-12 items-end" title={`${MONTH_NAMES[i]}: ${n} of ${total} places in season`}>
            <div
              className={`w-full rounded-t-[4px] ${i + 1 === currentMonth ? 'bg-amber-500' : 'bg-navy-500 dark:bg-navy-300'}`}
              style={{ height: `${Math.max(n > 0 ? 8 : 2, (n / max) * 100)}%`, opacity: n > 0 ? 1 : 0.25 }}
            />
          </div>
        ))}
        {MONTH_NAMES.map((m, i) => (
          <span
            key={m}
            aria-hidden="true"
            className={`text-center text-[11px] ${i + 1 === currentMonth ? 'font-semibold text-navy-900 dark:text-white' : 'text-surface-500 dark:text-slate-500'}`}
          >
            {m[0]}
          </span>
        ))}
      </div>
    </figure>
  );
}

function PlaceTile({ place }) {
  const [failed, setFailed] = useState(false);
  const src = imageService.getDestinationImageUrl(place.image_path);
  const facts = [place.difficulty, place.access_type].filter(Boolean).join(' · ');
  return (
    <Link
      to={`/place/${place.id}`}
      className="tile group relative isolate flex aspect-[4/3] overflow-hidden rounded-[18px] bg-navy-800 focus-visible:outline-offset-4"
    >
      {src && !failed ? (
        <img
          src={src}
          alt=""
          loading="lazy"
          decoding="async"
          onError={() => setFailed(true)}
          className="tile-media absolute inset-0 -z-10 h-full w-full object-cover"
        />
      ) : (
        <div aria-hidden="true" className="absolute inset-0 -z-10 bg-gradient-to-br from-navy-700 to-navy-900" />
      )}
      <div aria-hidden="true" className="absolute inset-0 -z-10 bg-gradient-to-t from-black/75 via-black/15 to-transparent" />
      <div className="mt-auto w-full min-w-0 p-3 sm:p-4">
        <h4 className="truncate text-[15px] font-semibold leading-tight text-white sm:text-[16px]">{displayName(place.name)}</h4>
        {facts && <p className="mt-0.5 text-[12px] text-white/75">{facts}</p>}
      </div>
    </Link>
  );
}

function ProvinceSection({ data, month }) {
  const copy = PROVINCE_COPY[data.province] || {};
  const inSeason = data.month_counts[month - 1];
  const monthName = MONTH_NAMES[month - 1];
  const access = Object.entries(data.access_counts)
    .filter(([, n]) => n > 0)
    .sort((a, b) => b[1] - a[1])
    .map(([a, n]) => `${n} by ${ACCESS_LABELS[a] || a}`)
    .join(', ');

  return (
    <section
      id={data.province.toLowerCase()}
      aria-labelledby={`${data.province}-h`}
      className="scroll-mt-36 border-t border-surface-200 py-12 dark:border-navy-800 sm:py-16"
    >
      <div className="grid grid-cols-1 gap-8 lg:grid-cols-[minmax(0,5fr)_minmax(0,7fr)] lg:gap-12">
        <div className="min-w-0">
          <h3 id={`${data.province}-h`} className="text-2xl font-semibold tracking-tight text-navy-900 dark:text-white sm:text-3xl">
            {data.province} Province
          </h3>
          {copy.capital && <p className="mt-1 text-[14px] text-surface-500 dark:text-slate-500">Capital: {copy.capital}</p>}
          {copy.summary && <p className="mt-3 text-[16px] leading-relaxed text-surface-700 dark:text-slate-300">{copy.summary}</p>}

          <dl className="mt-6 grid grid-cols-2 gap-4">
            <div>
              <dt className="text-[13px] text-surface-600 dark:text-slate-400">Places listed</dt>
              <dd className="text-2xl font-semibold text-navy-900 dark:text-white">{data.total}</dd>
            </div>
            <div>
              <dt className="text-[13px] text-surface-600 dark:text-slate-400">Good in {monthName}</dt>
              <dd className="text-2xl font-semibold text-navy-900 dark:text-white">{inSeason}</dd>
            </div>
          </dl>

          <SeasonStrip counts={data.month_counts} total={data.total} currentMonth={month} province={data.province} />
          {access && <p className="mt-4 text-[14px] leading-relaxed text-surface-600 dark:text-slate-400">Getting there: {access}.</p>}

          <div className="mt-6 flex flex-wrap gap-3">
            {inSeason > 0 && (
              <Link
                to={exploreLink({ province: data.province, month: String(month) })}
                className="inline-flex min-h-11 items-center rounded-full bg-navy-600 px-5 text-[15px] font-medium text-white hover:bg-navy-700 dark:bg-white dark:text-navy-900 dark:hover:bg-surface-100"
              >
                See {inSeason} good in {monthName}
              </Link>
            )}
            <Link
              to={exploreLink({ province: data.province })}
              className="inline-flex min-h-11 items-center rounded-full border border-surface-300 px-5 text-[15px] font-medium text-navy-700 hover:bg-surface-100 dark:border-navy-700 dark:text-white dark:hover:bg-navy-800"
            >
              All {data.total} places
            </Link>
          </div>
        </div>

        {data.places.length > 0 && (
          <div className="grid min-w-0 grid-cols-2 gap-3 self-start sm:gap-4">
            {data.places.map((p) => <PlaceTile key={p.id} place={p} />)}
          </div>
        )}
      </div>
    </section>
  );
}

export default function ExploreNepal() {
  const [month, setMonth] = useState(() => new Date().getMonth() + 1);
  const [provinces, setProvinces] = useState(null);
  const [status, setStatus] = useState('loading');

  useEffect(() => {
    const ctrl = new AbortController();
    fetch(`${API_URL}/api/places/explore/provinces`, { signal: ctrl.signal })
      .then((r) => (r.ok ? r.json() : Promise.reject(new Error(String(r.status)))))
      .then((d) => {
        setProvinces(d.provinces);
        setStatus('ready');
      })
      .catch((err) => {
        if (err.name !== 'AbortError') setStatus('error');
      });
    return () => ctrl.abort();
  }, []);

  return (
    <div className="min-h-screen bg-surface-50 text-gray-900 dark:bg-navy-900 dark:text-white">
      <Seo
        title="Nepal province guide"
        description="Nepal's seven provinces: how many places each has, when they are in season, how you get there and the places worth the trip."
      />
      <Header />

      <main className="mx-auto max-w-6xl px-5 pb-20 pt-28 sm:px-6 sm:pt-32">
        <h1 className="text-4xl font-semibold text-navy-900 dark:text-white sm:text-5xl">Nepal, province by province</h1>
        <p className="mt-3 max-w-2xl text-[17px] leading-relaxed text-surface-600 dark:text-slate-400">
          Seven provinces, three landscapes: Himalaya in the north, green hills in the middle, the Terai plains in the south. See when each one is at its best and which places are worth the trip.
        </p>
        <dl className="mt-10 grid max-w-3xl grid-cols-1 gap-6 sm:grid-cols-3">
          {[
            ['Himalaya', 'The high peaks, glaciers and trekking routes along the northern border.'],
            ['Hills', 'Terraced valleys, old towns and most of the cultural sites, Kathmandu included.'],
            ['Terai', 'Flat, warm lowlands with national parks, wetlands and the Lumbini pilgrimage.'],
          ].map(([name, text]) => (
            <div key={name} className="border-t border-surface-300 pt-4 dark:border-navy-700">
              <dt className="text-[15px] font-semibold text-navy-900 dark:text-white">{name}</dt>
              <dd className="mt-1 text-[14px] leading-relaxed text-surface-600 dark:text-slate-400">{text}</dd>
            </div>
          ))}
        </dl>

        {/* Sticky controls: travel month + jump links to each province */}
        <div className="sticky top-16 z-20 -mx-5 mt-12 border-b border-surface-200 bg-surface-50/85 px-5 py-3 backdrop-blur-xl dark:border-navy-800 dark:bg-navy-900/85 sm:-mx-6 sm:px-6">
          <div className="flex flex-wrap items-center gap-x-5 gap-y-2">
            <label className="flex shrink-0 items-center gap-2 text-[14px] font-medium text-navy-900 dark:text-white">
              Travelling in
              <select
                value={month}
                onChange={(e) => setMonth(Number(e.target.value))}
                className="min-h-10 rounded-full border border-surface-300 bg-white px-3 text-[14px] dark:border-navy-700 dark:bg-navy-800"
              >
                {MONTH_NAMES.map((m, i) => <option key={m} value={i + 1}>{m}</option>)}
              </select>
            </label>
            <nav aria-label="Jump to a province" className="-my-1 flex min-w-0 flex-1 gap-1 overflow-x-auto py-1">
              {Object.keys(PROVINCE_COPY).map((p) => (
                <a
                  key={p}
                  href={`#${p.toLowerCase()}`}
                  className="shrink-0 rounded-full px-3 py-2 text-[14px] text-surface-700 hover:bg-surface-200 dark:text-slate-300 dark:hover:bg-navy-800"
                >
                  {p}
                </a>
              ))}
            </nav>
          </div>
        </div>

        <h2 className="sr-only">The seven provinces</h2>
        {status === 'loading' && (
          <div aria-busy="true" className="mt-12 space-y-12">
            {[0, 1].map((i) => <div key={i} className="h-72 animate-pulse rounded-[22px] bg-surface-200 dark:bg-navy-800" />)}
          </div>
        )}
        {status === 'error' && (
          <p className="mt-12 text-[15px] text-surface-600 dark:text-slate-400">
            Province data could not be loaded. Check your connection and reload, or{' '}
            <Link to="/explore" className="font-medium text-navy-600 hover:underline dark:text-navy-300">browse all places</Link>.
          </p>
        )}
        {status === 'ready' && provinces.map((p) => <ProvinceSection key={p.province} data={p} month={month} />)}
      </main>

      <Footer />
    </div>
  );
}
