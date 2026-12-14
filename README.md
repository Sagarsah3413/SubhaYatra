# SubhaYatra

A trip companion for independent travellers in Nepal, foreign and domestic. Plan a route around the month you travel, then check whether you can still do it: SubhaYatra reads live road-block reports, rainfall and mountain-airstrip weather, and marks each travel day as clear, caution or blocked. Take the plan with you as a trip pack that works offline, and find a local guide, porter or agency when you need one.

## What's in it

| Area | Where |
|---|---|
| Home: season hero, "Good to go in {month}", access modes | `client/src/App.jsx`, `client/src/components/home/` |
| Explorer: filter 1,057 places by month, difficulty, province and access | `/explore`, `client/src/pages/explorer/` |
| Province guide: places, season chart and access mix per province | `/provinces`, `client/src/pages/ExploreNepal.jsx` |
| Place pages, similar places, reviews | `client/src/pages/PlaceDetailView.jsx` |
| Day-by-day itinerary, saved per signed-in user | `/itinerary`, `client/src/pages/itinerary/` |
| Live conditions on the plan: a verdict per travel day, with the reports behind it | `client/src/pages/itinerary/ConditionsPanel.jsx`, `client-server/app/conditions/` |
| Trip pack: shareable, printable, works offline; packing list, cash and emergency numbers | `/trip/:token`, `client/src/pages/TripPack.jsx`, `client/public/sw.js` |
| Road-block emails for saved trips starting within 7 days | `client-server/app/conditions/watch.py` |
| Local help: guides, porters and agencies, with admin moderation and referral counts | `/local-help`, `client/src/pages/LocalHelp.jsx` |
| AI travel assistant (Cohere, proxied by the backend) with chat history | `/chat`, `client/src/pages/ChatPage.jsx` |
| Festivals and Nepali calendar (header), saved places, admin dashboard | `client/src/components/header/`, `/wishlist`, `/admin/dashboard` |

**Stack:**
- **Frontend:** React 19, Vite 7, Tailwind CSS 4 (design tokens in `client/src/index.css`), React Router 7, Clerk, Leaflet.
- **Backend:** Flask, SQLAlchemy and Alembic. Postgres (Neon) in production through `DATABASE_URL`; SQLite (`client-server/tourism.db`) locally and in tests.
- **ML:** scikit-learn (TF-IDF and logistic regression), rapidfuzz for place matching.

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
| `SMTP_SERVER`, `SMTP_PORT`, `SENDER_EMAIL`, `SENDER_PASSWORD` | for emails | Contact form and road-block emails. With no password set, no email is sent. |
| `APP_URL` | for emails | Frontend URL used in trip-pack links inside emails, for example `https://subhayatra.vercel.app`. |
| `DATABASE_URL` | in production | Postgres connection string. Leave it empty to use local SQLite. |
| `CONDITIONS_AUTO_REFRESH=0` | optional | Stops the server refreshing conditions on its own when data is older than 3 hours. |
| `WATCH_EMAILS=0` | optional | Refresh conditions without sending road-block emails. |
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

## Prices and treks

The trip planner never shows a single invented price. Every cost is a per-person range in Nepali rupees, with the date it was checked and its sources.

- **Where the figures live.** `client-server/app/planner/reference.py` holds every researched figure, each with its source:
  - flight and road fares by route;
  - road times;
  - hotel and teahouse rates by area and altitude;
  - meals, guide and porter day rates;
  - permit fees.
- **The treks.** `client-server/app/planner/treks.py` lists 10 classic treks stage by stage: Everest Base Camp, Gokyo, Annapurna Base Camp, Poon Hill, Mardi Himal, Annapurna Circuit, Langtang, Manaslu, Upper Mustang and Rara. Each stage gives the village, its sleeping altitude, the walking hours and any rest days.
  - A test checks that no stage above 3,000 m climbs more than 500 m in sleeping altitude, except the long days every published itinerary shares.
- **Checked date and exchange rate.** `CHECKED` is the month the figures were last checked (now `2026-12`). `USD_NPR` is the exchange rate used for fares that foreigners pay in dollars (now 142). The plan view and place pages show both.
- **Updating them each season.**
  1. Before each main season (March and September), re-check the entries marked `confidence: "low"` or with source `estimate`. Check the permit fees and the Lukla, Jomsom and Kathmandu–Pokhara fares first.
  2. Update the values and sources.
  3. Bump `CHECKED`.
  4. Run `python -m unittest tests.test_planner_reference tests.test_planner_treks tests.test_planner`.
- **Guide rule.** Since April 2023, foreign and SAARC trekkers must hire a licensed guide in national parks, conservation areas and restricted areas. The Everest (Khumbu) region is exempt, and the rule does not apply to Nepali citizens.
  - The planner adds the guide cost where the rule applies and ignores a request to leave it out. Nepali travellers can add a guide or porter if they want one.
- **Lukla flights.** In the peak months (March to May and September to November), and when no month is chosen, plans route Lukla flights through Manthali (Ramechhap), 4 to 5 hours by road from Kathmandu.
- **Place pages.** The dataset's prices for each hotel and restaurant are placeholders, so place pages show the typical range for the area instead: "Price not listed. Typical here: …".
- **API.** `GET /api/itineraries/treks` lists the treks. `POST /api/itineraries/plan` also accepts `treks`, `guide` and `porter`. Plans keep the older single-number cost fields as midpoints, so older clients and saved plans still work.

