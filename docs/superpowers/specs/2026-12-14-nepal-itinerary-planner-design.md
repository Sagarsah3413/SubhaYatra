# Nepal-aware itinerary planner — design

Date: 2026-12-14
Status: approved by the project owner in chat ("yes … do complete the job")

## Intent

The current planner (`client/src/pages/itinerary/itineraryEngine.js`) runs only in the
browser and fills every stop with the same template. It visits stops in the order they
were clicked, ignores travel time between them, and ignores season, altitude, permits
and access mode. Its budget is a label, not an amount. The goal is a planner that plans
the way travel in Nepal works, using data the project already has for 1,057
destinations: verified coordinates, best months, difficulty, access type
(Road / Road+Hike / Trek / Fly-in), district, province, and hotels and restaurants.

## Goals

- The backend builds the plan: `POST /api/itineraries/plan`. It is deterministic and
  needs no network or API keys.
- Route order follows geography: start city first, then nearest neighbour, then 2-opt,
  ending back at the start. No criss-crossing.
- Every move between stops is a real transfer leg with a mode and an estimated time.
  Known hub legs (for example Kathmandu–Pokhara, a 7 h tourist bus or a 25 min flight)
  come from a curated table. Other legs come from haversine distance × 1.5 (winding
  roads) at an average speed of about 30 km/h. Long legs use up a day of the trip.
- Season check against the travel month: warn when the month is outside a place's
  `season_months`. Add a general monsoon warning for June–August when the route has
  Trek, Road+Hike or Fly-in stops.
- Altitude safety: high-altitude places (curated list of keywords and districts) get an
  extra acclimatisation day and an AMS note.
- A buffer day when the route has a Fly-in stop (Lukla, Jomsom and similar flights are
  often delayed by weather).
- Permits: a curated rule table keyed on district or keyword (Sagarmatha, ACAP,
  Langtang, Chitwan NP, Bardiya, Rara, Shey Phoksundo, Kanchenjunga, Makalu-Barun,
  Manaslu RAP, Upper Mustang RAP, TIMS). Fees in NPR for each traveller group: Nepali,
  SAARC or foreign. Every fee is labelled "approx., verify".
- Cost in NPR for each day: stay, food, local transport, plus the transfer legs and
  permits. Tiers are budget, mid and luxury. Totals cover the trip and each person.
- Each day shows the place, its activities from the dataset, and named hotel and
  restaurant suggestions from the dataset when they exist.
- Frontend: a new input form (month, days, start city, pace, budget tier, traveller
  group, number of people, places or interests). Results show a timeline of days with
  transfer legs, warnings, permits, a cost breakdown and the route order. The user can
  reorder or remove stops and re-plan. Saving keeps the existing endpoint and also
  stores real dates.
- An "interests only" mode: when no places are picked, the backend chooses up to N
  well-rated, in-season, reachable places that match the chosen categories, near the
  start city.

## Non-goals

- Live prices, live bus or flight schedules, booking.
- A map tile view (needs a map library; the route list is enough for now).
- Changing the AI chat or recommendation pages.

## Anti-goals

- Presenting invented numbers as exact. Every cost and fee is shown as an estimate.
- Breaking saved itineraries or the existing CRUD API.

## Approaches considered

1. **Backend planning service (chosen).** Pure Python module plus one endpoint. Unit
   testable, uses the server-side dataset directly, and keeps the browser light.
2. Keep planning in the browser. The browser would have to download all 1,057 records
   and duplicate logic. Rejected.
3. LLM-generated plans (Cohere is already wired in). Not deterministic, may invent
   facts, and needs a key. Rejected as the core; could polish text later.

## Builder's calls

- Module `client-server/app/planner/` (`data.py`, `routing.py`, `rules.py`,
  `engine.py`). Route `app/routes/itinerary.py` gains `/itineraries/plan` (public, no
  auth, since planning reads no user data).
- Tests: `tests/test_planner.py` (stdlib unittest, matching existing suites).
- Frontend: rewrite `pages/Itinerary.jsx` around the backend result. Keep the
  saved-trips tab and service calls. Delete the template generator from
  `itineraryEngine.js` but keep `buildItineraryPayload`, adapted to the new shape.
