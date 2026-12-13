/**
 * Per-page SEO tags. React 19 hoists <title>, <meta> and <link> rendered
 * anywhere in the tree into <head>, so pages just render <Seo ... />.
 *
 * Site-wide defaults (description, Open Graph image, theme colour) live in
 * index.html; this overrides title / description / canonical per route.
 */
import { useLocation } from "react-router-dom";

const SITE_NAME = "SubhaYatra";
const SITE_URL = (import.meta.env.VITE_SITE_URL || "https://roamiowanderly.vercel.app").replace(/\/$/, "");
const MAX_DESCRIPTION = 160;

function clip(text) {
  if (!text) return text;
  const clean = String(text).replace(/\s+/g, " ").trim();
  return clean.length > MAX_DESCRIPTION ? `${clean.slice(0, MAX_DESCRIPTION - 1).trimEnd()}…` : clean;
}

export default function Seo({ title, description, noindex = false }) {
  const { pathname } = useLocation();
  const fullTitle = title ? `${title} · ${SITE_NAME}` : `${SITE_NAME} — Plan a season-aware trip to Nepal`;
  const desc = clip(description);
  const url = `${SITE_URL}${pathname}`;

  return (
    <>
      <title>{fullTitle}</title>
      {desc && <meta name="description" content={desc} />}
      <link rel="canonical" href={url} />
      <meta property="og:title" content={fullTitle} />
      {desc && <meta property="og:description" content={desc} />}
      <meta property="og:url" content={url} />
      {noindex && <meta name="robots" content="noindex" />}
    </>
  );
}
