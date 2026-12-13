import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import imageService from '../../services/imageService';
import {
  humanizeSeason,
  accessConfidenceLabel,
  buildWhyMatches,
  titleCase,
} from './explorerUtils';

/**
 * One destination in the Explorer grid.
 *
 * Photo first, then the three facts a planner needs — season, difficulty,
 * access — and a factual "why this matches" line built from the active
 * filters. Confidence and approximate-location notes stay visible.
 * Navigates to /place/:id.
 */

const DIFFICULTY_DOTS = { Easy: 1, Moderate: 2, Hard: 3 };

// Dataset names are often lowercase; capitalise word starts, including after ( / -.
const displayName = (name = '') => name.replace(/(^|[\s(/-])(\p{Ll})/gu, (m, sep, ch) => sep + ch.toUpperCase());

function Fact({ label, children, className = '' }) {
  return (
    <div className={`min-w-0 ${className}`}>
      <dt className="text-[12px] text-surface-500 dark:text-slate-500">{label}</dt>
      <dd className="mt-0.5 truncate text-[14px] font-medium text-navy-900 dark:text-slate-100">{children}</dd>
    </div>
  );
}

export default function DestinationCard({ dest, filters }) {
  const navigate = useNavigate();
  const [imgFailed, setImgFailed] = useState(false);

  const imageUrl = imageService.getDestinationImageUrl(dest.image_path);
  const season = humanizeSeason(dest.season_months);
  const confidence = accessConfidenceLabel(dest.access_confidence);
  const why = buildWhyMatches(dest, filters);
  const district = titleCase(dest.district);
  const dots = DIFFICULTY_DOTS[dest.difficulty] || 0;

  const goToDetail = () => navigate(`/place/${dest.id}`);
  const onKeyDown = (e) => {
    if (e.key === 'Enter' || e.key === ' ') {
      e.preventDefault();
      goToDetail();
    }
  };

  return (
    <article
      role="link"
      tabIndex={0}
      onClick={goToDetail}
      onKeyDown={onKeyDown}
      aria-label={`View details for ${dest.name}`}
      className="tile group flex cursor-pointer flex-col rounded-[22px] focus-visible:outline-offset-4"
    >
      <div className="relative aspect-[4/3] overflow-hidden rounded-[22px] bg-surface-200 dark:bg-navy-800">
        {imageUrl && !imgFailed ? (
          <img
            src={imageUrl}
            alt={dest.name}
            loading="lazy"
            decoding="async"
            onError={() => setImgFailed(true)}
            className="tile-media h-full w-full object-cover"
          />
        ) : (
          <div className="flex h-full w-full items-center justify-center">
            <svg viewBox="0 0 28 20" className="h-8 w-12 text-surface-400 dark:text-navy-700" aria-hidden="true">
              <path d="M1 18 L8 7 L11.5 11.5 L16 3 L21 11 L23.5 8.5 L27 18" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinejoin="round" strokeLinecap="round" />
            </svg>
            <span className="sr-only">No photo available</span>
          </div>
        )}

        {dest.permit_hint && (
          <span className="material-sheet absolute left-3 top-3 rounded-full px-2.5 py-1 text-[12px] font-medium text-navy-900 dark:text-white">
            Permit likely
          </span>
        )}
      </div>

      <div className="flex flex-1 flex-col px-1 pt-4">
        <p className="text-[13px] text-surface-600 dark:text-slate-400">
          {dest.province}
          {district ? `, ${district}` : ''}
        </p>
        <h3 className="mt-0.5 text-[19px] font-semibold leading-snug text-navy-900 dark:text-white">{displayName(dest.name)}</h3>

        <dl className="mt-3 grid grid-cols-2 gap-x-3 gap-y-2.5 rounded-2xl bg-surface-100 px-4 py-3 dark:bg-navy-800/70">
          <Fact label="Best season" className="col-span-2">{season || 'Not listed'}</Fact>
          <Fact label="Difficulty">
            {dest.difficulty ? (
              <span className="inline-flex items-center gap-1.5">
                <span className="inline-flex gap-0.5" aria-hidden="true">
                  {[1, 2, 3].map((n) => (
                    <span
                      key={n}
                      className={`h-1.5 w-1.5 rounded-full ${n <= dots ? 'bg-navy-900 dark:bg-white' : 'bg-surface-300 dark:bg-navy-700'}`}
                    />
                  ))}
                </span>
                {dest.difficulty}
              </span>
            ) : (
              'Not listed'
            )}
          </Fact>
          <Fact label="Access">
            {dest.access_type || 'Not listed'}
            {confidence.tier === 'medium' && <span className="ml-1.5 font-normal text-surface-500 dark:text-slate-500">(inferred)</span>}
          </Fact>
        </dl>

        {(confidence.note && confidence.tier === 'low') || (dest.coord_status && dest.coord_status !== 'verified') ? (
          <p className={`mt-2 text-[12px] ${confidence.tier === 'low' ? 'text-crimson-600 dark:text-crimson-400' : 'text-surface-500 dark:text-slate-500'}`}>
            {confidence.note && confidence.tier === 'low' ? `Access ${confidence.note}. ` : ''}
            {dest.coord_status && dest.coord_status !== 'verified' ? 'Approximate location, not shown on map.' : ''}
          </p>
        ) : null}

        {dest.season_note && <p className="mt-2 text-[13px] text-surface-600 dark:text-slate-400">{dest.season_note}</p>}

        {why && <p className="mt-3 text-[14px] leading-snug text-navy-700 dark:text-slate-300">{why}</p>}
      </div>
    </article>
  );
}
