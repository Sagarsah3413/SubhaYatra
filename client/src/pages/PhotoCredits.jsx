import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import Header from '../components/header/Header';
import Footer from '../components/footer/Footer';
import Seo from '../components/Seo';
import { API_URL } from '../config/api';
import imageService from '../services/imageService';

/**
 * Attribution for every Wikimedia Commons photo used on place pages.
 * Each photo's licence (CC BY, CC BY-SA, ...) requires author + licence credit.
 */
export default function PhotoCredits() {
  const [credits, setCredits] = useState(null);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    fetch(`${API_URL}/api/places/photo-credits`)
      .then((r) => (r.ok ? r.json() : Promise.reject(r.status)))
      .then((d) => setCredits(d.credits || []))
      .catch(() => setFailed(true));
  }, []);

  return (
    <div className="min-h-screen bg-[var(--page-bg)] text-navy-900 dark:text-white">
      <Seo title="Photo credits" description="Authors and licences of the photographs used on SubhaYatra place pages." />
      <Header />
      <main className="mx-auto max-w-4xl px-6 pb-24 pt-28 sm:pt-32">
        <h1 className="text-4xl font-semibold sm:text-5xl">Photo credits</h1>
        <p className="mt-3 max-w-2xl text-[17px] leading-relaxed text-surface-600 dark:text-slate-400">
          Many place photos come from Wikimedia Commons and are used under their free licences. Each one is listed here with its author and licence.
        </p>

        {failed && <p className="mt-10 text-[15px] text-crimson-600">The credits list could not be loaded. Refresh the page to try again.</p>}
        {!credits && !failed && <p className="mt-10 text-[15px] text-surface-500">Loading credits…</p>}

        {credits && (
          <ul className="mt-10 divide-y divide-surface-200 dark:divide-navy-800">
            {credits.map((c) => (
              <li key={c.place_id} className="flex items-center gap-4 py-4">
                <img src={imageService.resolveWebUrl(c.card_url)} alt="" loading="lazy" className="h-14 w-20 flex-shrink-0 rounded-lg object-cover" />
                <div className="min-w-0 text-[14px]">
                  <Link to={`/place/${c.place_id}`} className="font-medium capitalize hover:underline">{c.place_name}</Link>
                  <p className="truncate text-surface-600 dark:text-slate-400">
                    {c.author || 'Unknown author'},{' '}
                    {c.license_url ? <a href={c.license_url} target="_blank" rel="noopener noreferrer" className="hover:underline">{c.license}</a> : c.license}
                    {' · '}
                    <a href={c.source_page} target="_blank" rel="noopener noreferrer" className="hover:underline">Source</a>
                  </p>
                </div>
              </li>
            ))}
          </ul>
        )}
      </main>
      <Footer />
    </div>
  );
}
