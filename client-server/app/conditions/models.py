"""Live-conditions tables: source runs, extracted road alerts, cached weather, and
which alerts have already been emailed for which saved trip."""

from datetime import datetime

from ..database import db


class SourceRun(db.Model):
    """One fetch of one source: what came in, what was stored, what failed."""
    __tablename__ = "source_runs"
    id          = db.Column(db.Integer, primary_key=True)
    source      = db.Column(db.String(32), nullable=False, index=True)
    started_at  = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    finished_at = db.Column(db.DateTime, nullable=True)
    fetched     = db.Column(db.Integer, default=0, nullable=False)
    stored      = db.Column(db.Integer, default=0, nullable=False)
    error       = db.Column(db.Text, nullable=True)

    def to_dict(self):
        return {"source": self.source, "started_at": self.started_at.isoformat(),
                "finished_at": self.finished_at.isoformat() if self.finished_at else None,
                "fetched": self.fetched, "stored": self.stored, "error": self.error}


class RoadAlert(db.Model):
    """A road condition from news (extracted sentence) or BIPAD (incident)."""
    __tablename__ = "road_alerts"
    id           = db.Column(db.Integer, primary_key=True)
    source       = db.Column(db.String(16), nullable=False)          # news | bipad
    url          = db.Column(db.String(512), nullable=False)
    published_at = db.Column(db.DateTime, nullable=False, index=True)
    status       = db.Column(db.String(16), nullable=False)          # blocked | one_way | timed_closure | resumed | landslide | flood
    highway      = db.Column(db.String(32), nullable=True, index=True)
    section      = db.Column(db.String(255), nullable=False, default="")
    lat          = db.Column(db.Float, nullable=True)
    lon          = db.Column(db.Float, nullable=True)
    confidence   = db.Column(db.Float, nullable=False, default=1.0)
    sentence     = db.Column(db.Text, nullable=False, default="")
    content_hash = db.Column(db.String(64), nullable=False, unique=True)
    expires_at   = db.Column(db.DateTime, nullable=False, index=True)

    def to_dict(self):
        return {"id": self.id, "source": self.source, "url": self.url,
                "published_at": self.published_at.isoformat(), "status": self.status,
                "highway": self.highway, "section": self.section, "lat": self.lat, "lon": self.lon,
                "confidence": round(self.confidence, 2), "sentence": self.sentence,
                "expires_at": self.expires_at.isoformat()}


class WeatherSnapshot(db.Model):
    """Latest Open-Meteo hourly forecast for a point (key = 'lat,lon' at 2 dp)."""
    __tablename__ = "weather_snapshots"
    id         = db.Column(db.Integer, primary_key=True)
    key        = db.Column(db.String(32), nullable=False, unique=True)
    lat        = db.Column(db.Float, nullable=False)
    lon        = db.Column(db.Float, nullable=False)
    fetched_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    payload    = db.Column(db.Text, nullable=False)


class AlertNotice(db.Model):
    """An alert already emailed for a saved trip, so it is never sent twice."""
    __tablename__ = "alert_notices"
    __table_args__ = (db.UniqueConstraint("itinerary_id", "alert_id", name="uq_notice_trip_alert"),)
    id           = db.Column(db.Integer, primary_key=True)
    itinerary_id = db.Column(db.Integer, db.ForeignKey("itineraries.id", ondelete="CASCADE"), nullable=False)
    alert_id     = db.Column(db.Integer, db.ForeignKey("road_alerts.id", ondelete="CASCADE"), nullable=False)
    sent_at      = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
