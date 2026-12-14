# Trip companion Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Live route conditions, from three public sources and a locally trained
extraction model, matched to plan legs. Plus a shareable offline trip pack, a verified
local-help directory with referrals, and cuts to off-focus features.

**Architecture:** A new `app/conditions/` package holds source adapters, extraction,
corridor matching, flight risk, refresh and watch emails. Results are stored in new
tables through Alembic migrations. Flask blueprints `conditions` and `providers`
expose them; the React plan view, the trip-pack page and the directory page consume
them.

**Tech Stack:** Flask, SQLAlchemy, Flask-Migrate/Alembic, scikit-learn, rapidfuzz,
beautifulsoup4, requests, unittest; React 19 + Vite + Tailwind.

**Spec:** `docs/superpowers/specs/2026-12-14-trip-companion-design.md`

## Global Constraints

- Tests never use the network. Adapters parse recorded fixtures in
  `client-server/tests/fixtures/`.
- Polite fetching: User-Agent `SubhaYatraBot/1.0 (portfolio project)`, at most 1
  request per second, at most 8 articles per news source per run.
- Verdicts `clear` | `caution` | `blocked`, using the policy in the spec's "Decisions"
  section. News alerts expire after 48 h, BIPAD incidents after 72 h. Confidence below
  0.6 → `caution`, labelled "unconfirmed".
- Every alert shown to users carries its source name, URL and age.
- No destructive migrations: the `newsletter_subscribers` table stays.
- New dependencies, and only these: `scikit-learn`, `rapidfuzz`, `beautifulsoup4`,
  `Flask-Migrate`.

## Review Focus

- A source that is down or returns changed HTML → the run logs an error for that
  source; the other sources still store; the check endpoint still answers from cached
  data.
- A plan dated more than 7 days ahead → there is no weather or flight forecast; the
  check says "forecast available from <date>" and evaluates road alerts only.
- A `resumed` sentence for the same section after a `blocked` → the leg becomes
  `clear`, not `blocked`.
- A share token that is guessed or unknown → 404 with no data leak; private trips are
  never reachable by id through the pack route.
- The contact endpoint hit repeatedly → the 21st call within an hour from one IP gets
  429; referrals are counted once per provider, trip and IP per day.

---

### Task 1: Migrations baseline and condition tables

**Files:**
- Create: `client-server/migrations/` (via `flask db init`), `client-server/app/conditions/__init__.py`, `client-server/app/conditions/models.py`
- Modify: `client-server/app/app.py` (init `Migrate`), `client-server/requirements.txt`
- Test: `client-server/tests/test_conditions_models.py`

**Interfaces — Produces:**
- `SourceRun(id, source:str, started_at, finished_at, fetched:int, stored:int, error:str|None)`
- `RoadAlert(id, source, url, published_at, status, highway:str|None, section:str, lat:float|None, lon:float|None, confidence:float, sentence:str, content_hash:str unique, expires_at)`
- `WeatherSnapshot(id, key:str, lat, lon, fetched_at, payload:JSON text)` where key is `"<lat>,<lon>"` rounded to 2 dp
- `AlertNotice(id, itinerary_id, alert_id, sent_at)` with a unique pair constraint
- `Itinerary` gains `plan_json:Text|None` and `share_token:String(32) unique|None`

- [ ] Tests:
  - `test_alert_hash_unique`: inserting a duplicate `content_hash` raises IntegrityError.
  - `test_itinerary_has_share_token_column`.
- [ ] Implement the models.
- [ ] Run `flask db init`, then `flask db migrate -m baseline+conditions`, then review
  the generated script. It must only add tables and columns, never drop anything.
- [ ] Run `flask db upgrade` against local SQLite. Keep `db.create_all()` for tests only.
- [ ] Run the tests (PASS), then commit.

### Task 2: Source adapters (BIPAD, news, weather)

