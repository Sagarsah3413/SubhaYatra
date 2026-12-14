# Honest prices and real treks: design

Date: 2026-12-14. Status: approved in conversation ("yes do that stuffs").

## Intent and why

The owner walked through the app and found the prices misleading. A traveller who budgets from SubhaYatra must not be caught out. The planner should also understand Nepal's terrain and how travel actually works there: a first-time visitor should be able to plan and budget from it.

What was found in the code:

- **Hotel and restaurant prices are placeholders.** All 718 hotels and 512 restaurants share the same six template bands ("Low (~$10–20)", "High (~$90+)", "Mid: $25–$45" and so on). A restaurant "$90+ per person" is absurd for Nepal. `PriceTag` (place detail page) shows them as real prices, and the planner ranks hotels by them.
- **Trip costs are a few hard-coded numbers** (`app/planner/rules.py`):
  - Every domestic flight costs NPR 16,000 for foreigners (×1.5 if ≥1 h). Real fares differ: Kathmandu–Pokhara about USD 90–145, Kathmandu–Lukla about USD 180–260.
  - A "luxury" bus costs NPR 1,500 an hour (NPR 10,500 Kathmandu–Pokhara), which is private-car money.
  - Daily stay, food and local costs use one table for each of three zones, as a single number each.
- **Treks are not modelled.** Everest Base Camp is a single "stop" with 8 nights, reached by flying to Lukla. In reality it is a sequence of 11–13 days of walking between named villages, with acclimatisation days. The 500 m/day rule appears only as a tip.
- **Travel times** come from 13 curated hub pairs. Everything else is straight-line distance × 1.5 at 30 km/h, so trailheads such as Syabrubesi, Besisahar, Nayapul and Manthali get wrong times.

## Goals

1. **No invented prices.** Every amount shown is either a researched range with its source and a "checked" date, or it says "not listed". Remove the fake per-venue prices from what users see.
2. **Trip cost as an honest range.** For each category (stay, food, transport, permits, guide) give a low–high range per person, and say what is included and what is not. No single exact total.
3. **Fares by route and traveller group:**
   - Flights per route: foreigner USD fares and Nepali/SAARC NPR fares.
   - Buses: tourist, deluxe and local, per route.
   - Shared jeeps to trailheads.
   - Foreigner fares are converted at a stated exchange rate.
4. **Lodging and food by region and altitude.** City, Terai and hill rooms are priced by tier. Teahouse rooms and meals are priced by altitude band, because food costs more the higher you go.
5. **Real treks.** When a chosen place belongs to a classic trek, the plan includes that trek's stages: village, sleeping altitude, walking hours, and acclimatisation days where the standard itinerary has them. It also includes the trailhead access leg, guide rules and permits.
6. **Terrain-aware access.** Add curated road segments to trailheads and hill towns, with typical hours and vehicle. Add the seasonal Lukla rule: in peak months, Lukla flights leave from Manthali (Ramechhap), 4–5 h by road from Kathmandu, with early-morning departures.
7. **One dated reference file.** All researched figures live in one module, with sources and a `CHECKED` date, so the owner can update them each season.

## Non-goals

- Live prices, booking, or per-hotel real prices. No public API provides these without a booking partner.
- Changing the venue data in the database. It stays as it is; we stop presenting it as real.
- Full GPS trek routes or maps of trails.
- New treks beyond the curated list below.

## Anti-goals (failure even if it "works")

- A precise-looking number (for example "NPR 84,350") that implies certainty we do not have.
- A plan that walks someone from Lukla to Everest Base Camp in 3 days, or that gains more than 500 m sleeping altitude a day above 3,000 m without a rest day, when the standard itinerary has one.
- Telling a foreigner they can trek solo in a conservation area, or in a restricted area, where a licensed guide is mandatory.
- Figures with no source or date.

## Constraints

- Backend: Flask, with the planner in `app/planner/` (pure Python and unit-tested). Frontend: React 19 and Vite.
- Keep the planner endpoint's request shape backward compatible. The response gains fields; existing fields keep their meaning or are replaced by clearly named range fields that the frontend is updated for.
- Saved itineraries store `plan_json`. Old saved plans have single-number costs, and the UI must still render them.
- Tests run on local SQLite and never on Neon. The conditions feature (`legs[].mode`, the `dailyPlan[].transfer` shape) must keep working.

