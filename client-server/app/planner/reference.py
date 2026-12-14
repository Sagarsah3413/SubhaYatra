"""Researched travel prices, fees and access points for Nepal, with sources.

Every figure the planner shows comes from here. Values are ranges because
fares and room prices vary by season, operator and bargaining. Entries marked
"confidence": "low" could not be confirmed from a dated source and are scaled
from comparable sourced routes; the UI labels them "rough estimate".

Update each season: change the figures, their `source`, and CHECKED.
"""

CHECKED = "2026-12"
# Nepal Rastra Bank, Dec 2025: about NPR 139-145 per USD. Rounded.
USD_NPR = 142

SOURCES = {
    "fx_nrb": {"title": "Ekantipur: US dollar nears NPR 145 (NRB rates), Dec 2025",
               "url": "https://ekantipur.com/business/2025/12/16/en/the-value-of-the-us-dollar-reached-almost-145-rupees-13-31.html"},
    "flights_hr": {"title": "Himalayan Recreation: domestic flights in Nepal, routes and fares",
                   "url": "https://www.himalayanrecreation.com/blog/domestic-flights-in-nepal"},
    "flights_tt": {"title": "Trek and Tour Nepal: domestic flights for trekkers, 2026 guide",
                   "url": "https://www.trekandtournepal.com/guides/domestic-flights-nepal-trekkers"},
    "flight_ktm_pkr_np": {"title": "Mountain Flight Nepal: Kathmandu-Pokhara flight 2026 (Nepali fares)",
                          "url": "https://www.mountainflightnepal.com/flight/kathmandu-to-pokhara-flight"},
    "bus_ktm_pkr": {"title": "GoMyGo: Kathmandu to Pokhara bus guide 2025",
                    "url": "https://blogs.gomygo.com/kathmandu-to-pokhara-bus-guide-2025/"},
    "ac_cost": {"title": "Excellent Trek: Annapurna Circuit cost in NPR/USD/INR",
                "url": "https://excellenttrek.com/annapurna-circuit-trek-cost-transparent-breakdown-in-npr-usd-inr/"},
    "manthali": {"title": "Onlinekhabar: Manthali-Lukla flight operation",
                 "url": "https://english.onlinekhabar.com/manthali-lukla-flights-operation.html"},
    "hotels_agg": {"title": "Budget Your Trip: Nepal average hotel costs by type",
                   "url": "https://www.budgetyourtrip.com/hotels/nepal-NP"},
    "ebc_teahouse": {"title": "Himalayan Hero: Everest Base Camp trek cost guide (teahouse rooms)",
                     "url": "https://himalayanhero.com/blog/everest-base-camp-trek-detailed-cost-guide"},
    "ebc_food_npr": {"title": "Himalaya Trails: what the EBC trek actually costs (meals in NPR)",
                     "url": "https://himalaya-trails.pages.dev/blog/everest-base-camp-cost"},
    "guide_cost": {"title": "Nomad Adventure Treks: EBC trek cost breakdown (guide and porter)",
                   "url": "https://www.nomadadventuretreks.com/blog/everest-base-camp-trek-cost-breakdown"},
    "permits_2026": {"title": "Annapurna Trekking: Nepal trekking permits 2026 (TIMS, ACAP, restricted areas)",
                     "url": "https://annapurnatrekking.com/blog/nepal-trekking-permits-guide"},
    "guide_rule": {"title": "Kathmandu Post: Nepal ends solo trekking era, Everest region an exception (2023)",
                   "url": "https://kathmandupost.com/money/2023/03/14/nepal-ends-solo-trekking-era-everest-region-is-an-exception"},
    "trek_gokyo": {"title": "kimkim: Gokyo Lakes trek itinerary",
                   "url": "https://kimkim.com/c/gokyo-lakes-trek"},
    "trek_abc": {"title": "Intrepid Travel: Annapurna Base Camp trek itinerary",
                 "url": "https://www.intrepidtravel.com/en/nepal/annapurna-base-camp-trek-174664"},
    "trek_poon": {"title": "kimkim: Ghorepani Poon Hill trek, 7 days",
                  "url": "https://www.kimkim.com/c/ghorepani-poon-hill-trek-7-days"},
    "trek_mardi": {"title": "Stingy Nomads: Mardi Himal trek itinerary",
                   "url": "https://stingynomads.com/mardi-himal-trek-itinerary-nepal/"},
    "trek_langtang": {"title": "kimkim: Langtang trek, 10 days",
                      "url": "https://www.kimkim.com/c/langtang-trek-10-days"},
    "trek_manaslu": {"title": "Follow Alice: Manaslu Circuit day-by-day itinerary",
                     "url": "https://followalice.com/knowledge/manaslu-circuit-trek-route-a-detailed-day-by-day-itinerary"},
    "trek_mustang": {"title": "kimkim: Upper Mustang trek",
                     "url": "https://kimkim.com/c/upper-mustang-trek"},
    "trek_rara": {"title": "Shepherd Holidays: Rara Lake trek itinerary in 6 days",
                  "url": "https://www.shepherdholidays.com/blog/rara-lake-trek-itinerary"},
    "daily_costs": {"title": "Budget Your Trip: Nepal travel costs (meals and local transport per day)",
                    "url": "https://www.budgetyourtrip.com/nepal"},
    "estimate": {"title": "SubhaYatra estimate scaled from the sourced routes above; verify locally",
                 "url": "https://github.com/Sagarsah3413/SubhaYatra/blob/main/client-server/app/planner/reference.py"},
}


