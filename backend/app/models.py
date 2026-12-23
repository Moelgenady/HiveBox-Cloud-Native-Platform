from datetime import datetime, timezone
from .extensions import db


class SensorSnapshot(db.Model):
    __tablename__ = "sensor_snapshots"

    id = db.Column(db.Integer, primary_key=True)
    box_id = db.Column(db.String(64), nullable=False, index=True)
    captured_at = db.Column(db.DateTime(timezone=True), nullable=False)
    temperature = db.Column(db.Float)
    humidity = db.Column(db.Float)
    pressure = db.Column(db.Float)
    raw_data = db.Column(db.JSON, nullable=False)
    created_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        index=True,
    )
