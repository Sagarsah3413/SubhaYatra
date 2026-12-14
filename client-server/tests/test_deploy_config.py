"""Deploys must apply pending Alembic migrations before the app serves requests."""

import os
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))


def read(name):
    with open(os.path.join(ROOT, name), encoding="utf-8") as fh:
        return fh.read()


class DeployConfigTests(unittest.TestCase):
    def test_render_start_command_upgrades_before_gunicorn(self):
        start = next(l for l in read("render.yaml").splitlines() if l.strip().startswith("startCommand:"))
        self.assertIn("flask db upgrade", start)
        self.assertLess(start.index("flask db upgrade"), start.index("gunicorn"))

    def test_procfile_upgrades_before_gunicorn(self):
        web = next(l for l in read("Procfile").splitlines() if l.startswith("web:"))
        self.assertLess(web.index("flask db upgrade"), web.index("gunicorn"))


if __name__ == "__main__":
    unittest.main()