def _k(a, b):
    return frozenset({a, b})


# Access points that are not hubs: trailheads, airstrips and hill towns.
TRAILHEADS = {
    "syabrubesi": {"name": "Syabrubesi", "lat": 28.1610, "lon": 85.3450},
    "besisahar":  {"name": "Besisahar", "lat": 28.2320, "lon": 84.3780},
    "chame":      {"name": "Chame", "lat": 28.5530, "lon": 84.2400},
    "nayapul":    {"name": "Nayapul", "lat": 28.2660, "lon": 83.7650},
    "kande":      {"name": "Kande", "lat": 28.2930, "lon": 83.8150},
    "manthali":   {"name": "Manthali (Ramechhap airport)", "lat": 27.3960, "lon": 86.0600},
    "jiri":       {"name": "Jiri", "lat": 27.6330, "lon": 86.2310},
    "jomsom":     {"name": "Jomsom", "lat": 28.7810, "lon": 83.7230},
    "lukla":      {"name": "Lukla", "lat": 27.6870, "lon": 86.7310},
    "talcha":     {"name": "Talcha airstrip (Rara)", "lat": 29.5630, "lon": 82.1580},
    "juphal":     {"name": "Juphal", "lat": 28.9670, "lon": 82.8190},
    "simikot":    {"name": "Simikot", "lat": 29.9710, "lon": 81.8190},
    "suketar":    {"name": "Suketar (Taplejung)", "lat": 27.3550, "lon": 87.6650},
    "bandipur":   {"name": "Bandipur", "lat": 27.9370, "lon": 84.4080},
    "nagarkot":   {"name": "Nagarkot", "lat": 27.7150, "lon": 85.5200},
    "dhulikhel":  {"name": "Dhulikhel", "lat": 27.6200, "lon": 85.5560},
    "bardiya":    {"name": "Bardiya (Thakurdwara)", "lat": 28.3920, "lon": 81.2520},
    "kagbeni":    {"name": "Kagbeni", "lat": 28.8380, "lon": 83.7850},
    "dharapani":  {"name": "Dharapani (Manaslu exit)", "lat": 28.5260, "lon": 84.3570},
    "machhakhola": {"name": "Machha Khola (Manaslu start)", "lat": 28.2520, "lon": 84.8960},
}

