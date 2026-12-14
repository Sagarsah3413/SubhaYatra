"""
Tests for maintenance/migrate_to_postgres.py, using a temporary SQLite file as
the target so no Postgres server is needed. The real tourism.db is the source
and is only read.

Run from client-server/:
    python -m unittest tests.test_migrate_to_postgres -v
"""

import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from sqlalchemy import create_engine, func, select  # noqa: E402

from app.database import SQLITE_PATH, db  # noqa: E402
from app import models  # noqa: E402,F401  (registers tables on db.metadata)
from maintenance import migrate_to_postgres as mig  # noqa: E402


class MigrateTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.src = create_engine(f"sqlite:///{SQLITE_PATH}")
        self.dst = create_engine(f"sqlite:///{os.path.join(self.tmp, 'target.db')}")

    def tearDown(self):
        self.src.dispose()
        self.dst.dispose()

    def _counts(self, engine):
        with engine.connect() as c:
            return {t.name: c.execute(select(func.count()).select_from(t)).scalar()
                    for t in db.metadata.sorted_tables}

    def test_copies_every_table_with_identical_counts(self):
        report = mig.copy_all(self.src, self.dst)
        self.assertEqual(self._counts(self.dst), self._counts(self.src))
        self.assertEqual(report["places"], self._counts(self.src)["places"])

    def test_refuses_non_empty_target_without_replace(self):
        mig.copy_all(self.src, self.dst)
        with self.assertRaises(mig.TargetNotEmpty):
            mig.copy_all(self.src, self.dst)

    def test_replace_overwrites_instead_of_duplicating(self):
        mig.copy_all(self.src, self.dst)
        mig.copy_all(self.src, self.dst, replace=True)
        self.assertEqual(self._counts(self.dst), self._counts(self.src))

    def test_overlong_values_are_reported(self):
        table = db.metadata.tables["places"]
        rows = [{"id": 1, "name": "x" * 300}]
        problems = mig.overlong_values(table, rows)
        self.assertEqual(problems, [("places", "name", 1, 300, 255)])

    def test_rejects_sqlite_target_url_from_cli(self):
        with self.assertRaises(SystemExit):
            mig.target_engine({"DATABASE_URL": ""})


if __name__ == "__main__":
    unittest.main()
