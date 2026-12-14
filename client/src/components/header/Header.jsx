import { useEffect, useRef, useState } from 'react';
import { NavLink, useLocation as useRouterLocation, useNavigate } from 'react-router-dom';
import { SignedIn, SignedOut, UserButton } from '@clerk/clerk-react';
import { useTranslation } from 'react-i18next';
import { useTheme } from '../../contexts/ThemeContext';
import { useCalendar } from '../../hooks/useCalendar';
import { SUPPORTED_LANGUAGES } from '../../constants/locationFallbacks';
import Logo from './Logo.jsx';
import CalendarModal from './CalendarModal.jsx';
import SearchBar from '../../pages/SearchBar.jsx';

/**
 * Global navigation.
 *
 * A translucent material bar (content scrolls underneath) with links named
 * for what they open. On small screens the same links live in a sheet that
 * drops from the bar and closes on navigation, Escape, or tapping outside.
 */

const LINKS = [
    { to: '/explore', label: 'Explore' },
    { to: '/itinerary', label: 'Plan a trip' },
    { to: '/local-help', label: 'Local help' },
    { to: '/provinces', label: 'Provinces' },
];

const ClerkReady = Boolean(import.meta.env.VITE_CLERK_PUBLISHABLE_KEY);

function Icon({ name, className = 'h-[18px] w-[18px]' }) {
    const paths = {
        search: <><circle cx="11" cy="11" r="6.5" /><path d="m20 20-4.2-4.2" /></>,
        close: <path d="M6 6l12 12M18 6 6 18" />,
        menu: <path d="M4 8h16M4 16h16" />,
        sun: <><circle cx="12" cy="12" r="4" /><path d="M12 2.5v2M12 19.5v2M4.6 4.6 6 6M18 18l1.4 1.4M2.5 12h2M19.5 12h2M4.6 19.4 6 18M18 6l1.4-1.4" /></>,
        moon: <path d="M20 14.5A8 8 0 0 1 9.5 4a8 8 0 1 0 10.5 10.5Z" />,
        calendar: <><rect x="3.5" y="5" width="17" height="15" rx="3" /><path d="M3.5 10h17M8 3v4M16 3v4" /></>,
        heart: <path d="M12 20s-7-4.4-7-10a4 4 0 0 1 7-2.6A4 4 0 0 1 19 10c0 5.6-7 10-7 10Z" />,
    };
    return (
        <svg viewBox="0 0 24 24" className={className} fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
            {paths[name]}
        </svg>
    );
}

const iconBtn =
    'flex h-9 w-9 items-center justify-center rounded-full text-navy-900/80 hover:bg-navy-900/5 hover:text-navy-900 dark:text-white/80 dark:hover:bg-white/10 dark:hover:text-white';

function LanguageMenu({ value, onChange }) {
    const [open, setOpen] = useState(false);
    const ref = useRef(null);
    const current = SUPPORTED_LANGUAGES.find((l) => l.code === value) || SUPPORTED_LANGUAGES[0];

    useEffect(() => {
        if (!open) return undefined;
        const onDown = (e) => ref.current && !ref.current.contains(e.target) && setOpen(false);
        const onKey = (e) => e.key === 'Escape' && setOpen(false);
        document.addEventListener('pointerdown', onDown);
        document.addEventListener('keydown', onKey);
        return () => {
            document.removeEventListener('pointerdown', onDown);
            document.removeEventListener('keydown', onKey);
        };
    }, [open]);

    return (
        <div className="relative" ref={ref}>
            <button
                type="button"
                onClick={() => setOpen((o) => !o)}
                aria-haspopup="listbox"
                aria-expanded={open}
                aria-label={`Language: ${current.name}`}
                className="flex h-9 items-center rounded-full px-3 text-[13px] font-medium text-navy-900/80 hover:bg-navy-900/5 hover:text-navy-900 dark:text-white/80 dark:hover:bg-white/10 dark:hover:text-white"
            >
                {current.code.toUpperCase()}
            </button>
            {open && (
                <ul
                    role="listbox"
                    aria-label="Language"
                    className="material-sheet absolute right-0 top-full z-50 mt-2 w-52 origin-top-right overflow-hidden rounded-2xl border border-black/5 p-1.5 shadow-xl dark:border-white/10"
                    style={{ animation: 'rise-in 220ms var(--ease-out-soft) both' }}
                >
                    {SUPPORTED_LANGUAGES.map((lang) => (
                        <li key={lang.code}>
                            <button
                                type="button"
                                role="option"
                                aria-selected={lang.code === value}
                                onClick={() => {
                                    onChange(lang.code);
                                    setOpen(false);
                                }}
                                className={`flex w-full items-center justify-between rounded-xl px-3 py-2 text-left text-sm ${
                                    lang.code === value
                                        ? 'bg-navy-900/5 font-semibold text-navy-900 dark:bg-white/10 dark:text-white'
                                        : 'text-navy-900/80 hover:bg-navy-900/5 dark:text-white/80 dark:hover:bg-white/10'
                                }`}
                            >
                                <span>{lang.name}</span>
                                <span className="text-xs text-surface-600 dark:text-slate-400">{lang.nativeName}</span>
                            </button>
                        </li>
                    ))}
                </ul>
            )}
        </div>
    );
}

