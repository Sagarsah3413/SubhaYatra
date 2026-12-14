# SubhaYatra trip companion — design

Date: 2026-12-14
Status: direction approved by the owner in chat; technical choices delegated to the builder.

## Intent

SubhaYatra becomes the trip companion for independent travellers in Nepal, both foreign
and domestic. It covers what happens before and during a trip, not booking:

1. **Plan:** the existing route planner (`app/planner/`) plus a check against live
   conditions ("can I still do this?").
2. **Trip pack:** one shareable, printable page per trip that also works offline.
3. **Live alerts:** road blockages, landslides, weather and mountain-flight risk on the
   legs of your route.
4. **Trusted local help:** a short directory of verified guides, porters and agencies,
   with referral tracking.

Global hotel and restaurant search and the newsletter are cut.

Why: the owner is a student building a portfolio piece aimed at backend SDE roles, with
real AI beyond calling an LLM API. It must also be something real travellers would use.
The deep, impressive feature is **live alerts**: an ingestion pipeline, a locally
trained extraction model with measured accuracy, and geospatial matching of alerts to
route legs. The other three parts make the product useful and show that live alerts
plug into it.

## Users and problem

- A foreign independent traveller, 5–21 days, often without a Nepali SIM for local apps.
- A domestic traveller (Nepali), often on buses on the same highways.
- The shared pain: trips break on landslides, highway closures and cancelled mountain
  flights. The information exists only in daily news "highway updates" (sourced from
  Nepal Police), the BIPAD disaster portal and weather data, and nobody joins it to
  *your* route.

## Goals

- **G1 Ingestion.** Pull three public sources on a schedule and on demand:
  - BIPAD v1 incidents API: landslide and flood, with coordinates. No key needed.
  - Road-update news articles, from listing pages on kathmandupost.com (national) and
    thehimalayantimes.com (nepal). Fetch politely: User-Agent `SubhaYatraBot/1.0
    (portfolio project)`, at most one request per second, cache by URL.
  - Open-Meteo forecasts for route places and airstrips. No key needed.

  Every source is an adapter with the same interface. Runs are idempotent: alerts are
  deduplicated by a content hash, and each run is logged with counts and errors.
- **G2 Extraction model (the AI piece).** Turn article text into structured road alerts
  `{status, highway, section, places[], published_at, confidence}`:
  - **Sentence status classifier:** classes `blocked`, `one_way`, `resumed`,
    `irrelevant`. TF-IDF word and character n-grams plus logistic regression in
    scikit-learn, trained on a hand-labelled set committed to the repo as
    `ml/road_sentences.csv`, at least 200 real sentences.
  - **Entity linking:** match highway names (with aliases such as "Prithvi Highway"
    and "Prithvi Rajmarga") and places against a gazetteer, using fuzzy matching with
    rapidfuzz. The gazetteer is the 1,057 dataset places plus curated highway corridor
    towns.
  - **Evaluation script:** a held-out split reporting precision, recall and F1 per
    class, plus entity-linking accuracy on the labelled sentences. The numbers are
    written to `ml/REPORT.md` and quoted in the README.
  - The model file is versioned in `ml/`. Extraction runs on CPU in milliseconds.
- **G3 Geospatial matching.** Each road leg of a plan maps to a corridor: a polyline of
  waypoint towns along the real highway. The corridor table covers Prithvi,
  Mugling–Narayangadh, Mahendra (East-West), Siddhartha, Araniko, Pasang Lhamu, BP,
  Beni–Jomsom and Karnali; other legs use a straight line between their ends. An alert
  affects a leg if any of its points lies within 5 km of the corridor, or if it names
  that corridor's highway. Alerts expire 48 h after publication unless restated;
  `resumed` clears earlier alerts for the same section.
- **G4 Flight risk.** For fly-in legs (Lukla, Jomsom, Juphal, Simikot, Talcha,
  Suketar), an explainable risk score per morning, from the Open-Meteo hourly forecast
  for 06:00–11:00 local time:
  - low cloud cover
  - visibility
  - wind gusts
  - precipitation

  Thresholds follow VFR mountain-flight practice. The score is labelled "risk", not a
  prediction, because no cancellation ground truth exists.
- **G5 "Can I still do this?"** `POST /api/conditions/check` takes a plan (the planner
  response) or a saved itinerary id, plus optional start date. It returns:
  - a verdict per leg: `clear`, `caution` or `blocked`
  - the alerts behind each verdict, with source links
  - weather and flight risk for the dates, when they fall within the 7-day forecast
  - suggestions: take the flight alternative when the road is blocked and a flight
    exists, add a buffer day, or reorder stops

  The plan page shows this as a conditions panel and badges on each leg.
- **G6 Saved-trip watch.** After each refresh, saved trips that start within 7 days and
  are hit by a new `blocked` alert get one email through the existing SMTP service. A
  dedupe table stops repeat emails.
- **G7 Trip pack.** A saved trip stores its full plan JSON and an unguessable share
  token. `/trip/<token>` is a printable page with:
  - the day-by-day plan
  - permits and where to get them
  - emergency numbers: Tourist Police 1144, Police 100, Ambulance 102, plus the HRA
    clinics at Pheriche and Manang for high-altitude routes
  - altitude rules
  - a cash budget in NPR, with a note on ATM availability
  - a packing list generated from season, altitude and trek days
  - the latest conditions snapshot

  A service worker caches visited trip packs for offline use. "Download for offline"
  makes that explicit.
