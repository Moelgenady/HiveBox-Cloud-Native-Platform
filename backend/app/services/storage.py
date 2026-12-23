import time
from datetime import datetime, timezone
from flask import current_app
from ..extensions import db
from ..models import SensorSnapshot
from ..metrics import SNAPSHOT_STORE_TOTAL


def store_snapshot(payload):
    now = datetime.now(timezone.utc)
    count = 0
    try:
        for box in payload.get("senseboxes", []):
            if not box.get("accessible"):
                continue
            captured = box.get("updated_at") or payload.get("timestamp") or now.isoformat()
            captured_at = datetime.fromisoformat(captured.replace("Z", "+00:00"))
            db.session.add(SensorSnapshot(
                box_id=box["box_id"],
                captured_at=captured_at,
                temperature=box.get("temperature"),
                humidity=box.get("humidity"),
                pressure=box.get("pressure"),
                raw_data=box.get("raw", {}),
            ))
            count += 1
        db.session.commit()
        SNAPSHOT_STORE_TOTAL.labels(result="success").inc()
        return {"stored_records": count, "stored_at": now.isoformat()}
    except Exception:
        db.session.rollback()
        SNAPSHOT_STORE_TOTAL.labels(result="failure").inc()
        raise