**Files:**
- Create: `app/conditions/sources/{__init__,bipad,news,weather,http}.py`
- Test: `tests/test_condition_sources.py`
- Fixtures: `tests/fixtures/bipad_incidents.json`, `ktp_national.html`, `ktp_article.html`, `ht_nepal.html`, `openmeteo_lukla.json`. Record them once with curl, then trim.

**Interfaces — Produces:**
- `http.get(url, *, params=None) -> requests.Response`: polite fetch with UA, 1 rps throttle, 15 s timeout.
- `bipad.parse(payload: dict) -> list[dict(source="bipad", url, published_at, hazard, lat, lon, title)]`; `bipad.fetch(days=3) -> same`.
- `news.article_links(html, base) -> list[str]`: filtered to road topics with the title or slug regex `highway|road|landslide|blocked|obstruct|traffic`.
- `news.article(html) -> dict(title, published_at, sentences:list[str])`.
- `news.fetch() -> list[dict(url, published_at, sentences)]`.
- `weather.parse(payload) -> dict(hours:list[dict(time, cloud_low, visibility_m, gust_kmh, precip_mm)])`; `weather.fetch(lat, lon, days=7)`.

- [ ] Write the tests against the fixtures:
  - BIPAD parses coordinates as `lon,lat` → `lat`/`lon` swapped correctly.
  - The news listing yields only road-topic links.
  - The article sentence split drops boilerplate (subscribe/share lines).
  - Weather parses 24 h.
- [ ] Run (FAIL), implement, run (PASS), commit.

### Task 3: Labelled dataset, training and evaluation

**Files:**
- Create:
  - `client-server/ml/collect_sentences.py`, which pulls road articles and writes candidate sentences.
  - `ml/road_sentences.csv`, at least 200 rows with columns `sentence,label,labeled_by,reviewed,source_url`; labels drafted, `labeled_by=draft`, `reviewed=0`.
  - `ml/train_road_model.py`
  - `ml/evaluate.py`
  - `ml/road_model.joblib`
  - `ml/REPORT.md`
- Test: `tests/test_road_model.py`

**Interfaces — Produces:** `train(csv_path) -> Pipeline` (a FeatureUnion of word
1-2-gram and char 3-5-gram TF-IDF, then LogisticRegression with
`class_weight="balanced"`); `evaluate(csv_path) -> dict(per_class, macro_f1,
blocked_f1, n_rows, n_reviewed)`, using a stratified 25% hold-out with
`random_state=42`.

- [ ] Collect sentences from at least 12 real road-update articles (Kathmandu Post and
  Himalayan Times, 2025–2026), then draft the labels.
- [ ] Tests:
  - `test_model_predicts_obvious_cases`: "The Prithvi Highway is completely blocked at
    Krishnabhir" → `blocked`; "Traffic has resumed along the BP Highway" → `resumed`;
    "The prime minister met the delegation" → `irrelevant`.
  - `test_dataset_has_all_classes_and_200_rows`.
- [ ] Train and evaluate, then write REPORT.md with the per-class table and the reviewed
  count. Target `blocked` F1 ≥ 0.80; if it falls short, add rows and retrain.
- [ ] Commit, including the joblib model.

### Task 4: Extraction and corridors

**Files:** Create `app/conditions/extract.py`, `app/conditions/corridors.py`;
Test `tests/test_extract.py`

**Interfaces — Produces:**
- `corridors.CORRIDORS: dict[str, dict(name, aliases:list[str], points:list[(lat,lon,town)])]` for `prithvi, mugling_narayangadh, mahendra, siddhartha, araniko, pasang_lhamu, bp, beni_jomsom, karnali`.
- `corridors.gazetteer() -> dict[str, (lat, lon)]`: corridor towns plus the 1,057 dataset places, with keys lowercased.
- `corridors.corridor_for_leg(a:dict, b:dict) -> list[(lat,lon)]`: the polyline. It uses the hub-pair table, e.g. Kathmandu–Pokhara → prithvi; Kathmandu–Chitwan → prithvi + mugling_narayangadh. Otherwise a straight line.
- `corridors.distance_to_polyline_km(lat, lon, poly) -> float`
- `extract.classify(sentence) -> (label:str, confidence:float)`
- `extract.link(sentence) -> dict(highway:str|None, places:list[(name,lat,lon)])`: rapidfuzz `partial_ratio ≥ 88` against aliases and gazetteer names of 4 or more characters.
- `extract.alerts_from_article(article) -> list[dict]`: one per non-irrelevant sentence, with `content_hash = sha1(url + sentence)`.

