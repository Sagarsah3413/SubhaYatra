import { useState, useEffect, memo } from "react";
import { BrowserRouter as Router, Routes, Route, Navigate, useNavigate, useLocation } from "react-router-dom";
import "./App.css";
import { useUser } from "@clerk/clerk-react";
import { ThemeProvider } from "./contexts/ThemeContext";
import { ToastProvider } from "./contexts/ToastContext";
import { useTranslation } from 'react-i18next';
import ScrollToTop from "./components/ScrollToTop";
import SeasonHero from "./components/home/SeasonHero";
import Seo from "./components/Seo";
import { useUserSync } from "./hooks/useUserSync";

// Lazy load components for better performance
import { lazy, Suspense } from "react";
import SearchBar from "./pages/SearchBar";
import RecommendationResults from "./pages/RecommendationResults";
import Header from "./components/header/Header";

const InSeason = lazy(() => import("./components/home/InSeason"));
const Footer = lazy(() => import("./components/footer/Footer"));

// Lazy load page components
const AllPlacesDetail = lazy(() => import("./pages/AllPlacesDetail"));
const AllSpotsDetails = lazy(() => import("./pages/AllSpotsDetail"));
const AllNatureDetail = lazy(() => import("./pages/AllNatureDetail"));
const SearchResultPage = lazy(() => import("./pages/SearchResultPageNew"));
const ChatPage = lazy(() => import("./pages/ChatPage"));
const RecommendationPage = lazy(() => import("./pages/RecommendationPage"));
const PlaceDetailView = lazy(() => import("./pages/PlaceDetailView"));
const DetailPage = lazy(() => import("./pages/Detailpage"));
const About = lazy(() => import("./pages/About"));
const Contact = lazy(() => import("./pages/Contact"));
const WriteReview = lazy(() => import("./pages/WriteReview"));
const AddPlace = lazy(() => import("./pages/AddPlace"));
const SignUpPage = lazy(() => import("./pages/SignUp"));
const SignInPage = lazy(() => import("./pages/SignIn"));
const Itinerary = lazy(() => import("./pages/Itinerary"));
const TripPack = lazy(() => import("./pages/TripPack"));
const LocalHelp = lazy(() => import("./pages/LocalHelp"));
const Wishlist = lazy(() => import("./pages/Wishlist"));
const Help = lazy(() => import("./pages/Help"));
const ExploreNepal = lazy(() => import("./pages/ExploreNepal"));
const ExplorerPage = lazy(() => import("./pages/explorer/ExplorerPage"));
const FAQ = lazy(() => import("./pages/FAQ"));
const NewsletterArchive = lazy(() => import("./pages/NewsletterArchive"));
const TermsOfService = lazy(() => import("./pages/TermsOfService"));
const PrivacyPolicy = lazy(() => import("./pages/PrivacyPolicy"));
const PhotoCredits = lazy(() => import("./pages/PhotoCredits"));
const NotFound = lazy(() => import("./pages/NotFound"));

// Redirect legacy URLs to their canonical route, keeping router state
// (e.g. a preselected destination passed to the itinerary planner).
const LegacyRedirect = ({ to }) => {
  const location = useLocation();
  return <Navigate to={to + location.search} replace state={location.state} />;
};

// Admin Pages
const Login = lazy(() => import("./pages/admin/Login"));
const Dashboard = lazy(() => import("./pages/admin/Dashboard"));
const AdminRoute = lazy(() => import("./pages/admin/AdminRoute"));

// Test Pages - Removed (cleanup completed)

// Homepage data
import { hotelService } from "./services/hotelService";

const SEARCH_SEGMENTS = [
  { key: "all", label: "homepage.searchAll", placeholder: "homepage.searchPlaceholder" },
  { key: "hotel", label: "homepage.hotels", placeholder: "homepage.searchHotels" },
  { key: "place", label: "homepage.thingsToDo", placeholder: "homepage.searchActivities" },
  { key: "restaurant", label: "homepage.restaurants", placeholder: "homepage.searchRestaurants" },
];

