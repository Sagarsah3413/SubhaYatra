import { formatCheckedMonth, formatNprRange, sourceUrl } from '../utils/money';

/**
 * What a stay or a meal typically costs around this place. The dataset's
 * per-venue prices are placeholders, so venues never show their own price.
 *
 * @param {object} typical  `typical_prices` from GET /api/places/<id>
 * @param {'night'|'meal'} [per]
 * @param {'sm'|'md'} [size]
 */
export default function TypicalPrice({ typical, per = 'night', size = 'sm', className = '' }) {
  const text = size === 'md' ? 'text-[15px]' : 'text-[13px]';
  const range = per === 'meal' ? typical?.meal : typical?.stay_night;
  if (!range) {
    return <span className={`${text} text-surface-500 dark:text-slate-500 ${className}`}>Price not listed</span>;
  }
  const checked = formatCheckedMonth(typical.checked);
  const unit = per === 'meal' ? 'a meal' : 'a night';
  const source = per === 'meal' ? (typical.meal_source || typical.source) : typical.source;
  return (
    <span className={`${text} text-surface-600 dark:text-slate-400 ${className}`}>
      Price not listed. Typical here:{' '}
      <span className="font-medium text-navy-900 dark:text-white">{formatNprRange(range)}</span> {unit}
      {checked && (
        <>
          {' '}
          (checked{' '}
          {sourceUrl(source) ? (
            <a href={sourceUrl(source)} target="_blank" rel="noreferrer" className="underline underline-offset-2"
               title={source.title}>
              {checked}
            </a>
          ) : checked}
          {typical.confidence === 'low' ? ', rough estimate' : ''})
        </>
      )}
    </span>
  );
}