## Approaches considered

1. **A dated reference module plus range-based costs and curated trek stages (chosen).** All figures sit in `app/planner/reference.py`, a Python module with typed tables, sources and `CHECKED`. The engine computes low/high ranges. Treks are curated stage lists. This is cheap, testable and honest, and the owner can update it by editing one file.
2. **Scrape booking sites for live hotel prices.** Rejected: it breaks terms of service, the data is not reliable, and it is out of proportion for a portfolio project.
3. **Ask an LLM for prices at request time.** Rejected: unverifiable and non-deterministic, and it contradicts goal 1.

## Design

### Reference data (`app/planner/reference.py`)

- `CHECKED = "2026-12"` and `USD_NPR = 142`, the Nepal Rastra Bank rate of roughly NPR 139–145 in December 2025, rounded. The UI states the rate.
- **`FLIGHTS`:** route key (unordered hub pair, or hub–airstrip) → `foreign_usd: (lo, hi)`, `nepali_npr: (lo, hi)`, `minutes`, `source`. SAARC nationals pay the Nepali fare. Routes:

  | Route | Foreign (USD) | Nepali (NPR) | Minutes |
  |---|---|---|---|
  | Kathmandu–Pokhara | 90–145 | 4,000–5,500 | 25 |
  | Kathmandu–Lukla | 180–260 | (researched/marked) | 35 |
  | Manthali–Lukla | 170–215 | | 20 |
  | Pokhara–Jomsom | 110–150 | | 20 |
  | Kathmandu–Bharatpur | | | |
  | Kathmandu–Bhairahawa | | | |
  | Kathmandu–Biratnagar | | | |
  | Kathmandu–Bhadrapur | | | |
  | Kathmandu–Nepalgunj | | | |
  | Kathmandu–Dhangadhi | | | |
  | Nepalgunj–Juphal | | | |
  | Nepalgunj–Simikot | | | |
  | Nepalgunj–Talcha | | | |
  | Biratnagar–Suketar | | | |

  A figure that research could not confirm is entered as a wider range with `"confidence": "low"`, and the UI shows "rough estimate".
- **`ROAD`:** segment key → `vehicle` (tourist bus / deluxe bus / local bus / shared jeep / private jeep), `hours: (lo, hi)`, `fare_npr: (lo, hi)` per seat (private jeep: per vehicle), `foreigner_fare_npr` where it differs, `monsoon_risk: bool`, `source`.
  - Covers the 13 existing hub pairs, using researched fares (Kathmandu–Pokhara tourist bus NPR 1,000–1,600; sofa or VIP NPR 1,600–3,000).
  - Adds trailhead and hill-town segments: Kathmandu–Syabrubesi, Kathmandu–Besisahar, Besisahar–Chame (shared jeep NPR 1,500–2,500), Pokhara–Nayapul, Pokhara–Kande, Pokhara–Jomsom by road, Kathmandu–Manthali, Kathmandu–Jiri, Kathmandu–Bandipur, Kathmandu–Nagarkot, Kathmandu–Dhulikhel, Nepalgunj–Bardiya and Kathmandu–Sauraha.
- **`LODGING`:** `(zone, tier) → npr_per_night: (lo, hi)`, room price for two people (one double room), with zones city / hill / terai / rural. Example: city budget about USD 10–35, mid USD 50–110, luxury USD 120–300, all converted.
- **`TEAHOUSE`:** altitude band (`<2,500`, `2,500–3,500`, `3,500–4,500`, `>4,500` m) → `room_npr: (lo, hi)` and `meals_day_npr: (lo, hi)` (3 meals plus tea). Dal bhat runs NPR 400–600 low and NPR 800–1,400 high. Above about 3,500 m, rooms are cheap but food is expensive.
- **`FOOD_DAY`:** zone and tier → `npr: (lo, hi)` per person, off-trek.
- **`GUIDE`:** licensed guide NPR per day (lo, hi) and porter NPR per day (lo, hi), per group, not per person.
- **`PERMITS`:** moved here from `rules.py`, each with a `source`.
  - Khumbu fee: SAARC NPR 2,000.
  - Each permit gains `guide_required: bool` (true for all conservation areas, national parks other than the Everest/Khumbu exemption, and every restricted area, since 1 April 2023).
  - Uncertain items (Upper Mustang, Manaslu) carry wider notes and `"confidence": "low"`.
