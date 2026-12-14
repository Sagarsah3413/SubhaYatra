"""
Tests for database URL selection (app/database.py).

DATABASE_URL (e.g. a Neon connection string) switches the app to Postgres;
without it the local SQLite file is used. Stdlib only.

Run from client-server/:
    python -m unittest tests.test_database_url -v
"""

import os
import sys
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.database import database_uri, engine_options  # noqa: E402

NEON = "postgresql://user:pw@ep-x-123.ap-southeast-1.aws.neon.tech/neondb?sslmode=require"


class DatabaseUrlTests(unittest.TestCase):
    def test_no_env_uses_sqlite_file(self):
        uri = database_uri({})
        self.assertTrue(uri.startswith("sqlite:///"))
        self.assertTrue(uri.endswith("tourism.db"))

    def test_blank_env_uses_sqlite_file(self):
        self.assertTrue(database_uri({"DATABASE_URL": "  "}).startswith("sqlite:///"))

    def test_neon_url_uses_psycopg3_driver(self):
        uri = database_uri({"DATABASE_URL": NEON})
        self.assertTrue(uri.startswith("postgresql+psycopg://user:pw@ep-x-123"))
        self.assertIn("sslmode=require", uri)

    def test_legacy_postgres_scheme_is_normalised(self):
        uri = database_uri({"DATABASE_URL": "postgres://u:p@host/db"})
        self.assertEqual(uri, "postgresql+psycopg://u:p@host/db")

    def test_explicit_driver_kept(self):
        uri = "postgresql+psycopg://u:p@host/db"
        self.assertEqual(database_uri({"DATABASE_URL": uri}), uri)

    def test_test_runs_never_use_a_real_database_from_the_environment(self):
        old = os.environ.get("DATABASE_URL")
        os.environ["DATABASE_URL"] = NEON
        try:
            self.assertTrue(database_uri().startswith("sqlite:///"))
        finally:
            if old is None:
                os.environ.pop("DATABASE_URL", None)
            else:
                os.environ["DATABASE_URL"] = old

    def test_postgres_engine_survives_neon_idle_suspend(self):
        opts = engine_options("postgresql+psycopg://u:p@host/db")
        self.assertTrue(opts["pool_pre_ping"])
        self.assertLessEqual(opts["pool_recycle"], 300)

    def test_sqlite_engine_has_no_pool_options(self):
        self.assertEqual(engine_options("sqlite:///x.db"), {})


if __name__ == "__main__":
    unittest.main()