## Architecture and AI

The feature that carries the project is the answer to one question: **can I still do this trip?**

```
 Kathmandu Post / Himalayan Times      BIPAD disaster portal         Open-Meteo forecast
   road-update articles                  landslide + flood incidents    hourly, per hub + airstrip
          |                                      |                              |
   sentence split                                |                              |
   road-status classifier  (TF-IDF + LR)         |                              |
   highway + place linking (gazetteer, fuzzy)    |                              |
   snap to corridor polyline                     snap to corridor               |
          |                                      |                              |
          +------------------ road_alerts -------+         weather_snapshots ---+
                                   |                               |
                         match.check_plan(plan, start_date)  <-----+
                                   |
             per travel day: clear / caution / blocked, the reports behind it,
             rain and flight risk, and a suggested alternative (fly, wait, reroute)
                                   |
        PlanView panel      Trip pack (/trip/:token, offline)      watch.py emails
```

- **Ingestion** (`app/conditions/refresh.py`): each source runs on its own and records a `source_runs` row, so one failing source never stops the others. Fetching is polite: one request per second per host, with an identifying user agent.
- **Road-status classifier** (`ml/`): reads one news sentence and labels it `blocked`, `one_way`, `resumed` or `irrelevant`. It uses word 1–2-grams plus character 3–5-grams, so spellings such as Muglin/Mugling still match. Trained on 589 sentences from 37 real articles. Stratified 5-fold CV: **blocked F1 0.818, macro F1 0.815**, against a keyword baseline of 0.791 and 0.770. Single hold-out: blocked F1 0.745. Full numbers and the error analysis are in `ml/REPORT.md`.
- **Entity linking and geometry** (`app/conditions/extract.py`, `corridors.py`): finds the highway and place in a sentence, carries the highway from the headline when the sentence omits it, and snaps the alert to one of nine corridor polylines. Short names need a whole-word match, and fuzzy matching applies only to curated names of 8 or more characters, so common words never become places.
- **Verdict policy** (`app/conditions/match.py`):
  - **Blocked:** a news report on the leg's corridor, confidence of at least 0.6 and no older than 48 hours.
  - **Caution:** one-way traffic, a timed closure, a low-confidence or older report, a BIPAD incident within 5 km, rain over 20 mm a day, or high flight risk at a mountain airstrip (low cloud, visibility, gusts or rain during the 06:00–11:00 flying window).
  - **Clears an alert:** a later `resumed` report on the same highway within 5 km.
  - **Far-off legs:** a leg more than 7 days away is never marked blocked, because a report that old will not hold.
- **Trip pack**: a share token gives read-only access to the plan with fresh conditions. A service worker caches it, so it opens without signal on the trail.
- **Watch** (`app/conditions/watch.py`): after each refresh, owners of saved trips starting within 7 days get one email for each new blocking report on their route.

Refresh conditions from a cron job, or let the server do it on its own when the data is older than 3 hours:

```bash
cd client-server
python -m app.conditions.refresh
```

Retrain and re-evaluate the classifier after editing `ml/road_sentences.csv`:

```bash
python -m ml.train_road_model
python -m ml.evaluate
```

## Deployment

- **Backend:** Render, configured by `client-server/render.yaml` and `Procfile`. The start command runs `flask db upgrade` before gunicorn, so new migrations apply on deploy. A database created before Alembic (by `create_all`) has no `alembic_version` table: stamp it once with `FLASK_APP=app.app:create_app flask db stamp 0eb113a88895`, then run `flask db upgrade`. `maintenance/migrate_to_postgres.py` stamps the copies it makes, so the Neon copy needs only the upgrade.
- **Frontend:** Vercel, configured by `client/vercel.json` with SPA rewrites.
- Set `VITE_API_URL` on the frontend and `CORS_ORIGINS` on the backend to point at each other.

## Known gaps and open work

- **Clerk secret in history.** An old Clerk secret key is still in this repository's git history. Rotate that key in the Clerk dashboard if it has not been done, then scrub the history.
- **Admin token storage.** Admin tokens are kept in `localStorage`. Moving them to an httpOnly cookie would protect them from XSS.
- **Admin script credentials.** `maintenance/create_admin.py` should read admin credentials from the environment, not from the source file.
- **Writes on page views.** A place view writes a `PlaceView` row on every read. Batch or sample this before heavy traffic.
- **Access data.** Some access values in the facets data are wrong; for example, Rara is listed as reachable by road. Each value has a confidence field, and the UI shows "(inferred)" for low-confidence values.
- **Price figures need upkeep.** Plan costs come from the dated tables in `reference.py` (see Prices and treks). Several entries are marked as rough estimates and need checking each season. Hotel and restaurant search was cut; the old tables are still in the database.
- **Classifier labels.** The road-status training labels are drafts awaiting the owner's review. See `client-server/ml/REPORT.md`.
- **Local help listings.** The directory starts empty in production. Sample providers (`maintenance/seed_sample_providers.py`) are for local demos only and are hidden when `FLASK_ENV=production`.
- **Translations.** Translation coverage outside English is partial.
