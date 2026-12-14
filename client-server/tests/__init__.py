"""Test package. Every suite runs against the local SQLite file, never a real
DATABASE_URL (e.g. Neon) from .env: load_dotenv does not override variables that
are already set, and a blank DATABASE_URL selects SQLite."""

import os

os.environ["DATABASE_URL"] = ""
os.environ["CONDITIONS_AUTO_REFRESH"] = "0"  # never hit live sources from tests
os.environ["WATCH_EMAILS"] = "0"  # refresh never emails real users from tests