- [ ] Tests:
  - `link("blocked at Krishnabhir on the Prithvi Highway")` → highway `prithvi`, and a place near (27.80, 84.83).
  - `distance_to_polyline_km` is 0 on a vertex and > 50 for Biratnagar against prithvi.
  - The article fixture yields at least 1 `blocked` alert with coordinates.
- [ ] Run (FAIL), implement, run (PASS), commit.

### Task 5: Matching, flight risk, refresh, check endpoint

**Files:**
- Create: `app/conditions/match.py`, `flight.py`, `refresh.py` (including a `__main__` CLI), `app/routes/conditions.py`
- Modify: `app/app.py` (register the blueprint at `/api`)
- Test: `tests/test_conditions_check.py`

**Interfaces — Produces:**
- `flight.risk(hours) -> dict(level:"low"|"medium"|"high", reasons:list[str])`, from the 06:00–11:00 hours. `high` if any of these: `cloud_low` ≥ 70, visibility < 5000, gust > 40, precip ≥ 2. `medium` if any of these: `cloud_low` ≥ 40, visibility < 8000, gust > 25.
- `match.leg_verdict(leg_poly, alerts, now) -> dict(verdict, alerts:list)`: applies the spec's policy (5 km buffer, highway name match, expiry, `resumed` clears).
- `match.check_plan(plan:dict, start_date:date|None, now) -> dict(verdict, legs:[{day, from, to, mode, verdict, alerts, weather, flight}], suggestions:list[str], data_age_minutes:int, forecast_from:date|None)`
- `refresh.run(sources=("bipad","news","weather_hubs")) -> list[SourceRun]`: one source failing does not stop the others. `refresh.ensure_fresh(max_age_h=3)` takes a lock.
- `POST /api/conditions/check {plan | itinerary_id, start_date?}` → 200 check dict, or 400.
- `GET /api/conditions/alerts?hours=48` lists active alerts.
- `GET /api/conditions/status` gives the last run per source.

- [ ] Tests:
  - `test_blocked_news_alert_blocks_matching_leg`
  - `test_low_confidence_is_caution_unconfirmed`
  - `test_resumed_clears_blocked`
  - `test_bipad_landslide_within_5km_is_caution`
  - `test_far_alert_ignored`
  - `test_expired_alert_ignored`
  - `test_blocked_road_suggests_flight_when_available`
  - `test_flight_risk_high_on_low_cloud`
  - `test_check_without_forecast_window_reports_forecast_from`
  - `test_refresh_survives_one_source_failing` (monkeypatch an adapter to raise)
  - `test_check_endpoint_400_on_bad_body`
- [ ] Implement, run (PASS), commit.

### Task 6: Trip pack + share token + offline

**Files:**
- Modify: `app/routes/itinerary.py`, `app/models.py` (`to_dict` includes `share_token` for the owner only)
- Create:
  - `app/conditions/pack.py`, providing `packing_list(plan) -> list[str]`, `cash_note(plan) -> str` and `EMERGENCY` constants
  - `client/src/pages/TripPack.jsx`
  - `client/public/sw.js`
- Modify:
  - `client/src/App.jsx`: add the route `/trip/:token`
  - `client/src/main.jsx`: register the service worker in production
  - `client/src/pages/itinerary/PlanView.jsx`: add the conditions panel and leg badges
  - `client/src/pages/Itinerary.jsx`: save `plan_json`
- Test: `tests/test_trip_pack.py`