// Search: one segmented control + one field. The segment narrows the search.
const HomeSearch = memo(({ hotelCount }) => {
  const { t } = useTranslation();
  const [segment, setSegment] = useState(SEARCH_SEGMENTS[0]);

  return (
    <section aria-labelledby="search-title" className="mx-auto max-w-6xl px-4 pb-6 pt-20 sm:px-6 sm:pt-24">
      <div className="mx-auto max-w-3xl text-center">
        <h2 id="search-title" className="text-3xl font-semibold text-navy-900 md:text-[40px] dark:text-white">
          Already know where?
        </h2>
        <p className="mt-3 text-[17px] text-surface-600 dark:text-slate-400">
          {hotelCount > 0
            ? `Search ${hotelCount.toLocaleString()} stays, plus restaurants and places across all seven provinces.`
            : "Search stays, restaurants and places across all seven provinces."}
        </p>

        <div
          role="radiogroup"
          aria-label="Search in"
          className="mx-auto mt-7 inline-flex max-w-full gap-1 overflow-x-auto rounded-full bg-navy-900/[0.05] p-1 dark:bg-white/[0.08]"
        >
          {SEARCH_SEGMENTS.map((s) => {
            const active = s.key === segment.key;
            return (
              <button
                key={s.key}
                type="button"
                role="radio"
                aria-checked={active}
                onClick={() => setSegment(s)}
                className={`whitespace-nowrap rounded-full px-4 py-2 text-[14px] font-medium transition-[background-color,color,box-shadow] duration-200 ${
                  active
                    ? "bg-white text-navy-900 shadow-sm dark:bg-navy-700 dark:text-white"
                    : "text-navy-900/65 hover:text-navy-900 dark:text-white/65 dark:hover:text-white"
                }`}
              >
                {t(s.label)}
              </button>
            );
          })}
        </div>

        <div className="mt-6">
          <SearchBar placeholder={t(segment.placeholder)} category={segment.key} />
        </div>
      </div>
    </section>
  );
});
HomeSearch.displayName = "HomeSearch";

// Recommendations: a calm band instead of a floating badge.
const SuggestBand = memo(() => {
  const navigate = useNavigate();
  const { isSignedIn } = useUser() || { isSignedIn: false };
  return (
    <section className="mx-auto max-w-6xl px-4 py-10 sm:px-6 md:py-16">
      <div className="flex flex-col items-start justify-between gap-6 rounded-[28px] bg-surface-100 px-7 py-9 md:flex-row md:items-center md:px-12 md:py-12 dark:bg-navy-800">
        <div className="max-w-xl">
          <h2 className="text-2xl font-semibold text-navy-900 md:text-3xl dark:text-white">Not sure where to start?</h2>
          <p className="mt-2 text-[17px] leading-relaxed text-surface-600 dark:text-slate-400">
            Tell us how you like to travel — pace, budget, interests — and get destinations that fit.
          </p>
        </div>
        <button
          type="button"
          onClick={() => navigate(isSignedIn ? "/recommendation" : "/sign-in")}
          className="h-12 shrink-0 rounded-full bg-navy-900 px-7 text-[16px] font-semibold text-white hover:bg-navy-800 dark:bg-white dark:text-navy-950 dark:hover:bg-surface-200"
        >
          {isSignedIn ? "Get suggestions" : "Sign in for suggestions"}
        </button>
      </div>
    </section>
  );
});
SuggestBand.displayName = "SuggestBand";

const MainApp = memo(() => {
  const navigate = useNavigate();
  const [hotelCount, setHotelCount] = useState(0);
  // Shared by the season hero and the in-season section below it.
  const [month, setMonth] = useState(() => new Date().getMonth() + 1);

  useEffect(() => {
    let active = true;
    hotelService
      .getHotelCount()
      .then((count) => active && setHotelCount(Number(count) || 0))
      .catch(() => active && setHotelCount(0));
    return () => {
      active = false;
    };
  }, []);

  return (
    <div className="min-h-screen bg-surface-50 text-navy-900 dark:bg-navy-950 dark:text-white">
      <Seo description="Plan a Nepal trip around the month you travel: destinations in season, trek difficulty, access and permits, then a day-by-day itinerary." />
      <Header overlay />
      <main>
        <SeasonHero month={month} onMonthChange={setMonth} />
        <Suspense fallback={<div className="h-[640px]" aria-hidden="true" />}>
          <InSeason month={month} />
        </Suspense>
        <HomeSearch hotelCount={hotelCount} />
        <SuggestBand />
      </main>
      <Suspense fallback={null}>
        <Footer />
      </Suspense>
      <ChatButton onClick={() => navigate("/chat")} />
    </div>
  );
});
MainApp.displayName = "MainApp";

