"""Add clearly labelled SAMPLE providers so the Local help page is not empty in
development. Samples are approved but never verified, show a "Sample listing"
badge, use reserved example contact details, and are hidden when
FLASK_ENV=production.

Usage (from client-server/):  python -m maintenance.seed_sample_providers [--remove]"""

import sys

from app.app import create_app
from app.database import db
from app.models import Provider

SAMPLES = [
    dict(name="Sample: Annapurna trail guide", kind="guide", districts="kaski,myagdi,mustang",
         languages="English, Nepali, Hindi", price_note="Typical NPR 3,000–3,500 per day",
         about="Example listing for development. Not a real person."),
    dict(name="Sample: Khumbu porter", kind="porter", districts="solukhumbu",
         languages="Nepali, basic English", price_note="Typical NPR 2,000–2,500 per day, up to 20 kg",
         about="Example listing for development. Not a real person."),
    dict(name="Sample: Kathmandu trekking agency", kind="agency", districts="kathmandu,solukhumbu,rasuwa",
         languages="English, Nepali", price_note="Permits, transport and guides arranged",
         about="Example listing for development. Not a real business."),
    dict(name="Sample: Chitwan nature guide", kind="guide", districts="chitwan",
         languages="English, Nepali, Tharu", price_note="Jungle walk from NPR 2,500 per person",
         about="Example listing for development. Not a real person."),
]


def main():
    remove = "--remove" in sys.argv
    with create_app().app_context():
        existing = Provider.query.filter_by(is_sample=True).all()
        if remove:
            for p in existing:
                db.session.delete(p)
            db.session.commit()
            print(f"removed {len(existing)} sample providers")
            return
        names = {p.name for p in existing}
        added = 0
        for s in SAMPLES:
            if s["name"] in names:
                continue
            db.session.add(Provider(**s, phone="+977-1-0000000", email="sample@example.com",
                                    status="approved", verified=False, is_sample=True))
            added += 1
        db.session.commit()
        print(f"added {added} sample providers")


if __name__ == "__main__":
    main()
