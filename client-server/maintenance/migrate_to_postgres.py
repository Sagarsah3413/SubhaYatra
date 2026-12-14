"""
Copy every table from the local SQLite file (tourism.db) into Postgres (Neon).

Usage, from client-server/ with DATABASE_URL set in .env or the environment:

    python -m maintenance.migrate_to_postgres            # empty target only
    python -m maintenance.migrate_to_postgres --replace  # wipe target tables first

What it does:
  1. Creates any missing tables on the target from the app's models.
  2. Refuses to write into tables that already hold rows (unless --replace).
  3. Checks text values against Postgres column lengths (SQLite never enforced them).
  4. Copies tables parent-first so foreign keys hold, in batches.
  5. Moves each id sequence past the copied ids so new rows do not collide.
  6. Verifies row counts match, table by table.

The SQLite file is only read, never changed.
"""

import argparse
import os
import sys

from dotenv import load_dotenv
from sqlalchemy import String, create_engine, func, select, text

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.database import SQLITE_PATH, database_uri, db, engine_options  # noqa: E402
from app import models  # noqa: E402,F401  (registers every table on db.metadata)

BATCH = 500


class TargetNotEmpty(Exception):
    """The target already holds rows; re-run with --replace to overwrite."""


def overlong_values(table, rows):
    """(table, column, row id, length, limit) for text longer than its column allows."""
    problems = []
    limits = {c.name: c.type.length for c in table.columns
              if isinstance(c.type, String) and c.type.length}
    for row in rows:
        for col, limit in limits.items():
            value = row.get(col)
            if isinstance(value, str) and len(value) > limit:
                problems.append((table.name, col, row.get("id"), len(value), limit))
    return problems


def _reset_sequences(conn, tables):
    for t in tables:
        if "id" in t.c and conn.dialect.name == "postgresql":
            conn.execute(text(
                f"SELECT setval(pg_get_serial_sequence('{t.name}', 'id'), "
                f"COALESCE((SELECT MAX(id) FROM \"{t.name}\"), 0) + 1, false)"))


def copy_all(src, dst, replace=False, log=lambda *_: None):
    """Copy all model tables from engine `src` to engine `dst`. Returns {table: rows}."""
    tables = db.metadata.sorted_tables  # parents before children
    db.metadata.create_all(dst)

    with dst.begin() as conn:
        filled = [t.name for t in tables
                  if conn.execute(select(func.count()).select_from(t)).scalar()]
        if filled and not replace:
            raise TargetNotEmpty(f"Target already has rows in: {', '.join(filled)}")
        if filled:
            for t in reversed(tables):  # children first
                conn.execute(t.delete())

    with src.connect() as s:
        data = {t.name: [dict(r._mapping) for r in s.execute(select(t))] for t in tables}

    problems = [p for t in tables for p in overlong_values(t, data[t.name])]
    if problems:
        lines = "\n".join(f"  {t}.{c} id={i}: {n} chars > {lim}" for t, c, i, n, lim in problems[:20])
        raise ValueError(f"{len(problems)} value(s) too long for Postgres columns:\n{lines}")

    report = {}
    with dst.begin() as conn:
        for t in tables:
            rows = data[t.name]
            for i in range(0, len(rows), BATCH):
                conn.execute(t.insert(), rows[i:i + BATCH])
            report[t.name] = len(rows)
            log(f"  {t.name}: {len(rows)} rows")
        _reset_sequences(conn, tables)

    with dst.connect() as conn:
        for t in tables:
            got = conn.execute(select(func.count()).select_from(t)).scalar()
            if got != report[t.name]:
                raise RuntimeError(f"{t.name}: copied {report[t.name]} rows but target has {got}")
    return report


def target_engine(env):
    uri = database_uri(env)
    if uri.startswith("sqlite"):
        sys.exit("DATABASE_URL is not set. Put your Neon connection string in client-server/.env first.")
    return create_engine(uri, **engine_options(uri))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--replace", action="store_true", help="delete rows already in the target first")
    args = parser.parse_args()

    load_dotenv(os.path.join(os.path.dirname(__file__), "..", ".env"))
    dst = target_engine(os.environ)
    src = create_engine(f"sqlite:///{SQLITE_PATH}")
    print(f"Copying {SQLITE_PATH} -> {dst.url.render_as_string(hide_password=True)}")
    try:
        report = copy_all(src, dst, replace=args.replace, log=print)
    except TargetNotEmpty as exc:
        sys.exit(f"{exc}\nNothing was copied. Re-run with --replace to overwrite the target.")
    print(f"Done: {sum(report.values())} rows in {len(report)} tables, counts verified.")
    # The tables now match the models, so mark the target as migrated to the latest
    # Alembic revision; later schema changes then apply with `flask db upgrade`.
    from flask_migrate import stamp
    from app.app import create_app
    with create_app().app_context():
        stamp()
    print("Stamped the target at the latest migration.")


if __name__ == "__main__":
    main()
