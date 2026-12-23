import json
import time
from datetime import datetime, timezone
import redis
from flask import current_app
from ..metrics import CACHE_REFRESH_TOTAL, SENSEBOXES_CONFIGURED, SENSEBOXES_ACCESSIBLE
from .sensors import fetch_all, summarize

_client = None


def client():
    global _client
    if _client is None:
        _client = redis.Redis.from_url(
            current_app.config["VALKEY_URL"], decode_responses=True
        )
    return _client


def refresh_cache():
    try:
        boxes = fetch_all(current_app.config)
        payload = summarize(boxes)
        payload["cache_refreshed_at"] = datetime.now(timezone.utc).isoformat()
        client().set(
            current_app.config["CACHE_KEY"],
            json.dumps(payload),
            ex=current_app.config["CACHE_TTL_SECONDS"],
        )
        CACHE_REFRESH_TOTAL.labels(result="success").inc()
        SENSEBOXES_CONFIGURED.set(payload["configured_senseboxes"])
        SENSEBOXES_ACCESSIBLE.set(payload["accessible_senseboxes"])
        return payload
    except Exception:
        CACHE_REFRESH_TOTAL.labels(result="failure").inc()
        raise


def get_cached():
    raw = client().get(current_app.config["CACHE_KEY"])
    return json.loads(raw) if raw else None


def cache_age_seconds(payload):
    stamp = payload.get("cache_refreshed_at") if payload else None
    if not stamp:
        return None
    then = datetime.fromisoformat(stamp.replace("Z", "+00:00"))
    if then.tzinfo is None:
        then = then.replace(tzinfo=timezone.utc)
    return max(0, (datetime.now(timezone.utc) - then).total_seconds())
