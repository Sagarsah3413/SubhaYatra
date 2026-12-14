"""
Database configuration — single Flask-SQLAlchemy instance.
All models use db.Model; no dual-ORM setup.
"""

import os
import sys

from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

SQLITE_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "tourism.db"))


def _under_test_runner():
    return "unittest" in sys.modules and any(
        "unittest" in (a or "") or "pytest" in (a or "") for a in sys.argv[:2]) or "pytest" in sys.modules


def database_uri(env=None):
    """SQLAlchemy URI: DATABASE_URL (Postgres, e.g. Neon) when set, else local SQLite.

    Neon and Render hand out `postgres://` or `postgresql://` URLs; both are
    pointed at the psycopg 3 driver. Query parameters such as sslmode=require
    are kept.
    """
    from_process = env is None
    env = os.environ if from_process else env
    url = (env.get("DATABASE_URL") or "").strip()
    # Test runs never touch a real database configured in .env (e.g. Neon).
    if from_process and _under_test_runner() and os.environ.get("ALLOW_REMOTE_DB_IN_TESTS") != "1":
        url = ""
    if not url:
        return f"sqlite:///{SQLITE_PATH}"
    for prefix in ("postgres://", "postgresql://"):
        if url.startswith(prefix):
            return "postgresql+psycopg://" + url[len(prefix):]
    return url


def engine_options(uri):
    """Pool settings for Postgres. Neon suspends idle computes and drops their
    connections, so stale ones are checked before use and recycled early."""
    if uri.startswith("sqlite"):
        return {}
    return {"pool_pre_ping": True, "pool_recycle": 280, "pool_size": 5, "max_overflow": 5}


def init_db(app):
    """
    Bind db to the Flask app and register all models.
    Call once inside create_app().
    """
    db.init_app(app)
    with app.app_context():
        # Import models so SQLAlchemy (and Alembic autogenerate) see every table.
        from . import models  # noqa: F401
        from .conditions import models as _conditions  # noqa: F401
        # The schema is owned by Alembic migrations: run `flask db upgrade`.
        # DB_AUTO_CREATE=1 creates missing tables directly (throwaway databases only).
        if os.environ.get("DB_AUTO_CREATE") == "1":
            db.create_all()


def get_db():
    """
    Yield a scoped session for use in route handlers.
    Usage:
        session = get_db()
        try:
            ...
        finally:
            session.close()
    """
    return db.session