# One-way domestic flights. Foreigners pay USD fares; Nepali and SAARC
# nationals pay the NPR fare.
FLIGHTS = {
    _k("kathmandu", "pokhara"):   {"foreign_usd": (90, 145), "nepali_npr": (4000, 5500), "minutes": 25, "source": "flights_hr"},
    _k("kathmandu", "lukla"):     {"foreign_usd": (180, 260), "nepali_npr": (9000, 14000), "minutes": 35, "source": "flights_tt", "confidence": "low"},
    _k("manthali", "lukla"):      {"foreign_usd": (170, 215), "nepali_npr": (8000, 12000), "minutes": 20, "source": "flights_tt", "confidence": "low"},
    _k("pokhara", "jomsom"):      {"foreign_usd": (110, 150), "nepali_npr": (5000, 8000), "minutes": 20, "source": "flights_hr", "confidence": "low"},
    _k("kathmandu", "chitwan"):   {"foreign_usd": (90, 130), "nepali_npr": (3500, 5000), "minutes": 20, "source": "estimate", "confidence": "low"},
    _k("kathmandu", "lumbini"):   {"foreign_usd": (110, 150), "nepali_npr": (4500, 6500), "minutes": 35, "source": "estimate", "confidence": "low"},
    _k("kathmandu", "biratnagar"): {"foreign_usd": (110, 160), "nepali_npr": (5000, 7500), "minutes": 40, "source": "estimate", "confidence": "low"},
    _k("kathmandu", "bhadrapur"): {"foreign_usd": (130, 180), "nepali_npr": (6000, 8500), "minutes": 50, "source": "estimate", "confidence": "low"},
    _k("kathmandu", "nepalgunj"): {"foreign_usd": (150, 200), "nepali_npr": (6500, 9500), "minutes": 55, "source": "estimate", "confidence": "low"},
    _k("kathmandu", "dhangadhi"): {"foreign_usd": (180, 240), "nepali_npr": (8000, 11000), "minutes": 70, "source": "estimate", "confidence": "low"},
    _k("nepalgunj", "juphal"):    {"foreign_usd": (180, 260), "nepali_npr": (9000, 14000), "minutes": 40, "source": "estimate", "confidence": "low"},
    _k("nepalgunj", "simikot"):   {"foreign_usd": (200, 280), "nepali_npr": (10000, 16000), "minutes": 45, "source": "estimate", "confidence": "low"},
    _k("nepalgunj", "talcha"):    {"foreign_usd": (180, 260), "nepali_npr": (9000, 14000), "minutes": 40, "source": "estimate", "confidence": "low"},
    _k("biratnagar", "suketar"):  {"foreign_usd": (150, 230), "nepali_npr": (8000, 13000), "minutes": 35, "source": "estimate", "confidence": "low"},
}