// Travel assistant: a quiet material pill, bottom-right.
const ChatButton = memo(({ onClick }) => (
  <button
    type="button"
    onClick={onClick}
    aria-label="Ask the travel assistant"
    className="material-sheet fixed bottom-5 right-5 z-40 flex h-12 w-12 items-center justify-center gap-2 rounded-full border border-black/5 text-[14px] font-medium text-navy-900 shadow-lg hover:shadow-xl sm:h-11 sm:w-auto sm:px-4 dark:border-white/10 dark:text-white"
  >
    <svg viewBox="0 0 24 24" className="h-[18px] w-[18px]" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d="M4 12a8 8 0 1 1 3.3 6.5L4 20l1.2-3.6A7.9 7.9 0 0 1 4 12Z" />
    </svg>
    <span className="hidden sm:inline">Ask the travel assistant</span>
  </button>
));
ChatButton.displayName = "ChatButton";

// Keeps the backend user record in sync on every page, not just the homepage.
const UserSync = () => {
  useUserSync();
  return null;
};

// Optimized App with Routes including Admin
const App = memo(() => (
  <ThemeProvider>
    <ToastProvider>
      <Router>
        <ScrollToTop />
        <UserSync />
        <Suspense fallback={
          <div className="min-h-screen bg-navy-900 flex items-center justify-center">
            <div className="text-center">
              <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-navy-500 mx-auto mb-4"></div>
              <p className="text-white text-lg">Loading...</p>
            </div>
          </div>
        }>
          <Routes>
            {/* Public */}
            <Route path="/" element={<MainApp />} />
            <Route path="/all-places-detail" element={<AllPlacesDetail />} />
            <Route path="/all-famous-spots" element={<AllSpotsDetails />} />
            <Route path="/all-nature-places" element={<AllNatureDetail />} />
            <Route path="/searchresult" element={<SearchResultPage />} />
            <Route path="/chat" element={<ChatPage />} />
            <Route path="/recommendation" element={<RecommendationPage />} />
            <Route path="/place/:placeId" element={<PlaceDetailView />} />
            <Route path="/details" element={<DetailPage />} />
            <Route path="/about" element={<About />} />
            <Route path="/contact" element={<Contact />} />
            <Route path="/itinerary" element={<Itinerary />} />
            <Route path="/trip/:token" element={<TripPack />} />
            <Route path="/local-help" element={<LocalHelp />} />
            <Route path="/provinces" element={<ExploreNepal />} />
            <Route path="/explore" element={<ExplorerPage />} />
            <Route path="/wishlist" element={<Wishlist />} />
            <Route path="/help" element={<Help />} />
            <Route path="/faq" element={<FAQ />} />
            <Route path="/newsletter-archive" element={<NewsletterArchive />} />
            <Route path="/terms-of-service" element={<TermsOfService />} />
            <Route path="/privacy-policy" element={<PrivacyPolicy />} />
            <Route path="/photo-credits" element={<PhotoCredits />} />
            <Route path="/write-review" element={<WriteReview />} />
            <Route path="/add-place" element={<AddPlace />} />
            <Route path="/recommendation-results"element={<RecommendationResults />} />
            
            {/* Authentication */}
            <Route path="/sign-up" element={<SignUpPage />} />
            <Route path="/sign-in" element={<SignInPage />} />

            {/* Admin */}
            <Route path="/admin/login" element={<Login />} />
            <Route path="/admin/dashboard" element={<AdminRoute><Dashboard /></AdminRoute>} />

            {/* Legacy URLs → canonical routes */}
            <Route path="/guide" element={<LegacyRedirect to="/itinerary" />} />
            <Route path="/explore-nepal" element={<LegacyRedirect to="/provinces" />} />
            <Route path="/map" element={<LegacyRedirect to="/explore" />} />

            {/* 404 */}
            <Route path="*" element={<NotFound />} />
          </Routes>
        </Suspense>
      </Router>
    </ToastProvider>
  </ThemeProvider>
));

App.displayName = 'App';

export default App;

