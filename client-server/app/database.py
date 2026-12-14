"""
Database configuration — single Flask-SQLAlchemy instance.
All models use db.Model; no dual-ORM setup.
"""

import os

from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

SQLITE_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "tourism.db"))


def database_uri(env=None):
    """SQLAlchemy URI: DATABASE_URL (Postgres, e.g. Neon) when set, else local SQLite.

    Neon and Render hand out `postgres://` or `postgresql://` URLs; both are
    pointed at the psycopg 3 driver. Query parameters such as sslmode=require
    are kept.
    """
    env = os.environ if env is None else env
    url = (env.get("DATABASE_URL") or "").strip()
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
    Bind db to the Flask app and create all tables.
    Call once inside create_app().
    """
    db.init_app(app)
    with app.app_context():
        # Import models so SQLAlchemy registers them before create_all
        from . import models  # noqa: F401
        db.create_all()
        print("✅ Database initialized — all tables created.")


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