# Road segments: one-way fare per seat (or per vehicle when per == "vehicle").
# premium_fare_npr: sofa / VIP tourist buses, used for the luxury tier.
ROAD = {
    _k("kathmandu", "pokhara"):    {"vehicle": "tourist bus", "hours": (7, 9), "fare_npr": (1000, 1600), "premium_fare_npr": (1600, 3000), "per": "seat", "monsoon_risk": True, "source": "bus_ktm_pkr"},
    _k("kathmandu", "chitwan"):    {"vehicle": "tourist bus", "hours": (5, 7), "fare_npr": (800, 1500), "per": "seat", "monsoon_risk": True, "source": "estimate", "confidence": "low"},
    _k("kathmandu", "lumbini"):    {"vehicle": "tourist bus", "hours": (8, 10), "fare_npr": (1200, 2000), "per": "seat", "monsoon_risk": True, "source": "estimate", "confidence": "low"},
    _k("kathmandu", "biratnagar"): {"vehicle": "night bus", "hours": (10, 13), "fare_npr": (1500, 2500), "per": "seat", "monsoon_risk": False, "source": "estimate", "confidence": "low"},
    _k("kathmandu", "bhadrapur"):  {"vehicle": "night bus", "hours": (12, 15), "fare_npr": (1800, 2800), "per": "seat", "monsoon_risk": False, "source": "estimate", "confidence": "low"},
    _k("kathmandu", "nepalgunj"):  {"vehicle": "night bus", "hours": (12, 15), "fare_npr": (1800, 2800), "per": "seat", "monsoon_risk": True, "source": "estimate", "confidence": "low"},
    _k("kathmandu", "dhangadhi"):  {"vehicle": "night bus", "hours": (15, 18), "fare_npr": (2200, 3500), "per": "seat", "monsoon_risk": True, "source": "estimate", "confidence": "low"},
    _k("pokhara", "chitwan"):      {"vehicle": "tourist bus", "hours": (5, 6), "fare_npr": (800, 1400), "per": "seat", "monsoon_risk": True, "source": "estimate", "confidence": "low"},
    _k("pokhara", "lumbini"):      {"vehicle": "tourist bus", "hours": (7, 9), "fare_npr": (1000, 1800), "per": "seat", "monsoon_risk": True, "source": "estimate", "confidence": "low"},
    _k("chitwan", "lumbini"):      {"vehicle": "bus", "hours": (4, 5), "fare_npr": (700, 1200), "per": "seat", "monsoon_risk": False, "source": "estimate", "confidence": "low"},
    _k("lumbini", "nepalgunj"):    {"vehicle": "bus", "hours": (7, 9), "fare_npr": (1000, 1800), "per": "seat", "monsoon_risk": False, "source": "estimate", "confidence": "low"},
    _k("nepalgunj", "dhangadhi"):  {"vehicle": "bus", "hours": (5, 6), "fare_npr": (700, 1300), "per": "seat", "monsoon_risk": False, "source": "estimate", "confidence": "low"},
    _k("biratnagar", "bhadrapur"): {"vehicle": "bus", "hours": (3, 4), "fare_npr": (400, 800), "per": "seat", "monsoon_risk": False, "source": "estimate", "confidence": "low"},
    _k("kathmandu", "syabrubesi"): {"vehicle": "local bus or shared jeep", "hours": (7, 9), "fare_npr": (800, 1500), "per": "seat", "monsoon_risk": True, "source": "estimate", "confidence": "low"},
    _k("kathmandu", "besisahar"):  {"vehicle": "local bus", "hours": (6, 8), "fare_npr": (700, 1200), "per": "seat", "monsoon_risk": True, "source": "estimate", "confidence": "low"},
    _k("besisahar", "chame"):      {"vehicle": "shared jeep", "hours": (6, 8), "fare_npr": (1500, 2500), "per": "seat", "monsoon_risk": True, "source": "ac_cost"},
    _k("pokhara", "nayapul"):      {"vehicle": "local bus or taxi", "hours": (1.5, 2), "fare_npr": (300, 600), "per": "seat", "monsoon_risk": True, "source": "estimate", "confidence": "low"},
    _k("pokhara", "kande"):        {"vehicle": "local bus or taxi", "hours": (1, 1.5), "fare_npr": (250, 500), "per": "seat", "monsoon_risk": True, "source": "estimate", "confidence": "low"},
    _k("pokhara", "jomsom"):       {"vehicle": "shared jeep", "hours": (8, 10), "fare_npr": (2000, 3500), "per": "seat", "monsoon_risk": True, "source": "estimate", "confidence": "low"},
    _k("kathmandu", "manthali"):   {"vehicle": "shared jeep", "hours": (4, 5), "fare_npr": (1000, 2000), "per": "seat", "monsoon_risk": True, "source": "manthali", "confidence": "low"},
    _k("kathmandu", "jiri"):       {"vehicle": "local bus", "hours": (8, 9), "fare_npr": (800, 1300), "per": "seat", "monsoon_risk": True, "source": "estimate", "confidence": "low"},
    _k("kathmandu", "bandipur"):   {"vehicle": "tourist bus to Dumre, then local bus", "hours": (5, 6), "fare_npr": (800, 1300), "per": "seat", "monsoon_risk": True, "source": "estimate", "confidence": "low"},
    _k("kathmandu", "nagarkot"):   {"vehicle": "taxi", "hours": (1, 1.5), "fare_npr": (2500, 4000), "per": "vehicle", "monsoon_risk": False, "source": "estimate", "confidence": "low"},
    _k("kathmandu", "dhulikhel"):  {"vehicle": "taxi", "hours": (1, 1.5), "fare_npr": (2000, 3500), "per": "vehicle", "monsoon_risk": False, "source": "estimate", "confidence": "low"},
    _k("nepalgunj", "bardiya"):    {"vehicle": "bus or jeep", "hours": (2.5, 3.5), "fare_npr": (400, 800), "per": "seat", "monsoon_risk": True, "source": "estimate", "confidence": "low"},
    _k("jomsom", "kagbeni"):       {"vehicle": "shared jeep", "hours": (0.5, 1), "fare_npr": (300, 600), "per": "seat", "monsoon_risk": False, "source": "estimate", "confidence": "low"},
    _k("kathmandu", "machhakhola"): {"vehicle": "shared jeep", "hours": (8, 10), "fare_npr": (1500, 2500), "per": "seat", "monsoon_risk": True, "source": "estimate", "confidence": "low"},
    _k("dharapani", "besisahar"):  {"vehicle": "shared jeep", "hours": (4, 6), "fare_npr": (1200, 2000), "per": "seat", "monsoon_risk": True, "source": "ac_cost"},
}

# Room per night (one double room), NPR, off-trek. City from aggregator
# averages (budget USD 10-35, mid 50-110, luxury 120-300); others scaled.
LODGING = {
    "city":  {"budget": (1500, 5000), "mid": (7000, 15500), "luxury": (17000, 42500)},
    "hill":  {"budget": (1200, 3500), "mid": (4000, 10000), "luxury": (12000, 30000)},
    "terai": {"budget": (1200, 3000), "mid": (4000, 9000), "luxury": (12000, 28000)},
    "rural": {"budget": (1000, 2500), "mid": (3000, 7000), "luxury": (10000, 25000)},
}
LODGING_SOURCE = {"city": "hotels_agg", "hill": "estimate", "terai": "estimate", "rural": "estimate"}

