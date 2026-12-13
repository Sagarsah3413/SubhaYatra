/**
 * SubhaYatra wordmark. The mark is a single ridge line — the Himalaya seen
 * from the valley — drawn in currentColor so it follows the theme.
 */
const Logo = ({ onClick }) => (
    <button
        type="button"
        onClick={onClick}
        className="flex shrink-0 items-center gap-2 rounded-md text-navy-900 dark:text-white"
        aria-label="SubhaYatra home"
    >
        <svg viewBox="0 0 28 20" className="h-5 w-7" aria-hidden="true">
            <path
                d="M1 18 L8 7 L11.5 11.5 L16 3 L21 11 L23.5 8.5 L27 18"
                fill="none"
                stroke="currentColor"
                strokeWidth="2"
                strokeLinejoin="round"
                strokeLinecap="round"
            />
            <path d="M14.2 6.4 L16 3 L17.9 6" fill="none" stroke="var(--color-amber-500)" strokeWidth="2" strokeLinejoin="round" strokeLinecap="round" />
        </svg>
        <span className="text-[17px] font-semibold tracking-[-0.02em]">SubhaYatra</span>
    </button>
);

export default Logo;
