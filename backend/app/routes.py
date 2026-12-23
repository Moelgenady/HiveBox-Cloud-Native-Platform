from datetime import datetime, timezone
from flask import Blueprint, current_app, jsonify
from sqlalchemy import func
from .extensions import db
from .models import SensorSnapshot
from .services.cache import refresh_cache, get_cached, cache_age_seconds
from .services.storage import store_snapshot

api = Blueprint("api", __name__)


@api.get("/healthz")
def healthz():
    return jsonify({"status": "ok"}), 200


@api.get("/version")
def version():
    return jsonify({"version": current_app.config["APP_VERSION"]}), 200


@api.get("/temperature")
def temperature():
    try:
        payload = get_cached()
        age = cache_age_seconds(payload)
        if payload is None or age is None or age > current_app.config["CACHE_REFRESH_SECONDS"]:
            payload = refresh_cache()
        return jsonify(payload), 200
    except Exception:
        current_app.logger.exception("Temperature endpoint failed")
        return jsonify({"error": "Unable to retrieve temperature data"}), 503


@api.post("/cache")
def cache_now():
    try:
        payload = refresh_cache()
        return jsonify({"message": "Cache refreshed", "data": payload}), 200
    except Exception:
        current_app.logger.exception("Manual cache refresh failed")
        return jsonify({"error": "Unable to refresh cache"}), 503


@api.post("/store")
def store_now():
    try:
        payload = get_cached()
        if payload is None:
            payload = refresh_cache()
        result = store_snapshot(payload)
        return jsonify({"message": "Snapshot stored", **result}), 201
    except Exception:
        current_app.logger.exception("Manual snapshot storage failed")
        return jsonify({"error": "Unable to store snapshot"}), 503


@api.get("/readyz")
def readyz():
    payload = get_cached()
    cache_age = cache_age_seconds(payload)
    configured = payload.get("configured_senseboxes", 0) if payload else 0
    accessible = payload.get("accessible_senseboxes", 0) if payload else 0
    inaccessible = max(0, configured - accessible)
    threshold = configured // 2 + 1
    sensors_ok = configured > 0 and inaccessible < threshold
    cache_ok = cache_age is not None and cache_age <= current_app.config["READINESS_MAX_AGE_SECONDS"]

    latest = db.session.query(func.max(SensorSnapshot.created_at)).scalar()
    storage_age = None
    storage_ok = False
    if latest:
        if latest.tzinfo is None:
            latest = latest.replace(tzinfo=timezone.utc)
        storage_age = max(0, (datetime.now(timezone.utc) - latest).total_seconds())
        storage_ok = storage_age <= current_app.config["READINESS_MAX_AGE_SECONDS"]

    checks = {
        "sensors": {
            "healthy": sensors_ok,
            "configured": configured,
            "accessible": accessible,
            "inaccessible": inaccessible,
            "failure_threshold": threshold,
        },
        "cache": {"healthy": cache_ok, "age_seconds": cache_age},
        "storage": {"healthy": storage_ok, "age_seconds": storage_age},
    }
    ready = sensors_ok and cache_ok and storage_ok
    return jsonify({"status": "ready" if ready else "not_ready", "checks": checks}), 200 if ready else 503
