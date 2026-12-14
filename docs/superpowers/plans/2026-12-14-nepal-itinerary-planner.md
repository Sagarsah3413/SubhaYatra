# Nepal-aware itinerary planner Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Plan trips on the server: geographic route order, real transfer legs,
season, altitude, permit and buffer rules, and NPR costs. Show the result in a
rebuilt Itinerary page.

**Architecture:** A pure-Python package `app/planner/` reads the facets JSON and the
dataset CSV and returns a plain dict. A public Flask route
`POST /api/itineraries/plan` wraps it. The React page sends the form, renders the
result, and saves it with the existing CRUD API.

**Tech Stack:** Flask, stdlib only (math, csv, json), unittest; React 19 + Vite +
Tailwind.

**Spec:** `docs/superpowers/specs/2026-12-14-nepal-itinerary-planner-design.md`

## Global Constraints

- No new Python or npm dependencies; no network calls in planning.
- All money in NPR integers; every cost/fee labelled an estimate in the UI.
- Existing `/api/itineraries` CRUD behaviour and `tests/test_itinerary.py` unchanged.
- Traveller groups: `nepali`, `saarc`, `foreign`. Budget tiers: `budget`, `mid`, `luxury`.
  Pace: `relaxed`, `balanced`, `packed`.

## Review Focus

- Unknown or duplicate place ids → ignored and listed in `warnings`, never a 500.
- A place without verified coordinates → still planned. Its leg falls back to the
  district centroid or a default 6 h road leg.
- `days` smaller than the minimum the route needs → the plan is trimmed, with a
  warning saying which stops were dropped.
- No places and no interests → 400 with a clear message.
- Month missing → season checks skipped, no crash.

---

### Task 1: Planner data + routing

**Files:** Create `client-server/app/planner/__init__.py`, `data.py`, `routing.py`;
Test `client-server/tests/test_planner.py`

**Interfaces — Produces:**
- `data.get_place(pid: int) -> dict | None` with keys `id, name, district, province, category, season_months, difficulty, access_type, lat, lon, description, activities: list[str], hotels: list[dict(name, price)], restaurants: list[dict(name, price)], transportation`.
- `data.all_places() -> list[dict]`
- `data.HUBS: dict[str, dict(name, lat, lon)]`: kathmandu, pokhara, chitwan (Sauraha), lumbini (Bhairahawa), biratnagar, nepalgunj, dhangadhi, bhadrapur.
- `routing.leg(a: dict, b: dict) -> dict(mode, hours, km, note, alt_mode|None, alt_hours|None)`
- `routing.order_route(start: dict, stops: list[dict]) -> list[dict]` (nearest neighbour + 2-opt, closed loop; start excluded from return)

- [ ] Tests: `test_leg_ktm_pokhara_uses_curated_table` (mode "tourist bus", hours 7, alt_mode "flight", alt_hours 0.5); `test_leg_fallback_haversine` (hours = km*1.5/30 rounded to 0.5, min 0.5); `test_order_route_no_backtrack` (Ktm start, [Lumbini, Pokhara, Chitwan] → Chitwan, Lumbini, Pokhara or its reverse); `test_get_place_unknown_returns_none`.
- [ ] Implement; Fly-in places use flight (≈0.5 h) from the nearest airport hub plus a note; Trek places add a "trailhead + trek" note.
- [ ] Run `python -m unittest tests.test_planner -v` → PASS; commit.

### Task 2: Rules (season, altitude, permits, costs)

**Files:** Create `client-server/app/planner/rules.py`; extend `tests/test_planner.py`

**Interfaces — Produces:**
- `rules.in_season(place, month:int|None) -> bool|None`
- `rules.is_high_altitude(place) -> bool` (keyword/district list)
- `rules.permits_for(places: list[dict], group: str) -> list[dict(code, name, fee_npr, note)]` (deduplicated; TIMS added once when any ACAP/Langtang/Manaslu/Kanchenjunga/Makalu permit is present and group != nepali)
- `rules.daily_cost(place, tier, group) -> dict(stay, food, local)` NPR
- `rules.leg_cost(leg, tier) -> int` NPR per person

- [ ] Tests: `test_everest_permits_foreign` (contains `sagarmatha` 3000 and `khumbu` 3000, no TIMS); `test_annapurna_foreign_includes_tims`; `test_nepali_pays_less`; `test_month_out_of_season_false`; `test_everest_is_high_altitude`.
- [ ] Implement; run; commit.

### Task 3: Engine + endpoint

**Files:** Create `client-server/app/planner/engine.py`; Modify `client-server/app/routes/itinerary.py`; extend tests.

**Interfaces — Produces:** `engine.build_plan(req: dict) -> dict` raising `ValueError` on bad input. Request:
`{place_ids:[int], interests:[category str], days:int(1–45), month:int|None, start:"kathmandu", pace, tier, group, travellers:int(1–20)}`.
Response: `{title, summary, start, days, month, route:[{id,name,nights}], dailyPlan:[{day, place:{id,name,district,category}, kind:"arrival"|"explore"|"transfer"|"acclimatise"|"buffer"|"return", title, transfer:leg|None, activities:[str], stay:{name,price}|None, eat:{name,price}|None, cost:int}], permits, warnings:[str], tips:[str], costs:{stay,food,local,transport,permits,total,per_person}, inputs}`.

- [ ] Tests: `test_plan_ktm_pokhara_chitwan_7_days` (len(dailyPlan)==7, last day kind "return", costs.total>0); `test_plan_adds_acclimatise_day_for_everest`; `test_plan_flyin_adds_buffer`; `test_plan_trims_when_days_short` (warning mentions dropped stop); `test_plan_interests_only_picks_places`; `test_plan_endpoint_400_on_empty`.
- [ ] Implement:
  - order the route
  - give nights according to pace (relaxed ×1.5, packed ×0.75)
  - a transfer over 5 h takes the day
  - add an acclimatisation day after the first high-altitude stop
  - add one buffer day when the route has a Fly-in stop
  - make the final day a return leg
  - trim the stops furthest from the start until the plan fits
- [ ] Route `POST /itineraries/plan` (no auth) → 200 json / 400 `{error}`; commit.

### Task 4: Frontend planner page

**Files:** Modify `client/src/pages/Itinerary.jsx`, `client/src/pages/itinerary/itineraryEngine.js`, `client/src/services/itineraryService.js`.

**Interfaces — Consumes:** Task 3 response. **Produces:** `itineraryService.planTrip(body)`; `buildItineraryPayload(plan, startDate)` mapping `dailyPlan` → items, with real `start_date`/`end_date` when a start date is set.

- [ ] Form fields:
  - start date (sets the month), or month only
  - days
  - start city
  - pace
  - budget tier
  - traveller group
  - number of people
  - place search and picker (existing list)
  - interest chips (categories)
- [ ] Result:
  - summary strip: days, stops, total and per-person cost
  - route order chips with nights; each stop can be removed, which re-plans
  - warnings box
  - day timeline: transfer leg card with mode, hours and an alternative
  - activities, stay and eat for each day
  - permit table
  - cost breakdown
  - tips
  - save, copy and print buttons
- [ ] Remove the template generator; keep the saved-trips tab working with old and new items.
- [ ] `npm run build` passes; manual check against the running app; commit.
