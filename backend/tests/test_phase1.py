import json
from datetime import datetime, timezone
from unittest.mock import patch

import pytest

from app import create_app
from app.extensions import db
from app.models import SensorSnapshot
from app.services.sensors import summarize, fetch_box
from app.services.cache import cache_age_seconds


class FakeValkey:
    def __init__(self):
        self.data = {}

    def set(self, key, value, ex=None):
        self.data[key] = value
        return True

    def get(self, key):
        return self.data.get(key)

    def delete(self, key):
        return self.data.pop(key, None) is not None


@pytest.fixture()
def app():
    application = create_app({
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
        "AUTO_CREATE_DB": True,
        "START_SCHEDULER": False,
        "SENSEBOX_IDS": ["box-a", "box-b", "box-c"],
        "SENSEMAP_API_BASE_URL": "https://api.opensensemap.org",
        "MAX_DATA_AGE_HOURS": 1,
        "CACHE_KEY": "hivebox:latest",
        "CACHE_TTL_SECONDS": 900,
        "CACHE_REFRESH_SECONDS": 300,
        "READINESS_MAX_AGE_SECONDS": 600,
        "APP_VERSION": "test",
    })
    with application.app_context():
        db.drop_all()
        db.create_all()
    yield application
    with application.app_context():
        db.session.remove()
        db.drop_all()


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture()
def fake_valkey():
    return FakeValkey()


def sample_boxes():
    return [
        {"box_id": "a", "accessible": True, "temperature": 20.0, "humidity": 50.0, "pressure": 1000.0,
         "updated_at": datetime.now(timezone.utc).isoformat(), "raw": {"sample": 1}},
        {"box_id": "b", "accessible": True, "temperature": 30.0, "humidity": 60.0, "pressure": 1010.0,
         "updated_at": datetime.now(timezone.utc).isoformat(), "raw": {"sample": 2}},
        {"box_id": "c", "accessible": False, "error": "offline"},
    ]


def test_summarize_calculates_averages_and_status():
    result = summarize(sample_boxes())
    assert result["temperature_average"] == 25.0
    assert result["humidity_average"] == 55.0
    assert result["pressure_average"] == 1005.0
    assert result["accessible_senseboxes"] == 2
    assert result["temperature_status"] == "Good"


@pytest.mark.parametrize(
    ("value", "expected"),
    [(9.9, "Too Cold"), (10, "Good"), (37, "Good"), (37.1, "Too Hot"), (None, "Unknown")],
)
def test_temperature_status_boundaries(value, expected):
    box = [{"box_id": "x", "accessible": True, "temperature": value}]
    assert summarize(box)["temperature_status"] == expected


def test_fetch_box_parses_realistic_api_response(app):
    response_data = {
        "name": "Test senseBox",
        "updatedAt": datetime.now(timezone.utc).isoformat(),
        "sensors": [
            {"sensorType": "Temperature", "lastMeasurement": {"value": "24.5"}},
            {"sensorType": "Humidity", "lastMeasurement": {"value": "61"}},
            {"sensorType": "Pressure", "lastMeasurement": {"value": "1008"}},
        ],
    }

    class Response:
        def raise_for_status(self):
            pass

        def json(self):
            return response_data

    with app.app_context(), patch("app.services.sensors.requests.get", return_value=Response()):
        result = fetch_box("box-a", app.config)

    assert result["accessible"] is True
    assert result["temperature"] == 24.5
    assert result["humidity"] == 61.0
    assert result["pressure"] == 1008.0


def test_fetch_box_rejects_old_data(app):
    response_data = {
        "updatedAt": "2020-01-01T00:00:00Z",
        "sensors": [],
    }

    class Response:
        def raise_for_status(self):
            pass

        def json(self):
            return response_data

    with app.app_context(), patch("app.services.sensors.requests.get", return_value=Response()):
        with pytest.raises(ValueError, match="older"):
            fetch_box("box-a", app.config)


def test_health_and_version_endpoints(client):
    assert client.get("/api/healthz").status_code == 200
    version = client.get("/api/version")
    assert version.status_code == 200
    assert version.json == {"version": "test"}


def test_temperature_endpoint_refreshes_empty_cache(client, fake_valkey):
    payload = {"temperature_average": 25, "temperature_status": "Good"}
    with patch("app.services.cache.client", return_value=fake_valkey), \
         patch("app.routes.get_cached", return_value=None), \
         patch("app.routes.refresh_cache", return_value=payload) as refresh:
        response = client.get("/api/temperature")
    assert response.status_code == 200
    assert response.json["temperature_average"] == 25
    refresh.assert_called_once()


def test_manual_cache_refresh_endpoint(client):
    payload = {"temperature_average": 22, "temperature_status": "Good"}
    with patch("app.routes.refresh_cache", return_value=payload):
        response = client.post("/api/cache")
    assert response.status_code == 200
    assert response.json["message"] == "Cache refreshed"


def test_store_snapshot_persists_accessible_boxes(app):
    from app.services.storage import store_snapshot
    payload = {"senseboxes": sample_boxes()}
    with app.app_context():
        result = store_snapshot(payload)
        assert result["stored_records"] == 2
        assert SensorSnapshot.query.count() == 2


def test_readyz_fails_when_cache_and_database_are_empty(client):
    with patch("app.routes.get_cached", return_value=None):
        response = client.get("/api/readyz")
    assert response.status_code == 503
    assert response.json["status"] == "not_ready"


def test_metrics_endpoint_is_exposed(client):
    response = client.get("/metrics")
    assert response.status_code == 200
    assert b"hivebox_" in response.data or b"python_" in response.data