- **G8 Local help directory.** A `providers` table: name, kind (guide, porter or
  agency), regions (districts), languages, licence number, verified flag, contact and
  price note.
  - Listed publicly with filters by region and kind; the trip pack shows providers for
    the trip's regions.
  - Only admin-verified providers carry the "verified" badge. Providers apply through
    a form into a pending state that the existing admin moderation handles.
  - Contact clicks go through `POST /api/providers/<id>/contact`, which logs a referral
    (provider, trip token if any, timestamp) and returns the contact. This is the
    future revenue hook.
  - No fabricated providers ship as real: any demo seed is marked `is_sample` and
    hidden in production.
- **G9 Cuts.** Remove the hotel and restaurant search page and endpoints, the
  newsletter archive page, the footer subscribe form, and the newsletter endpoint and
  model. Hotel and restaurant *data* stays, because the planner names stays from it.

## Non-goals

- Booking, payments, live bus or flight schedules.
- Push notifications or a native app. Email and an offline web page are enough.
- LLM-based extraction. Optionally listed in the README as a comparison idea only.
- Translating the UI. Existing i18n stays as it is.

## Anti-goals

- Presenting stale or unverified alerts as current: every alert shows its source, its
  age, and a link to the original article.
- Hammering news sites: polite fetching, caching, and a small page budget per run.
- Fake verified providers.
- Breaking the planner, saved trips or existing tests.

## Constraints

- Deploys to Render with Neon Postgres. The free tier sleeps, so refresh runs from a
  CLI command (`python -m app.conditions.refresh`). Render Cron or GitHub Actions
  schedules it. The check endpoint also refreshes lazily when data is older than 3 h,
  guarded by a database advisory lock on Postgres and a no-op lock on SQLite.
- Tests never touch the network: adapters are tested against recorded fixtures in
  `tests/fixtures/`.
- New Python dependencies: `scikit-learn`, `rapidfuzz`, `beautifulsoup4` (`requests`
  is already present). Nothing heavier: no spaCy, no torch.

## Approaches considered for the core (G2)

1. Hand-written regex rules plus a gazetteer: cheap, but brittle, and not ML.
2. **A trained local classifier plus gazetteer entity linking, with an evaluation
   report (chosen).** Real, measurable ML; runs anywhere; no API cost; shows data
   labelling, training, evaluation and serving.
3. LLM JSON extraction through the existing Cohere key: easiest and possibly most
   accurate, but it is the "just calling an API" the owner wants to avoid, and it is
   non-deterministic and costs money.

## Builder's calls

- Package `app/conditions/`:
  - `sources/` holds the adapters: `bipad.py`, `news.py`, `weather.py`.
  - `extract.py` holds the model, loading and entity linking.
  - `corridors.py` holds the gazetteer and polylines.
  - `match.py` holds alert-to-leg matching and verdicts.
  - `flight.py` holds the flight risk score.
  - `refresh.py` is the CLI and orchestration.
  - `watch.py` sends the saved-trip emails.
- Training code goes in `ml/train_road_model.py` and evaluation in
  `ml/evaluate.py`.
- Routes go in `app/routes/conditions.py` and `app/routes/providers.py`, plus trip-pack
  routes on the itinerary blueprint.
- Frontend:
  - a conditions panel on PlanView
  - a `/trip/:token` pack page
  - a `/help/local` directory page and an apply form
  - `public/sw.js` for offline
- Order of work:
  1. data model and sources
  2. the extraction model
  3. matching, flight risk and the check endpoint
  4. trip pack and offline
  5. directory
  6. watch emails
  7. cuts
  8. README "architecture and AI" section

## Decisions after the builder check (builder's calls unless marked)

- **Existing trips:** the database has 0 saved itineraries, so there is no backfill.
  Schema changes go through Alembic (Flask-Migrate) from now on, so new columns reach
  Neon safely. The first migration stamps the current schema as the baseline.
- **Verdict policy:**
  - `blocked`: a news alert classified `blocked` with confidence ≥ 0.6 that matches
    the leg, published within 48 h, and not cleared by a later `resumed` for the same
    section.
  - `caution`, any of these:
    - a `one_way` alert
    - a `blocked` alert with confidence below 0.6, shown as "unconfirmed"
    - a BIPAD landslide or flood within 5 km of the corridor in the last 72 h
    - forecast rain above 20 mm/day on a travel day
    - high flight risk
  - Only `blocked` sends watch emails.
- **Model bar:** the target is F1 ≥ 0.80 on `blocked` on the held-out split. If it
  falls short: label more sentences, and keep showing `blocked` extractions only as
  `caution`.
- **Newsletter:** remove the model, route and UI. Do not drop the
  `newsletter_subscribers` table; no destructive migration. It stays unused.
- **Providers:**
  - Applying requires Clerk sign-in.
  - The contact endpoint is public but rate-limited per IP (in-memory, 20/hour).
  - Referrals are deduplicated per provider, trip and IP per day, so counts mean
    something.
  - Verification is admin-only.
- **Labelling (owner's decision):** the builder drafts the labels; the owner reviews
  and corrects them. `ml/road_sentences.csv` has the columns `sentence, label,
  labeled_by, reviewed, source_url`. Draft rows carry `labeled_by=draft` and
  `reviewed=0`. The training and evaluation scripts are reproducible, so the model is
  retrained after review. `ml/REPORT.md` states how many rows are reviewed.