# Teahouses by sleeping altitude: room per night (one room) and meals per
# person per day (three meals plus tea). Food costs rise with altitude.
TEAHOUSE = [
    {"max_alt": 2500, "room": {"budget": (500, 1500), "mid": (1500, 3500), "luxury": (8000, 20000)}, "meals_day": (1500, 2500)},
    {"max_alt": 3500, "room": {"budget": (700, 1500), "mid": (2000, 4500), "luxury": (10000, 25000)}, "meals_day": (2000, 3500)},
    {"max_alt": 4500, "room": {"budget": (700, 2000), "mid": (2000, 4000)}, "meals_day": (2800, 4500)},
    {"max_alt": 9000, "room": {"budget": (1000, 3000), "mid": (2500, 4500)}, "meals_day": (3500, 6000)},
]
TEAHOUSE_SOURCES = ("ebc_teahouse", "ebc_food_npr")

# Meals per person per day, off-trek.
FOOD_DAY = {
    "city":  {"budget": (1000, 2000), "mid": (2500, 5000), "luxury": (6000, 12000)},
    "hill":  {"budget": (900, 1800), "mid": (2000, 4000), "luxury": (5000, 10000)},
    "terai": {"budget": (900, 1800), "mid": (2000, 4000), "luxury": (5000, 10000)},
    "rural": {"budget": (800, 1500), "mid": (1800, 3500), "luxury": (4000, 8000)},
}
# Local transport and entry tickets per person per day on sightseeing days.
# Sources for the off-trek daily tables below.
FOOD_SOURCE = {"city": "daily_costs", "hill": "daily_costs", "terai": "daily_costs", "rural": "daily_costs"}
LOCAL_SOURCE = {"city": "daily_costs", "hill": "daily_costs", "terai": "daily_costs", "rural": "estimate"}

LOCAL_DAY = {
    "city":  {"budget": (300, 1000), "mid": (800, 2500), "luxury": (2500, 6000)},
    "hill":  {"budget": (200, 800), "mid": (500, 1500), "luxury": (1500, 4000)},
    "terai": {"budget": (300, 1000), "mid": (800, 2000), "luxury": (2000, 5000)},
    "rural": {"budget": (200, 600), "mid": (400, 1200), "luxury": (1200, 3000)},
}
# Licensed trekking guide and porter, per day for the group (not per person).
GUIDE_DAY = (3500, 5000)
PORTER_DAY = (2500, 3500)
GUIDE_SOURCE = "guide_cost"

# A domestic flight not in FLIGHTS (rare fly-in strips): the spread of the
# listed mountain routes above, per person one way. Source: estimate.
FALLBACK_FLIGHT = {"foreign_usd": (120, 220), "nepali_npr": (5000, 9000)}

