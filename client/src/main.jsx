import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import "./index.css";
import "./clerk-overrides.css"; // Clerk dropdown fix
import App from "./App.jsx";
import { ClerkProvider } from "@clerk/clerk-react";
import "./i18n/index.js"; // Initialize i18n
import { installAuthFetch } from "./services/authFetch";
import { initAnalytics } from "./services/analytics";

// Send the Clerk session token with every backend request.
installAuthFetch();
// Load analytics only when VITE_PLAUSIBLE_DOMAIN is configured.
initAnalytics();

// Optimized theme initialization - apply immediately to prevent flash
const initializeTheme = () => {
  // Saved choice wins; otherwise follow the OS (nothing is persisted here).
  const savedTheme = localStorage.getItem('theme');
  const prefersDark = window.matchMedia?.('(prefers-color-scheme: dark)').matches;
  const theme = savedTheme === 'light' || savedTheme === 'dark' ? savedTheme : (prefersDark ? 'dark' : 'light');
  document.documentElement.classList.toggle('dark', theme === 'dark');
};

// Initialize theme immediately
initializeTheme();

const PUBLISHABLE_KEY = import.meta.env.VITE_CLERK_PUBLISHABLE_KEY;

// Optimized root creation with error boundary
const renderApp = () => {
  const root = createRoot(document.getElementById("root"));
  
  const AppWithProviders = PUBLISHABLE_KEY ? (
    <ClerkProvider 
      publishableKey={PUBLISHABLE_KEY}
      afterSignOutUrl="/"
    >
      <StrictMode>
        <App />
      </StrictMode>
    </ClerkProvider>
  ) : (
    <StrictMode>
      <App />
    </StrictMode>
  );

  root.render(AppWithProviders);
};

// Trip packs work offline through a small service worker (production builds only).
if (import.meta.env.PROD && 'serviceWorker' in navigator) {
  window.addEventListener('load', () => {
    navigator.serviceWorker.register('/sw.js').catch(() => { /* offline packs unavailable */ });
  });
}

// Handle potential errors during initialization
try {
  renderApp();
} catch (error) {
  console.error("Failed to initialize app:", error);
  // Fallback rendering without StrictMode if needed
  const root = createRoot(document.getElementById("root"));
  root.render(<App />);
}