function AuthButtons({ onNavigate, stacked = false }) {
    if (!ClerkReady) return null;
    return (
        <>
            <SignedOut>
                <div className={stacked ? 'grid grid-cols-2 gap-2' : 'flex items-center gap-1'}>
                    <button
                        type="button"
                        onClick={() => onNavigate('/sign-in')}
                        className="h-9 rounded-full px-4 text-[13px] font-medium text-navy-900 hover:bg-navy-900/5 dark:text-white dark:hover:bg-white/10"
                    >
                        Sign in
                    </button>
                    <button
                        type="button"
                        onClick={() => onNavigate('/sign-up')}
                        className="h-9 rounded-full bg-navy-900 px-4 text-[13px] font-medium text-white hover:bg-navy-800 dark:bg-white dark:text-navy-950 dark:hover:bg-surface-200"
                    >
                        Create account
                    </button>
                </div>
            </SignedOut>
            <SignedIn>
                <UserButton
                    afterSignOutUrl="/"
                    userProfileMode="modal"
                    appearance={{
                        elements: {
                            avatarBox: 'w-8 h-8',
                            userButtonPopoverCard: 'rounded-2xl shadow-xl border border-black/5',
                            userButtonPopoverFooter: 'hidden',
                        },
                    }}
                />
            </SignedIn>
        </>
    );
}