**Interfaces — Produces:**
- Create and update accept `plan_json` (an object, stored as text). Creating a trip
  generates `share_token = secrets.token_urlsafe(16)`.
- `GET /api/trips/<token>` → `{title, plan, permits, packing, cash_note, emergency, conditions}`
  or 404. It works for private trips too, because the token is the secret.
- `POST /api/itineraries/<id>/share-token` (owner) regenerates the token.

- [ ] Tests:
  - `test_pack_by_token`
  - `test_unknown_token_404`
  - `test_packing_list_has_down_jacket_above_3000m_and_rain_gear_in_monsoon`
  - `test_token_not_in_public_itinerary_dict`
- [ ] Frontend: the pack page has `@media print` styles and a "Save for offline" button
  that tells the service worker to cache the page and the API response.
- [ ] `sw.js` caches `/trip/*` pages and `/api/trips/*` responses, network-first with a
  cache fallback.
- [ ] Run vitest, the build, the Python tests; commit.

### Task 7: Local help directory + referrals

**Files:**
- Create: `app/routes/providers.py`, models `Provider` and `Referral` (with migration), `client/src/pages/LocalHelp.jsx`
- Modify: the admin moderation list (verify toggle), `App.jsx` (route `/local-help`), the Header nav
- Test: `tests/test_providers.py`

**Interfaces — Produces:**
- `Provider(id, name, kind:"guide"|"porter"|"agency", districts:text csv, languages, licence_no, phone, email, website, price_note, verified:bool, status:"pending"|"approved"|"rejected", is_sample:bool, clerk_id)`
- `Referral(id, provider_id, trip_token|None, ip_hash, day, created_at)`, unique on (provider_id, trip_token, ip_hash, day)
- `GET /api/providers?district=&kind=` lists approved providers and hides `is_sample`
  when `FLASK_ENV=production`. Contact fields are not included.
- `POST /api/providers` (Clerk) creates a pending provider.
- `POST /api/providers/<id>/contact {trip_token?}` → contact fields, and records a referral.
- `PATCH /api/admin/providers/<id>` (admin) sets `verified` and `status`.

- [ ] Tests:
  - `test_list_hides_contacts_and_pending`
  - `test_apply_requires_login`
  - `test_contact_records_referral_once_per_day`
  - `test_contact_rate_limited_after_20_per_hour`
  - `test_only_admin_can_verify`
- [ ] Implement, plus a minimal page with filters, a "Verified" badge, an apply form
  and a reveal-contact button. Commit.

### Task 8: Saved-trip watch emails

**Files:** Create `app/conditions/watch.py`; modify `app/email_service.py` (add
`send_email(to, subject, body)`) and `refresh.py` (call the watch after a run);
Test `tests/test_watch.py`

**Interfaces — Produces:** `watch.notify(now, send=email_service.send_email) -> int`
(emails sent): for saved trips starting within 7 days with a `blocked` leg from an
alert not yet in AlertNotice.

- [ ] Tests:
  - `test_notifies_once_per_alert`
  - `test_ignores_trips_starting_later_than_7_days`
  - `test_no_email_for_caution`
- [ ] Implement, run, commit.

### Task 9: Cuts + README

**Files:**
- Delete:
  - `client/src/pages/SearchResultPageNew.jsx`, the route `/searchresult`
  - `client/src/pages/NewsletterArchive.jsx`, the route
  - the footer subscribe form
  - the newsletter endpoints in `users.py`
  - the `Newsletter` model class (keep the table)
  - hotel and restaurant branches in `routes/search.py`
- Modify:
  - `SearchBar.jsx`: navigate to `/explore?q=`
  - Footer and Help links
  - `README.md`: an "Architecture and AI" section with a pipeline diagram, model
    metrics quoted from `ml/REPORT.md`, and the refresh cron command
- Test: the existing suites, plus `test_search_has_no_hotel_results`.

- [ ] Remove, run all suites, run the build, commit.
