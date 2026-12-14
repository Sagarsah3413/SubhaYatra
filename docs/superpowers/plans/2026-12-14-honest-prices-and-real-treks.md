# Honest Prices and Real Treks Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Replace invented prices with sourced, dated price ranges, and make the planner lay out real treks stage by stage, with terrain-aware travel times.

**Architecture:**
- A single dated reference module holds every researched figure with its source.
- A pricing module turns it into `(lo, hi)` ranges.
- A treks module holds curated stage lists.
- The engine expands matched places into trek blocks and emits range costs next to the old numeric fields.
- The frontend shows ranges, trek stages and sources, and drops fake per-venue prices.

**Tech Stack:**
- Backend: Flask, pure-Python planner (`client-server/app/planner/`), unittest.
- Frontend: React 19, Vite, vitest.

**Spec:** `docs/superpowers/specs/2026-12-14-honest-prices-and-real-treks-design.md`. Its "Calls made after the builder review" section is binding.

## Global Constraints

- Every amount shown is a range with a source and `CHECKED = "2026-12"`, or "not listed". Never show a narrow invented number.
- `USD_NPR = 142`, and the UI states it.
- Low-confidence entries carry `"confidence": "low"`, and the UI labels them "rough estimate".
- Keep the old numeric fields (`dailyPlan[].cost`, `cost_parts`, `costs.{stay,food,local,transport,permits,per_person,total}`) as midpoints rounded to NPR 500.
- Add the range fields from spec call 7.
- The `/api/planner/plan` request stays backward compatible. New optional fields: `treks: [str]`, `guide: bool`, `porter: bool`.
- The licensed-guide rule applies to `foreign` and `saarc` travellers, never to `nepali`. For foreign/SAARC travellers on a guide-required trek, `guide: false` is ignored with a warning.
- Above 3,000 m, no curated trek gains more than 500 m sleeping altitude in a day, except where the table marks a standard exception.
- The conditions feature's plan shape (`start`, `dailyPlan[].place`, `dailyPlan[].transfer.{from,to,mode,hours,alt_mode,alt_hours}`) must keep working.
- Tests run on local SQLite (`DATABASE_URL=` blank) and never against Neon. Commit by pathspec with the trailer `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.

## Review Focus

- **Trip too short for a trek:** a 6-day trip with Everest Base Camp gives a 400 that names the trek and the full day count, not a squashed trek. Test: `test_trek_too_short_names_trek` (Task 5).
- **Nepali traveller on a guide-required trek:** no guide cost and no guide warning. Test: `test_nepali_on_guided_trek_has_no_guide_cost` (Task 5).
- **Old saved plan with numeric costs:** the plan view and trip pack render the old number as "estimate (older plan)" without crashing. Test: `formatCost handles legacy number` (Task 7).
- **Solo traveller:** the room is not split, so per-person stay is double a pair's share. Test: `test_solo_pays_whole_room` (Task 2).
- **Plan with no month that includes Lukla:** the leg uses Manthali timing and its note mentions both airports. Test: `test_lukla_without_month_assumes_manthali` (Task 3).

---

### Task 1: Dated reference data

**Files:**
- Create: `client-server/app/planner/reference.py`
- Modify: `client-server/app/planner/rules.py`. `PERMITS`, `TIMS` and `TIMS_REGIONS` are imported from `reference`; `rules` keeps exporting the same names.
- Test: `client-server/tests/test_planner_reference.py`

**Interfaces:**
- Produces:
  - `CHECKED: str`, `USD_NPR: int`.
  - `SOURCES: dict[str, {title, url}]`.
  - `FLIGHTS: dict[frozenset[str], {foreign_usd:(lo,hi), nepali_npr:(lo,hi), minutes:int, source:str, confidence?:str}]`. Keys are place keys: hub keys plus `"lukla"`, `"manthali"`, `"jomsom"`, `"juphal"`, `"simikot"`, `"talcha"` and `"suketar"`.
  - `ROAD: dict[frozenset[str], {vehicle, hours:(lo,hi), fare_npr:(lo,hi), foreigner_fare_npr?:(lo,hi), per:"seat"|"vehicle", monsoon_risk:bool, source}]`.
  - `TRAILHEADS: dict[str, {name, lat, lon}]`, covering syabrubesi, besisahar, chame, nayapul, kande, manthali, jiri, jomsom, lukla and talcha.
  - `LODGING: dict[zone, dict[tier, (lo,hi)]]`, NPR per room per night. Zones are city, hill, terai and rural.
  - `TEAHOUSE: list[{max_alt:int, room:{budget:(lo,hi), mid:(lo,hi), luxury?:(lo,hi)}, meals_day:(lo,hi)}]`, ascending by altitude band. `luxury` appears only on bands below 4000.
  - `FOOD_DAY: dict[zone, dict[tier,(lo,hi)]]`.
  - `GUIDE_DAY: (lo,hi)` and `PORTER_DAY: (lo,hi)`.
  - `PERMITS` (the existing shape plus `guide_required: bool`, `source`, optional `confidence`), `TIMS` and `TIMS_REGIONS`.

- [ ] **Step 1: Write the failing tests.**
  - `test_every_entry_has_known_source`: every FLIGHTS, ROAD, PERMITS and TIMS entry's `source` is in `SOURCES`.
  - `test_ranges_are_ordered`: `lo <= hi` and `lo > 0` for every tuple range in every table (permits are fixed fees).
  - `test_pinned_values`:
    - Kathmandu–Pokhara flight `foreign_usd == (90, 145)` and `nepali_npr == (4000, 5500)`.
    - Kathmandu–Pokhara road `fare_npr[0] >= 1000` and `fare_npr[1] <= 3000`.
    - `USD_NPR == 142` and `CHECKED == "2026-12"`.
    - Khumbu permit `fee["saarc"] == 2000`.
  - `test_guide_rule`: `PERMITS["sagarmatha"]["guide_required"] is False`, `PERMITS["khumbu"]["guide_required"] is False`, `PERMITS["acap"]["guide_required"] is True`, `PERMITS["manaslu"]["guide_required"] is True`.
  - `test_teahouse_food_rises_with_altitude`: `meals_day` lo values do not decrease band by band.
  - `test_rules_still_exports_permits`: `rules.PERMITS is reference.PERMITS`.
- [ ] **Step 2: Run the tests.** `cd client-server && .venv/Scripts/python -m unittest tests.test_planner_reference`. Expected: ImportError.
- [ ] **Step 3: Create `reference.py`** from the spec's research.
  - Flight routes: the 14 in the spec table.
  - Road segments: the 13 existing curated pairs, plus kathmandu–syabrubesi, kathmandu–besisahar, besisahar–chame, pokhara–nayapul, pokhara–kande, pokhara–jomsom, kathmandu–manthali, kathmandu–jiri, kathmandu–bandipur, kathmandu–nagarkot, kathmandu–dhulikhel, nepalgunj–bardiya and kathmandu–chitwan.
  - Add bandipur, nagarkot, dhulikhel and bardiya to `TRAILHEADS` as points.
  - Figures research did not confirm get wide ranges and `confidence: "low"`.
  - Move `PERMITS`, `TIMS` and `TIMS_REGIONS` here and set the Khumbu SAARC fee to 2000.
- [ ] **Step 4: Run the tests.** The same command, plus `tests.test_planner`. Expected: OK.
- [ ] **Step 5: Commit.** `feat(planner): dated reference data with sources`.

### Task 2: Pricing ranges

**Files:**
- Create: `client-server/app/planner/pricing.py`
- Test: `client-server/tests/test_planner_pricing.py`

**Interfaces:**
- Consumes: `reference.*` (Task 1).
- Produces:
  - `Range = tuple[int, int]`.
  - `add(*ranges) -> Range` and `scale(r, k) -> Range`.
  - `mid(r) -> int`: the midpoint, rounded to the nearest 500.
  - `zone(place) -> "city"|"hill"|"terai"|"rural"`.
  - `stay(place, tier, travellers, alt_m=None) -> Range`: per person per night. Teahouse ranges when `alt_m` is set, otherwise `LODGING`. A double room shared by 2; solo pays the whole room. Odd groups: `ceil(n/2)` rooms divided by n.
  - `food(place, tier, alt_m=None) -> Range`: per person per day.
  - `fare(leg, group, tier, travellers) -> Range | None`: per person, looked up by `leg["route_key"]` (a frozenset). Foreign USD × `USD_NPR`. `per:"vehicle"` is divided by travellers. Returns None when the route is unknown.
  - `fallback_fare(leg, tier) -> Range`: used when `fare` is None. A km-based local-bus or jeep range from the leg's km, marked low confidence.
  - `guide(days, travellers) -> Range` and `porter(days, travellers) -> Range`: per person, with one porter per 2 travellers.
  - `typical_prices(place) -> {stay_night:Range, meal:Range, checked, source}`.

- [ ] **Step 1: Write the failing tests.**
  - `test_solo_pays_whole_room`: `stay(city_place, "mid", 1) == LODGING["city"]["mid"]` and `stay(city_place, "mid", 2)` is half of it.
  - `test_teahouse_used_with_altitude`: `stay(p, "budget", 2, alt_m=4900)` uses the band at or above 4900.
  - `test_luxury_falls_back_above_4000`: `stay(p, "luxury", 2, alt_m=4400) == stay(p, "mid", 2, alt_m=4400)`.
  - `test_foreign_flight_converted`: the Kathmandu–Pokhara foreign fare `== (90*142, 145*142)`. Nepali and SAARC get `nepali_npr`.
  - `test_private_jeep_split`: a `per:"vehicle"` segment's fare for 4 travellers is a quarter of the fare for 1.
  - `test_mid_rounds_to_500`: `mid((1000, 2200)) == 1500`.
  - `test_guide_split_per_person`: `guide(10, 2) == scale(GUIDE_DAY, 10/2)`.
- [ ] **Step 2: Run.** `tests.test_planner_pricing`. Expected: ImportError.
- [ ] **Step 3: Implement `pricing.py`.**
  - `zone`: mountain-altitude places use the teahouse path through `alt_m`.
  - Districts in the Terai list are `terai` (bara, parsa, chitwan, nawalparasi, rupandehi, kapilvastu, dang, banke, bardiya, kailali, kanchanpur, jhapa, morang, sunsari, saptari, siraha, dhanusha, mahottari, sarlahi, rautahat).
  - City districts as in `rules.CITY_DISTRICTS`, minus chitwan, rupandehi and morang, are `city`.
  - Hill towns (category Natural/Village/Cultural, not in the Terai) are `hill`. Everything else is `rural`.
- [ ] **Step 4: Run.** Expected: OK.
- [ ] **Step 5: Commit.** `feat(planner): price ranges from reference data`.

### Task 3: Terrain-aware routing and the Lukla season rule

**Files:**
- Modify: `client-server/app/planner/routing.py`
- Test: `client-server/tests/test_planner.py` (new tests in `RoutingTests`)

**Interfaces:**
- Consumes: `reference.ROAD`, `FLIGHTS`, `TRAILHEADS` (Task 1).
- Produces:
  - `leg(a, b, month=None)`. All existing keys stay, plus:
    - `route_key: frozenset | None`
    - `hours_range: (lo, hi)`
    - `monsoon_risk: bool`
    - `legs: list[dict]`, the sub-legs for a multi-part journey such as Kathmandu → Manthali → Lukla, each with the same keys. `hours` is the sum.
  - `segment(a_key, b_key, month=None) -> dict`: a transfer between two named reference points (hub or trailhead keys), used by treks.
  - `LUKLA_MANTHALI_MONTHS = {3, 4, 5, 9, 10, 11}`.

- [ ] **Step 1: Write the failing tests.**
  - `test_segment_uses_reference_road`: `segment("kathmandu", "syabrubesi")["hours_range"] == reference.ROAD[frozenset({"kathmandu","syabrubesi"})]["hours"]`.
  - `test_lukla_peak_month_goes_via_manthali`: `segment("kathmandu", "lukla", month=10)` has 2 sub-legs (road to Manthali, then a flight), and its `note` mentions "Manthali".
  - `test_lukla_off_month_flies_from_kathmandu`: month 1 gives one flight sub-leg.
  - `test_lukla_without_month_assumes_manthali`: month None gives Manthali timing, and the note mentions both "Kathmandu" and "Manthali".
  - `test_fallback_speed_is_slower_in_hills`: two points 100 km apart in the hills (latitude above 27.8, not Terai) give more hours than two Terai points 100 km apart.
  - `test_existing_leg_keys_kept`: `leg(ktm, pokhara)` still has `mode`, `hours`, `alt_mode`, `alt_hours`, `from` and `to`.
- [ ] **Step 2: Run.** `tests.test_planner`. Expected: the new tests fail.
- [ ] **Step 3: Implement.**
  - `segment` looks up `ROAD` and `FLIGHTS` by frozenset key.
  - `leg` uses `segment` when both ends map to a reference key (hub within `HUB_RADIUS_KM`, or a trailhead within 10 km). Otherwise it uses the fallback.
  - Fallback speed: 20 km/h when either end is in the hills (not a Terai district and latitude ≥ 27.8), otherwise 40 km/h.
  - Curated hours become the midpoint of `hours_range`.
- [ ] **Step 4: Run.** `tests.test_planner tests.test_conditions_check`. Expected: OK.
- [ ] **Step 5: Commit.** `feat(planner): terrain-aware road times and Lukla season rule`.

### Task 4: Curated treks

**Files:**
- Create: `client-server/app/planner/treks.py`
- Test: `client-server/tests/test_planner_treks.py`

**Interfaces:**
- Consumes: `reference.TRAILHEADS`, `PERMITS` (Task 1).
- Produces:
  - `TREKS: dict[str, {name, region, place_ids:set[int], keywords:tuple, districts:tuple, access_in:(from_key,to_key), access_out:(from_key,to_key), stages:list[{village, alt, hours, kind}], permits:tuple, guide_required:bool, best_months:set, source, altitude_exceptions:set[int]}]`. `kind` is one of `walk`, `acclimatise` or `side_trip`.
  - The ids: `ebc`, `gokyo`, `abc`, `poon_hill`, `mardi`, `annapurna_circuit`, `langtang`, `manaslu`, `upper_mustang` and `rara`.
  - Place ids: ebc {1, 50}, gokyo {49}, langtang {415, 474, 476, 603}, annapurna_circuit {796}, upper_mustang {800}, rara {962}.
  - `match(places) -> dict[trek_id, list[place]]`: by `place_ids` first, then by keyword only when `place["district"]` is in `districts`.
  - `altitude_problems(trek_id) -> list[str]`: empty when valid.
  - `summary() -> list[{id, name, region, days, max_alt, guide_required}]`.

- [ ] **Step 1: Write the failing tests.**
  - `test_all_treks_pass_altitude_rule`: `altitude_problems(t) == []` for every trek.
  - `test_ebc_has_two_acclimatisation_days`: the EBC stages have 2 stages with kind `acclimatise` (Namche and Dingboche), and the max `alt` is ≥ 5,100 m.
  - `test_match_by_id_and_district_keyword`:
    - Place id 50 matches `ebc`.
    - A fake place `{"id": 99999, "name": "Poon Hill View Hotel", "district": "kathmandu"}` matches nothing.
    - `{"id": 99998, "name": "Poon Hill", "district": "myagdi"}` matches `poon_hill`.
  - `test_guide_required_follows_permits`: `TREKS["ebc"]["guide_required"] is False`, `TREKS["abc"]["guide_required"] is True`, `TREKS["manaslu"]["guide_required"] is True`.
  - `test_access_keys_exist`: every `access_in` and `access_out` key is a hub key or a `TRAILHEADS` key.
- [ ] **Step 2: Run.** `tests.test_planner_treks`. Expected: ImportError.
- [ ] **Step 3: Implement `treks.py`** with standard published stage lists.
  - EBC: Lukla 2,860 → Phakding 2,610 → Namche 3,440 → Namche (acclimatise) → Tengboche 3,860 → Dingboche 4,410 → Dingboche (acclimatise) → Lobuche 4,940 → Gorak Shep 5,164 (EBC side trip) → Pheriche 4,371 (Kala Patthar at dawn) → Namche → Lukla.
  - The others follow their standard published itineraries.
  - `altitude_problems` flags a stage above 3,000 m whose sleeping gain over the previous night is greater than 500 m, unless its index is in `altitude_exceptions` (for example, Namche, a standard +830 m day).
- [ ] **Step 4: Run.** Expected: OK.
- [ ] **Step 5: Commit.** `feat(planner): curated trek stages with altitude check`.

### Task 5: Engine with trek blocks, range costs, guide and porter

**Files:**
- Modify: `client-server/app/planner/engine.py`, `client-server/app/routes/planner.py` (or wherever the planner blueprint lives; add `GET /api/planner/treks` returning `treks.summary()`)
- Test: `client-server/tests/test_planner.py` (`EngineTests`, `PlanEndpointTests`)

**Interfaces:**
- Consumes: Tasks 2, 3 and 4.
- Produces, as plan response additions:
  - `dailyPlan[]`: `cost_range`, `cost_parts_range` (keys stay, food, local, transport, guide), plus `trek: {id, name, stage, alt, hours, kind} | None`.
  - `costs.range`: keys stay, food, local, transport, permits, guide, per_person and total.
  - `costs`: `usd_npr`, `checked`, `includes`, `excludes`, `sources: [{id,title,url}]`, `low_confidence: bool`.
  - `treks: [{id, name, guide_required, max_alt}]`.
  - `inputs` gains `treks`, `guide` and `porter`.
  - The old numeric fields are kept, as `pricing.mid` of the ranges.

- [ ] **Step 1: Write the failing tests.**
  - `test_ebc_plan_has_stage_days`: `place_ids=[1]`, days 18, foreign, month 10.
    - Consecutive days have `trek.id == "ebc"`, with stages in order and their `alt` values.
    - A Manthali sub-leg exists.
  - `test_trek_too_short_names_trek`: `place_ids=[1]`, days 6 raises a `ValueError` whose message contains "Everest Base Camp" and a number ≥ 14.
  - `test_relaxed_adds_acclimatisation_only_with_spare_days`:
    - At the minimum day count, relaxed equals balanced in acclimatise days.
    - With 3 spare days, relaxed has one more.
  - `test_trek_by_id_without_place`: `treks=["abc"]`, days 12 gives a plan with `trek.id == "abc"` days.
  - `test_nepali_on_guided_trek_has_no_guide_cost`: `treks=["abc"]` with group nepali gives `costs.range.guide == [0, 0]` (or `(0, 0)`) and no warning containing "guide".
  - `test_foreign_guide_false_ignored_with_warning`: `treks=["abc"]`, foreign, `guide=False` gives a guide range above 0 and a warning containing "licensed guide".
  - `test_costs_are_ranges_with_sources`: every `costs.range` value has lo ≤ hi, `costs.checked == "2026-12"`, `costs.sources` is non-empty, and `costs.per_person == pricing.mid(costs.range.per_person)`.
  - `test_stay_no_longer_ranked_by_fake_price`: `dailyPlan[].stay` has no `price` key with a `$` value.
  - `test_treks_endpoint_lists_curated`: `GET /api/planner/treks` returns 200 with 10 items, each with an `id`.
  - Update the existing tests whose day counts or modes change because of real trek stages. Each such change is a ledger ruling.
- [ ] **Step 2: Run.** `tests.test_planner`. Expected: the new tests fail.
- [ ] **Step 3: Implement in `engine.py`.**
  - Parse `treks` (list of known ids, max 3), `guide` and `porter`.
  - Matched places are replaced by one trek block per trek, placed at the access-in trailhead for routing.
  - A trek block's days are the access-in leg day, then one day per stage (plus one relaxed acclimatisation day when spare days allow), then the access-out leg day, then a spare flight day when access-out is a flight.
  - `_fit` treats a trek block's day count as fixed; only non-trek stops shrink.
  - Costs per day:
    - Stay and food come from `pricing` with the stage altitude on trek days.
    - Transport comes from `fare` or `fallback_fare`.
    - Guide and porter apply on trek days when required or requested.
    - Permits come from the trek's permits plus `rules.permits_for` for the other places.
  - Monsoon: in months 6–9, each leg with `monsoon_risk` adds a warning naming the road.
  - `includes`: lodging, meals, local transport, listed transfers, permits, and the guide or porter when included. `excludes`: international flights, travel insurance, tips, trekking gear, visa fee.
- [ ] **Step 4: Run.** `tests.test_planner tests.test_trip_pack tests.test_conditions_check`. Expected: OK.
- [ ] **Step 5: Commit.** `feat(planner): real trek stages and range costs`.

### Task 6: Typical prices instead of fake venue prices

**Files:**
- Modify: `client-server/app/routes/places.py` (the place detail payload gains `typical_prices` via `pricing.typical_prices`)
- Create: `client/src/components/TypicalPrice.jsx`
- Delete: `client/src/components/PriceTag.jsx`, and `client/src/utils/price.js` if unused
- Modify: every public-UI use of `price_range` (find them with `grep -rn "price_range\|PriceTag\|parsePriceRange" client/src`); admin pages keep it
- Test: `client-server/tests/test_typical_prices.py`, `client/src/__tests__/typicalPrice.test.js`

**Interfaces:**
- Consumes: `pricing.typical_prices(place)` (Task 2).
- Produces: `formatNprRange(range) -> string` in `client/src/utils/money.js`, for example `"NPR 3,000–6,500"`. Task 7 uses it too.

- [ ] **Step 1: Write the failing tests.**
  - Backend `test_place_detail_has_typical_prices`: the place detail response has `typical_prices.stay_night` with lo ≤ hi, and `checked == "2026-12"`.
  - vitest: `formatNprRange([3000, 6500]) === 'NPR 3,000–6,500'`, `formatNprRange([2000, 2000]) === 'NPR 2,000'`, and `formatNprRange(null) === 'not listed'`.
- [ ] **Step 2: Run both.** Expected: fail.
- [ ] **Step 3: Implement.**
  - `TypicalPrice` shows "Price not listed. Typical here: NPR X–Y a night (checked Dec 2026)". Restaurants show "a meal".
  - Replace the `PriceTag` uses.
- [ ] **Step 4: Run** the backend test, `npx vitest run`, and `npx eslint` on the changed files. Expected: OK.
- [ ] **Step 5: Commit.** `feat: typical price ranges replace placeholder venue prices`.

### Task 7: Plan view, planner form and trip pack

**Files:**
- Modify: `client/src/pages/itinerary/PlanView.jsx`, `PlannerForm.jsx`, `itineraryEngine.js` (or the service that calls `/api/planner/plan`), and `client/src/pages/TripPack.jsx`
- Modify: `client/src/utils/money.js` (add `formatCost`)
- Test: `client/src/__tests__/money.test.js`

**Interfaces:**
- Consumes: the Task 5 response fields, and `formatNprRange` (Task 6).
- Produces: `formatCost(rangeOrNumber) -> {text, legacy:boolean}`.

- [ ] **Step 1: Write the failing tests.**
  - `formatCost([90000, 120000])` returns `{text: 'NPR 90,000–120,000', legacy: false}`.
  - `formatCost handles legacy number`: `formatCost(84350)` returns `{text: 'NPR 84,500', legacy: true}`.
- [ ] **Step 2: Run** `npx vitest run src/__tests__/money.test.js`. Expected: fail.
- [ ] **Step 3: Implement.**
  - **Plan view:**
    - Days show `cost_range` (falling back to the legacy number with "estimate (older plan)").
    - Trek days show the village, "Sleep at N m", walking hours and an acclimatisation badge.
    - The cost panel shows ranges by category, includes and excludes, "1 USD = NPR 142", "Prices checked Dec 2026", a "rough estimate" note when `low_confidence` is set, and a "Sources" `<details>` list.
    - A guide callout appears when a trek requires one.
  - **Planner form:** a "Treks" multi-select from `GET /api/planner/treks` (name, days, max altitude), a "Licensed guide" toggle shown for Nepali travellers only (otherwise text says a guide is required where it applies), and a "Porter" toggle.
  - **Trip pack:** same ranges and trek stage lines.
- [ ] **Step 4: Run** `npx vitest run`, `npx eslint` on the changed files, and `npm run build`. Browser-check one EBC plan, one Pokhara–Chitwan plan, and an old saved plan. Expected: OK, no console errors.
- [ ] **Step 5: Commit.** `feat(itinerary): ranges, trek stages and sources in the plan view`.

### Task 8: README and final verification

**Files:**
- Modify: `README.md`. Replace the "Hotel prices in the source data are mostly placeholders" line. Add a "Prices and treks" section: where the figures live (`app/planner/reference.py`, `treks.py`), `CHECKED`, how to update them each season, and the guide rule.

- [ ] **Step 1:** Edit the README.
- [ ] **Step 2:** Run the full backend suite, `npx vitest run`, `npm run build`, and `DATABASE_URL= FLASK_APP=app.app:create_app flask db check`. Expected: all OK, no drift.
- [ ] **Step 3: Commit.** `docs: prices and treks reference`.
