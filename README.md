# SubhaYatra

A season-aware trip planner for Nepal. Pick the month you travel and SubhaYatra shows where is good to go, how hard each place is, how you get there and what permits you need, then helps you plan the trip day by day.

## What's in it

| Area | Where |
|---|---|
| Home: season hero, "Good to go in {month}", access modes | `client/src/App.jsx`, `client/src/components/home/` |
| Explorer: filter 1,057 places by month, difficulty, province and access | `/explore`, `client/src/pages/explorer/` |
| Province guide: places, season chart and access mix per province | `/provinces`, `client/src/pages/ExploreNepal.jsx` |
| Place pages, similar places, reviews | `client/src/pages/PlaceDetailView.jsx` |
| Day-by-day itinerary, saved per signed-in user | `/itinerary`, `client/src/pages/itinerary/` |
| Hotels and restaurants, global search | `client/src/pages/SearchResultPageNew.jsx` |
| AI travel assistant (Cohere, proxied by the backend) with chat history | `/chat`, `client/src/pages/ChatPage.jsx` |
| Festivals and Nepali calendar (header), saved places, admin dashboard | `client/src/components/header/`, `/wishlist`, `/admin/dashboard` |

**Stack:**
- **Frontend:** React 19, Vite 7, Tailwind CSS 4 (design tokens in `client/src/index.css`), React Router 7, Clerk, Leaflet.
- **Backend:** Flask, SQLAlchemy and SQLite (`client-server/tourism.db`).

## Run it locally

You need Node 20+ and Python 3.12.

```bash
# Backend (port 8000)
cd client-server
cp .env.example .env          # fill in the values, see below
python -m venv .venv
.venv\Scripts\activate        # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python -m app

# Frontend (port 5173), in a second terminal
cd client
cp .env.example .env
npm install
npm run dev
```

To create the first admin accounts, run `python maintenance/create_admin.py` from `client-server/`, then change their passwords. The script currently has its credentials written in the source; see "Known gaps and open work".

### Environment variables

Backend (`client-server/.env`):

| Variable | Required | Purpose |
|---|---|---|
| `JWT_SECRET_KEY` | yes | Signs admin tokens. The server will not start without it. Generate one with `python -c "import secrets; print(secrets.token_urlsafe(48))"`. |
| `CLERK_PUBLISHABLE_KEY` (or `CLERK_ISSUER` / `CLERK_JWKS_URL`) | for sign-in features | Verifies Clerk session tokens sent by the frontend. |
| `CLERK_API_KEY` | for user sync | Clerk secret key. |
| `COHERE_API_KEY` | for the AI assistant | Stays on the server; the browser calls `POST /api/chat/cohere`. |
| `CLOUDINARY_*` | for photo uploads | Cloud name, API key and secret. |
| `EMAIL_USER`, `EMAIL_PASSWORD` | optional | Contact form and newsletter email. |
| `CORS_ORIGINS` | in production | Extra allowed origins, comma-separated. |
| `FLASK_DEBUG=1` | local only | Turns on the Werkzeug debugger. Never set it on a public server. |
| `CLERK_AUTH_INSECURE_DEV=1` | tests only | Trusts the `X-Clerk-User-Id` header without a token. Never set it in production. |

Frontend (`client/.env`):
- `VITE_CLERK_PUBLISHABLE_KEY`: required for sign-in.
- `VITE_API_URL`: backend URL; defaults to `http://localhost:8000`.
- `VITE_SITE_URL`: used for canonical links.
- `VITE_PLAUSIBLE_*`: optional, cookieless analytics.

## Tests

```bash
cd client-server
CLERK_AUTH_INSECURE_DEV=1 python -m unittest discover -s tests

cd client
npm test          # Vitest
npm run lint
npm run build
```

The backend tests use the real `tourism.db`. They create records under test-only user ids and delete them afterwards.

## Data

- `client-server/datasets/` holds the source CSV and photos. `maintenance/seed_db.py` loads them into `tourism.db`.
- `maintenance/normalize_destinations.py` builds `datasets/derived/destination_facets.json`. This file holds, for each place:
  - the months it is in season;
  - its difficulty (Easy, Moderate or Hard);
  - its access mode (Road, Road+Hike, Trek or Fly-in) and how confident that value is;
  - whether its coordinates are verified.

  The Explorer, home page and province guide read only this file. Map pins appear only for verified coordinates.
- `maintenance/fetch_web_images.py` maps places to freely licensed Wikimedia Commons photos. It writes `datasets/derived/place_images_web.json`, which is committed, and local WebP copies in `datasets/web_images/`, which are not. It skips map images. Run it with `--download-only` after a fresh clone to recreate the local copies. Credits are shown at `/photo-credits`.

## Deployment

- **Backend:** Render, configured by `client-server/render.yaml` and `Procfile`.
- **Frontend:** Vercel, configured by `client/vercel.json` with SPA rewrites.
- Set `VITE_API_URL` on the frontend and `CORS_ORIGINS` on the backend to point at each other.

## Known gaps and open work

- **Clerk secret in history.** An old Clerk secret key is still in this repository's git history. Rotate that key in the Clerk dashboard if it has not been done, then scrub the history.
- **Admin token storage.** Admin tokens are kept in `localStorage`. Moving them to an httpOnly cookie would protect them from XSS.
- **Admin script credentials.** `maintenance/create_admin.py` should read admin credentials from the environment, not from the source file.
- **Writes on page views.** A place view writes a `PlaceView` row on every read. Batch or sample this before heavy traffic.
- **Access data.** Some access values in the facets data are wrong; for example, Rara is listed as reachable by road. Each value has a confidence field, and the UI shows "(inferred)" for low-confidence values.
- **Not built, by design.** Budget estimates and travel-time routing are not built because there is no reliable cost or travel-time data yet. Hotel prices in the source data are mostly placeholders.
- **Translations.** Translation coverage outside English is partial.