- **`SOURCES`:** a list of `{id, title, url, checked}`. Every table entry references a source id.

### Treks (`app/planner/treks.py`)

- `TREKS`: id → `name`, `region`, `match` (name keywords and place ids that trigger it), `access_in` and `access_out` (a road segment or flight key from the trailhead to a hub), `stages` [(village, sleep_alt_m, walk_hours, kind)], where kind is `walk`, `acclimatise` or `side_trip`. It also has `max_alt_m`, `permits` (codes), `guide_required`, `best_months`, `min_days` (stages count) and `source`.
- Curated list, using standard published itineraries:
  - Everest Base Camp (Lukla in and out, 12 stages, two acclimatisation days at Namche and Dingboche)
  - Gokyo Lakes
  - Annapurna Base Camp (Nayapul or Kande in, via Ghandruk and Chhomrong)
  - Poon Hill (Ghorepani)
  - Mardi Himal
  - Annapurna Circuit (jeep to Chame, over Thorong La, out via Jomsom)
  - Langtang Valley (Syabrubesi)
  - Manaslu Circuit (restricted)
  - Upper Mustang (restricted, by jeep or on foot from Jomsom)
  - Rara Lake (Talcha airstrip)
- **Planner behaviour:**
  - When a chosen place matches a trek, that stop becomes a trek block. The access leg goes to the trailhead, then one plan day per stage with the village, altitude and hours, then the exit leg.
  - The trek's stages are fixed and never compressed. Pace does not shrink a trek; `relaxed` adds one extra acclimatisation day at the highest acclimatisation village.
  - If the requested days cannot fit the trek plus getting there and back, raise the existing "needs at least N days" error, naming the trek.
  - A trek in a month outside `best_months` gets a warning, not a refusal.
- **Altitude check:** a validator asserts that every curated trek satisfies the rule "above 3,000 m, no more than 500 m sleeping-altitude gain a day without an acclimatisation day within every 1,000 m gained", allowing for the standard exceptions the source itineraries carry. This is a unit test over the table, so a bad edit fails CI.

### Costs as ranges (engine)

- **Per day:** `cost: {lo, hi}` per person. `cost_parts` holds `{stay, food, local, transport, guide}`, each `{lo, hi}`.
  - **Stay:** a double room split between 2, or the full room for a solo traveller. Ranges come from `LODGING` or `TEAHOUSE` by the stage's sleeping altitude.
  - **Transport:** route fare by traveller group from `FLIGHTS` or `ROAD`. Foreigner USD is converted at `USD_NPR`. Private jeeps are split by the number of travellers.
  - **Guide and porter:** included only on trek days where `guide_required`, or where the user chose a guide (a new optional request flag, `guide: bool`, defaulting to true when any trek is guide-required). Split per person by travellers.
- **Plan level:** `costs: {stay, food, local, transport, permits, guide, per_person, total}`, each `{lo, hi}`, plus `currency: "NPR"`, `usd_npr`, `checked`, `includes` (list), `excludes` (international flights, insurance, tips, gear, visa) and `sources` (the source ids used).
- **Permits:** fixed fees, so lo equals hi.
- **Back-compatibility:** the frontend renders `{lo, hi}` objects and falls back to plain numbers for older saved plans.

### Venue prices (frontend and API)

- Place detail and venue lists stop showing `price_range`. They show "Price not listed" plus "Typical here: NPR X–Y a night (checked Dec 2026)" from `GET /api/planner/typical-prices?district=…&lat=…&lon=…`, or from the place payload. Restaurants show a typical meal range.
- The planner's `_stay` stops ranking by fake price. It names a generic stay type for the zone and tier ("Tea house lodge", "Mid-range hotel"), with the range.
- `PriceTag` is replaced by `TypicalPrice`, and `utils/price.js` is removed where it becomes unused.

### Routing

- `routing.leg` consults the `ROAD` segments (hub or trailhead pairs) before the distance fallback, and fills `hours` (the midpoint for scheduling) and `hours_range`.
- The fallback's speed varies by terrain: hill roads 20 km/h, Terai highways 40 km/h, decided by the latitude band or the hub. This is the builder's call within that rule.
- **Lukla:** from March to May and September to November, the Kathmandu–Lukla leg becomes road to Manthali (4–5 h, departing around 02:00) plus the Manthali–Lukla flight, with a note.
- Monsoon (June to September): legs on segments with `monsoon_risk` get a warning line.