# code -> name, fees {foreign, saarc, nepali} in NPR, note, and match rules
# (name keywords and/or districts). A permit matches a place when any keyword
# is in its name, or its district is listed.
PERMITS = {
    "sagarmatha": {
        "guide_required": False, "source": "permits_2026",
        "name": "Sagarmatha National Park entry",
        "fee": {"foreign": 3000, "saarc": 1500, "nepali": 100},
        "note": "Pay at Monjo checkpoint or the NTB office in Kathmandu.",
        "keywords": ("everest", "sagarmatha", "khumbu", "namche", "gokyo", "tengboche", "lukla", "kala patthar"),
        "districts": ("solukhumbu",),
    },
    "khumbu": {
        "guide_required": False, "source": "permits_2026",
        "name": "Khumbu Pasang Lhamu Rural Municipality fee",
        "fee": {"foreign": 3000, "saarc": 2000, "nepali": 0},
        "note": "Collected at Lukla. Replaces the TIMS card in the Everest region.",
        "keywords": ("everest", "sagarmatha", "khumbu", "namche", "gokyo", "tengboche", "lukla", "kala patthar"),
        "districts": ("solukhumbu",),
    },
    "acap": {
        "guide_required": True, "source": "permits_2026",
        "name": "Annapurna Conservation Area Permit (ACAP)",
        "fee": {"foreign": 3000, "saarc": 1000, "nepali": 100},
        "note": "Get it at the NTB office in Kathmandu or Pokhara before starting.",
        "keywords": ("annapurna", "ghandruk", "ghorepani", "poon hill", "landruk", "chhomrong", "mardi",
                     "manang", "jomsom", "muktinath", "tilicho", "thorong", "kagbeni", "marpha", "tatopani"),
        "districts": ("manang",),
    },
    "upper_mustang": {
        "guide_required": True, "source": "permits_2026", "confidence": "low",
        "name": "Upper Mustang Restricted Area Permit",
        "fee": {"foreign": 67000, "saarc": 67000, "nepali": 0},
        "note": "USD 500 for 10 days via a registered agency (some 2026 sources report USD 50/day). "
                "Minimum 2 trekkers with a licensed guide.",
        "keywords": ("upper mustang", "lo manthang", "lomanthang", "chhoser"),
        "districts": (),
    },
    "langtang": {
        "guide_required": True, "source": "permits_2026",
        "name": "Langtang National Park entry",
        "fee": {"foreign": 3000, "saarc": 1500, "nepali": 100},
        "note": "Pay at Dhunche checkpoint or the NTB office in Kathmandu.",
        "keywords": ("langtang", "gosaikunda", "kyanjin", "helambu"),
        "districts": ("rasuwa",),
    },
    "chitwan": {
        "guide_required": False, "source": "permits_2026",
        "name": "Chitwan National Park entry",
        "fee": {"foreign": 2000, "saarc": 1000, "nepali": 100},
        "note": "Per day inside the park; usually bundled into safari or jungle-walk prices.",
        "keywords": ("chitwan national park", "sauraha"),
        "districts": (),
    },
    "bardiya": {
        "guide_required": False, "source": "permits_2026",
        "name": "Bardiya National Park entry",
        "fee": {"foreign": 1500, "saarc": 750, "nepali": 100},
        "note": "Per day inside the park.",
        "keywords": ("bardiya national park",),
        "districts": (),
    },
    "rara": {
        "guide_required": True, "source": "permits_2026",
        "name": "Rara National Park entry",
        "fee": {"foreign": 3000, "saarc": 1500, "nepali": 100},
        "note": "Pay at the park office near Rara Lake.",
        "keywords": ("rara",),
        "districts": ("mugu",),
    },
    "phoksundo": {
        "guide_required": True, "source": "permits_2026", "confidence": "low",
        "name": "Shey Phoksundo National Park entry",
        "fee": {"foreign": 3000, "saarc": 1500, "nepali": 100},
        "note": "Lower Dolpo; Upper Dolpo needs a separate restricted-area permit.",
        "keywords": ("phoksundo", "dolpo"),
        "districts": ("dolpa",),
    },
    "kanchenjunga": {
        "guide_required": True, "source": "permits_2026", "confidence": "low",
        "name": "Kanchenjunga Conservation Area + Restricted Area Permit",
        "fee": {"foreign": 5700, "saarc": 4700, "nepali": 100},
        "note": "Restricted-area part is USD 20/week; agency and licensed guide required.",
        "keywords": ("kanchenjunga",),
        "districts": (),
    },
    "makalu": {
        "guide_required": True, "source": "permits_2026",
        "name": "Makalu-Barun National Park entry",
        "fee": {"foreign": 3000, "saarc": 1500, "nepali": 100},
        "note": "Pay at Num or Seduwa checkpoint.",
        "keywords": ("makalu", "barun"),
        "districts": (),
    },
    "manaslu": {
        "guide_required": True, "source": "permits_2026", "confidence": "low",
        "name": "Manaslu Restricted Area Permit + MCAP",
        "fee": {"foreign": 16500, "saarc": 16500, "nepali": 100},
        "note": "USD 100/week (Sep-Nov) plus MCAP NPR 3,000; agency and licensed guide required.",
        "keywords": ("manaslu", "tsum", "samagaun", "sama gaun"),
        "districts": (),
    },
}

# Permits whose regions also need a TIMS card (Everest uses the Khumbu fee instead).
TIMS_REGIONS = {"acap", "langtang", "manaslu", "kanchenjunga", "makalu"}
TIMS = {"code": "tims", "name": "TIMS card (Trekkers' Information Management System)",
        "fee": {"foreign": 2000, "saarc": 1000, "nepali": 0},
        "note": "Issued with your trekking agency or at NTB Kathmandu/Pokhara.",
        "source": "permits_2026"}
