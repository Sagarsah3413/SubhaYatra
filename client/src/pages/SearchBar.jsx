import { useCallback, useEffect, useId, useRef, useState } from "react";
import { useLocation, useNavigate } from "react-router-dom";
import { useTheme } from "../contexts/ThemeContext";
import SearchDropdownList from "../components/SearchDropdownList";
import { API_URL as API } from "../config/api";

/**
 * Search field with live suggestions.
 *
 * Open to everyone: the backend serves anonymous searches and only keeps
 * search history for signed-in users (it reads the verified Clerk token that
 * services/authFetch.js attaches), so there is no reason to lock the field.
 */

function calcRelevance(item, q) {
  const lq = q.toLowerCase();
  const name = (item.name || "").toLowerCase();
  const loc = (item.location || "").toLowerCase();
  if (name === lq) return 100;
  if (name.startsWith(lq)) return 90;
  if (name.includes(` ${lq}`)) return 75;
  if (name.includes(lq)) return 60;
  if (loc.startsWith(lq)) return 40;
  if (loc.includes(lq)) return 20;
  return 0;
}

export default function SearchBar({ placeholder, className = "", onSearch = null, category = "all" }) {
  const { theme } = useTheme();
  const navigate = useNavigate();
  const location = useLocation();
  const listId = useId();
  const inputRef = useRef(null);
  const timerRef = useRef(null);
  const wrapRef = useRef(null);
  const requestRef = useRef(0);

  const [query, setQuery] = useState("");
  const [results, setResults] = useState([]);
  const [isLoading, setIsLoading] = useState(false);
  const [open, setOpen] = useState(false);
  const [selectedIndex, setSelectedIndex] = useState(-1);
  const [isListening, setIsListening] = useState(false);
  const speechSupported =
    typeof window !== "undefined" && ("webkitSpeechRecognition" in window || "SpeechRecognition" in window);

  // Reset on route change
  useEffect(() => {
    setOpen(false);
    setSelectedIndex(-1);
    setQuery("");
  }, [location.pathname]);

  // Close suggestions on outside press
  useEffect(() => {
    const onDown = (e) => {
      if (wrapRef.current && !wrapRef.current.contains(e.target)) {
        setOpen(false);
        setSelectedIndex(-1);
      }
    };
    document.addEventListener("pointerdown", onDown);
    return () => document.removeEventListener("pointerdown", onDown);
  }, []);

  const performSearch = useCallback(
    async (q, save = false) => {
      if (!q.trim()) return;
      const ticket = ++requestRef.current; // ignore out-of-order responses
      setIsLoading(true);
      try {
        const saveParam = save && q.trim().length >= 3 ? "&save=1" : "";
        const res = await fetch(`${API}/api/search?q=${encodeURIComponent(q)}&category=${category}${saveParam}`);
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        const data = await res.json();
        if (ticket !== requestRef.current) return;
        const all = [
          ...(data.results?.places || []).map((p) => ({ ...p, _type: "place", type: "place" })),
          ...(data.results?.hotels || []).map((h) => ({ ...h, _type: "hotel", type: "hotel" })),
          ...(data.results?.restaurants || []).map((r) => ({ ...r, _type: "restaurant", type: "restaurant" })),
        ]
          .sort((a, b) => calcRelevance(b, q) - calcRelevance(a, q))
          .slice(0, 8);
        setResults(all);
        setOpen(all.length > 0);
      } catch (err) {
        console.error("Search error:", err);
        if (ticket === requestRef.current) setResults([]);
      } finally {
        if (ticket === requestRef.current) setIsLoading(false);
      }
    },
    [category]
  );

  // Debounced suggestions
  useEffect(() => {
    clearTimeout(timerRef.current);
    if (query.trim().length >= 1) {
      timerRef.current = setTimeout(() => performSearch(query), 250);
    } else {
      setResults([]);
      setIsLoading(false);
      setOpen(false);
    }
    return () => clearTimeout(timerRef.current);
  }, [query, performSearch]);

  const handleSearch = () => {
    if (!query.trim()) {
      inputRef.current?.focus();
      return;
    }
    setOpen(false);
    performSearch(query, true);
    navigate(`/searchresult?q=${encodeURIComponent(query)}&category=${category}`);
    if (onSearch) onSearch(query);
  };

  const handleSelect = (item) => {
    setQuery(item.name);
    setOpen(false);
    performSearch(item.name, true);
    navigate(`/details?type=${item._type || item.type}&name=${encodeURIComponent(item.name)}`);
    if (onSearch) onSearch(item.name);
  };

  const handleKeyDown = (e) => {
    const total = results.length;
    if (e.key === "ArrowDown" && total) {
      e.preventDefault();
      setOpen(true);
      setSelectedIndex((p) => (p + 1) % total);
    } else if (e.key === "ArrowUp" && total) {
      e.preventDefault();
      setSelectedIndex((p) => (p <= 0 ? total - 1 : p - 1));
    } else if (e.key === "Enter") {
      e.preventDefault();
      if (open && selectedIndex >= 0 && results[selectedIndex]) handleSelect(results[selectedIndex]);
      else handleSearch();
    } else if (e.key === "Escape") {
      setOpen(false);
      setSelectedIndex(-1);
    }
  };

  const clearSearch = () => {
    setQuery("");
    setResults([]);
    setSelectedIndex(-1);
    setOpen(false);
    inputRef.current?.focus();
  };

  const handleVoiceSearch = () => {
    if (!speechSupported) return;
    if (isListening) {
      setIsListening(false);
      return;
    }
    const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
    const recognition = new SR();
    recognition.continuous = false;
    recognition.interimResults = false;
    recognition.lang = "en-US";
    setIsListening(true);
    recognition.start();
    recognition.onresult = (e) => {
      setQuery(e.results[0][0].transcript);
      setIsListening(false);
      inputRef.current?.focus();
    };
    recognition.onerror = () => setIsListening(false);
    recognition.onend = () => setIsListening(false);
  };

  const iconBtn =
    "flex h-9 w-9 shrink-0 items-center justify-center rounded-full text-surface-600 hover:bg-navy-900/5 hover:text-navy-900 dark:text-slate-400 dark:hover:bg-white/10 dark:hover:text-white";

  return (
    <div ref={wrapRef} className={`relative mx-auto w-full max-w-2xl ${className}`}>
      <div className="flex h-14 items-center gap-1 rounded-full border border-black/[0.08] bg-white pl-5 pr-1.5 shadow-md transition-[box-shadow,border-color] duration-200 focus-within:border-navy-500/40 focus-within:shadow-lg dark:border-white/10 dark:bg-navy-800">
        <svg viewBox="0 0 24 24" className="h-5 w-5 shrink-0 text-surface-500" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" aria-hidden="true">
          <circle cx="11" cy="11" r="6.5" />
          <path d="m20 20-4.2-4.2" />
        </svg>
        <input
          ref={inputRef}
          type="search"
          role="combobox"
          aria-label={placeholder || "Search"}
          aria-expanded={open}
          aria-controls={listId}
          aria-autocomplete="list"
          value={query}
          onChange={(e) => {
            setQuery(e.target.value);
            setSelectedIndex(-1);
          }}
          onFocus={() => results.length > 0 && setOpen(true)}
          onKeyDown={handleKeyDown}
          placeholder={isListening ? "Listening…" : placeholder}
          className="h-full min-w-0 flex-1 bg-transparent px-2 text-[17px] text-navy-900 placeholder:text-surface-500 focus:outline-none dark:text-white [&::-webkit-search-cancel-button]:hidden"
        />
        {isLoading && (
          <span className="h-4 w-4 shrink-0 animate-spin rounded-full border-2 border-surface-300 border-t-navy-500" aria-hidden="true" />
        )}
        {query && !isLoading && (
          <button type="button" onClick={clearSearch} aria-label="Clear search" className={iconBtn}>
            <svg viewBox="0 0 24 24" className="h-4 w-4" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" aria-hidden="true"><path d="M6 6l12 12M18 6 6 18" /></svg>
          </button>
        )}
        {speechSupported && (
          <button
            type="button"
            onClick={handleVoiceSearch}
            aria-label={isListening ? "Stop voice search" : "Search by voice"}
            aria-pressed={isListening}
            className={`${iconBtn} ${isListening ? "text-crimson-500" : ""}`}
          >
            <svg viewBox="0 0 24 24" className="h-[18px] w-[18px]" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" aria-hidden="true">
              <rect x="9" y="3" width="6" height="11" rx="3" />
              <path d="M5.5 11a6.5 6.5 0 0 0 13 0M12 17.5V21" />
            </svg>
          </button>
        )}
        <button
          type="button"
          onClick={handleSearch}
          className="ml-1 h-11 shrink-0 rounded-full bg-navy-900 px-5 text-[15px] font-semibold text-white hover:bg-navy-800 dark:bg-white dark:text-navy-950 dark:hover:bg-surface-200"
        >
          Search
        </button>
      </div>

      {open && results.length > 0 && (
        <div
          id={listId}
          className="material-sheet absolute inset-x-0 top-full z-[60] mt-2 overflow-hidden rounded-3xl border border-black/5 text-left shadow-xl dark:border-white/10"
          style={{ animation: "rise-in 200ms var(--ease-out-soft) both" }}
        >
          <div className="max-h-80 overflow-y-auto p-1.5">
            <SearchDropdownList results={results} onSelect={handleSelect} selectedIndex={selectedIndex} theme={theme} />
          </div>
          <button
            type="button"
            onClick={handleSearch}
            className="w-full border-t border-black/5 px-5 py-3 text-left text-[14px] font-medium text-navy-600 hover:bg-navy-900/[0.03] dark:border-white/10 dark:text-navy-300 dark:hover:bg-white/5"
          >
            See all results for “{query}”
          </button>
        </div>
      )}
    </div>
  );
}