### UI

- **Plan view:**
  - Each day shows a cost range.
  - Trek days show the village, "Sleep at 3,440 m" and the walking hours.
  - The cost panel shows ranges by category, the includes and excludes lists, the exchange rate, "Prices checked Dec 2026" and a "Sources" disclosure listing titles and links.
  - The guide requirement shows as a callout on trek blocks.
- **Trip pack:** same ranges, and the trek stages appear in the day list.

## Left to the builder

- Exact table values within the researched ranges.
- Where research found nothing reliable, the builder uses a wider range marked `confidence: "low"` and says so in its source note. The builder never invents a narrow number.
- The terrain speed bands.
- Component structure.

## Owner action after build

Review `app/planner/reference.py` and `treks.py`, the values and sources, before relying on them publicly. Fees and fares change each season.

## Calls made after the builder review (owner can overrule)

1. **Traveller group.**
   - Fares and permits differ by group.
   - Lodging, food and teahouse ranges are the same for every group, because a room costs what it costs.
   - The licensed-guide rule applies to foreign trekkers, SAARC nationals included, and never to Nepali citizens.
2. **Tier on treks.**
   - `TEAHOUSE` has `budget` (basic room, shared toilet) and `mid` (attached bathroom) room ranges.
   - `luxury` uses a "premium lodge" range only below 4,000 m on the Everest and Annapurna trails. Elsewhere it falls back to `mid`, with a note.
   - Meals are the same across tiers.
3. **Guide and porter.**
   - For foreigners on a guide-required trek, the guide is always included. `guide: false` is ignored and the plan gets a warning that says why.
   - For Nepali travellers, a guide is optional and off by default.
   - Porter: an optional `porter: bool`, default false, at one porter per 2 travellers.
   - Guide and porter costs are per group, split evenly per person.
4. **Trek matching.**
   - Each trek lists explicit place ids from the dataset, plus name keywords that apply only within the trek's own districts. This avoids false positives such as a "Poon Hill" hotel elsewhere.
   - Several chosen places on one trek collapse into one trek block.
   - Two different treks run one after the other.
   - For route ordering, a trek block sits at its trailhead's location.
5. **Day counts.**
   - A trek's minimum is access days + stages + exit days, including the Manthali road day and a spare flight day after Lukla.
   - The "needs at least N days" error uses that full number.
   - `relaxed` adds its extra acclimatisation day only when spare days exist. It never raises the minimum.
6. **Lukla rule.**
   - The season is decided by the leg's own date, in both directions.
   - With no start date, the leg says "Kathmandu or Manthali (Ramechhap) depending on season" and uses the Manthali timing, since the trip is most likely in peak season.
   - Exiting Lukla keeps one spare day for weather, as fly-in exits do today.
7. **Saved-plan contract.**
   - Existing numeric fields stay, as midpoints rounded to NPR 500, so older readers keep working: `dailyPlan[].cost`, `dailyPlan[].cost_parts`, and `costs.{stay, food, local, transport, permits, per_person, total}`.
   - New range fields are added: `dailyPlan[].cost_range {lo, hi}`, `dailyPlan[].cost_parts_range`, and `costs.range` = `{stay, food, local, transport, permits, guide, per_person, total}`, each `{lo, hi}`.
   - Also added: `costs.usd_npr`, `costs.checked`, `costs.includes`, `costs.excludes` and `costs.sources`.
   - The UI shows ranges whenever they exist. For older saved plans it shows the old number labelled "estimate (older plan)".
8. **Typical prices.**
   - There is no new endpoint. The place detail payload gains `typical_prices: {stay_night: {lo, hi}, meal: {lo, hi}, checked, source}`.
   - `price_range` stays in the API for admin use. The public UI stops showing it everywhere (the builder greps for every use).
9. **Where the values come from.** The values come from the research done for this design: 2025–26 travel guides and operator pages, NRB exchange-rate news, and the Kathmandu Post and Himalayan Times on the guide rule and Manthali flights. Each value is recorded with its source URL. Gaps become wider ranges marked `confidence: "low"`. No narrow invented numbers.