export const Header = ({ overlay = false }) => {
    const navigate = useNavigate();
    const { pathname } = useRouterLocation();
    const { theme, toggleTheme } = useTheme();
    const { i18n } = useTranslation();
    const [language, setLanguage] = useState(i18n.language?.slice(0, 2) || 'en');
    const [searchOpen, setSearchOpen] = useState(false);
    const [menuOpen, setMenuOpen] = useState(false);
    const [scrolled, setScrolled] = useState(false);

    const { showCalendar, mobileAnimating, calendarRef, triggerRef, handleCalendarOpen, handleCalendarClose } =
        useCalendar();

    const changeLanguage = (code) => {
        setLanguage(code);
        i18n.changeLanguage(code);
    };

    // Hairline appears only once content is actually under the bar.
    useEffect(() => {
        const onScroll = () => setScrolled(window.scrollY > 4);
        onScroll();
        window.addEventListener('scroll', onScroll, { passive: true });
        return () => window.removeEventListener('scroll', onScroll);
    }, []);

    // Close overlays on navigation.
    useEffect(() => {
        setMenuOpen(false);
        setSearchOpen(false);
    }, [pathname]);

    // Escape closes the menu / search; body stops scrolling under the sheet.
    useEffect(() => {
        if (!menuOpen && !searchOpen) return undefined;
        const onKey = (e) => {
            if (e.key === 'Escape') {
                setMenuOpen(false);
                setSearchOpen(false);
            }
        };
        document.addEventListener('keydown', onKey);
        if (menuOpen) document.body.style.overflow = 'hidden';
        return () => {
            document.removeEventListener('keydown', onKey);
            document.body.style.overflow = '';
        };
    }, [menuOpen, searchOpen]);

    // Over the homepage hero the bar starts clear with light text, then turns
    // into the material bar once content scrolls beneath it.
    const isOverlay = overlay && !scrolled && !menuOpen && !searchOpen;

    const linkClass = ({ isActive }) =>
        `rounded-full px-3 py-1.5 text-[13px] font-medium ${
            isActive
                ? 'text-navy-900 dark:text-white'
                : 'text-navy-900/70 hover:text-navy-900 dark:text-white/70 dark:hover:text-white'
        }`;

    return (
        <>
            <header
                className={`fixed inset-x-0 top-0 z-50 border-b transition-[border-color,background-color] duration-300 ${
                    isOverlay ? 'header-overlay border-transparent' : 'material-bar'
                } ${
                    !isOverlay && (scrolled || menuOpen || searchOpen) ? 'border-black/[0.06] dark:border-white/[0.08]' : 'border-transparent'
                }`}
            >
                <div className="mx-auto flex h-14 max-w-6xl items-center gap-3 px-4 sm:px-6">
                    <Logo onClick={() => navigate('/')} />

                    {/* Primary links — desktop */}
                    <nav aria-label="Primary" className="ml-6 hidden items-center gap-1 md:flex">
                        {LINKS.map((l) => (
                            <NavLink key={l.to} to={l.to} className={linkClass}>
                                {l.label}
                            </NavLink>
                        ))}
                        <button
                            type="button"
                            ref={triggerRef}
                            onClick={handleCalendarOpen}
                            aria-haspopup="dialog"
                            aria-expanded={showCalendar}
                            className="rounded-full px-3 py-1.5 text-[13px] font-medium text-navy-900/70 hover:text-navy-900 dark:text-white/70 dark:hover:text-white"
                        >
                            Festivals
                        </button>
                    </nav>

                    <div className="ml-auto flex items-center gap-0.5">
                        <button
                            type="button"
                            onClick={() => setSearchOpen((s) => !s)}
                            aria-label={searchOpen ? 'Close search' : 'Search'}
                            aria-expanded={searchOpen}
                            className={iconBtn}
                        >
                            <Icon name={searchOpen ? 'close' : 'search'} />
                        </button>
                        <SignedIn>
                            <NavLink to="/wishlist" aria-label="Saved places" className={`${iconBtn} hidden sm:flex`}>
                                <Icon name="heart" />
                            </NavLink>
                        </SignedIn>
                        <button
                            type="button"
                            onClick={toggleTheme}
                            aria-label={theme === 'dark' ? 'Switch to light appearance' : 'Switch to dark appearance'}
                            className={`${iconBtn} hidden sm:flex`}
                        >
                            <Icon name={theme === 'dark' ? 'sun' : 'moon'} />
                        </button>
                        <div className="hidden md:block">
                            <LanguageMenu value={language} onChange={changeLanguage} />
                        </div>
                        <div className="ml-1 hidden md:block">
                            <AuthButtons onNavigate={navigate} />
                        </div>
                        <button
                            type="button"
                            onClick={() => setMenuOpen((m) => !m)}
                            aria-label={menuOpen ? 'Close menu' : 'Open menu'}
                            aria-expanded={menuOpen}
                            aria-controls="mobile-menu"
                            className={`${iconBtn} md:hidden`}
                        >
                            <Icon name={menuOpen ? 'close' : 'menu'} />
                        </button>
                    </div>
                </div>

                {/* Search drawer — drops from the bar it was opened from */}
                {searchOpen && (
                    <div className="border-t border-black/[0.06] px-4 pb-5 pt-4 dark:border-white/[0.08]" style={{ animation: 'rise-in 260ms var(--ease-out-soft) both' }}>
                        <div className="mx-auto max-w-2xl">
                            <SearchBar
                                placeholder="Search destinations, stays and restaurants"
                                onSearch={() => setSearchOpen(false)}
                                className="w-full"
                            />
                        </div>
                    </div>
                )}

                {/* Mobile sheet */}
                {menuOpen && (
                    <div
                        id="mobile-menu"
                        className="h-[calc(100dvh-3.5rem)] overflow-y-auto border-t border-black/[0.06] px-6 pb-10 pt-6 md:hidden dark:border-white/[0.08]"
                        style={{ animation: 'rise-in 280ms var(--ease-out-soft) both' }}
                    >
                        <nav aria-label="Mobile" className="flex flex-col">
                            {[...LINKS, { to: '/wishlist', label: 'Saved places' }, { to: '/about', label: 'About' }].map((l) => (
                                <NavLink
                                    key={l.to}
                                    to={l.to}
                                    className="border-b border-black/[0.06] py-4 text-2xl font-semibold tracking-[-0.02em] text-navy-900 dark:border-white/[0.08] dark:text-white"
                                >
                                    {l.label}
                                </NavLink>
                            ))}
                            <button
                                type="button"
                                onClick={() => {
                                    setMenuOpen(false);
                                    handleCalendarOpen();
                                }}
                                className="border-b border-black/[0.06] py-4 text-left text-2xl font-semibold tracking-[-0.02em] text-navy-900 dark:border-white/[0.08] dark:text-white"
                            >
                                Festivals
                            </button>
                        </nav>

                        <div className="mt-8 flex items-center justify-between">
                            <LanguageMenu value={language} onChange={changeLanguage} />
                            <button
                                type="button"
                                onClick={toggleTheme}
                                className="flex h-9 items-center gap-2 rounded-full px-3 text-[13px] font-medium text-navy-900/80 hover:bg-navy-900/5 dark:text-white/80 dark:hover:bg-white/10"
                            >
                                <Icon name={theme === 'dark' ? 'sun' : 'moon'} />
                                {theme === 'dark' ? 'Light appearance' : 'Dark appearance'}
                            </button>
                        </div>
                        <div className="mt-6">
                            <AuthButtons onNavigate={navigate} stacked />
                        </div>
                    </div>
                )}
            </header>

            <CalendarModal
                showCalendar={showCalendar}
                mobileAnimating={mobileAnimating}
                calendarRef={calendarRef}
                onClose={handleCalendarClose}
            />
        </>
    );
};

export default Header;
