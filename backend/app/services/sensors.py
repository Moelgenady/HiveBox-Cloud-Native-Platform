from datetime import datetime, timezone, timedelta
import requests


def _measurement_value(box, keywords):
    for sensor in box.get("sensors", []):
        sensor_type = str(sensor.get("sensorType", "")).lower()
        if any(word in sensor_type for word in keywords):
            value = sensor.get("lastMeasurement", {}).get("value")
            try:
                return float(value) if value is not None else None
            except (TypeError, ValueError):
                return None
    return None


def fetch_box(box_id, config):
    url = f"{config['SENSEMAP_API_BASE_URL'].rstrip('/')}/boxes/{box_id}"
    response = requests.get(url, timeout=15)
    response.raise_for_status()
    box = response.json()

    updated = box.get("updatedAt")
    if not updated:
        raise ValueError("senseBox response has no updatedAt timestamp")

    timestamp = datetime.fromisoformat(updated.replace("Z", "+00:00"))
    if timestamp.tzinfo is None:
        timestamp = timestamp.replace(tzinfo=timezone.utc)
    if datetime.now(timezone.utc) - timestamp > timedelta(
        hours=config["MAX_DATA_AGE_HOURS"]
    ):
        raise ValueError("Sensor data is older than MAX_DATA_AGE_HOURS")

    return {
        "box_id": box_id,
        "name": box.get("name"),
        "updated_at": timestamp.isoformat(),
        "temperature": _measurement_value(box, ["temperature", "temperatur"]),
        "humidity": _measurement_value(box, ["humidity", "feuchtigkeit"]),
        "pressure": _measurement_value(box, ["pressure", "druck"]),
        "raw": box,
        "accessible": True,
    }


def fetch_all(config):
    results = []
    for box_id in config["SENSEBOX_IDS"]:
        try:
            result = fetch_box(box_id, config)
            SENSOR_RESULT = "success"
            results.append(result)
        except Exception as exc:
            SENSOR_RESULT = "failure"
            results.append({"box_id": box_id, "accessible": False, "error": str(exc)})
        from ..metrics import SENSOR_FETCH_TOTAL
        SENSOR_FETCH_TOTAL.labels(result=SENSOR_RESULT).inc()
    return results


def summarize(box_results):
    accessible = [box for box in box_results if box.get("accessible")]

    def average(key):
        values = [box.get(key) for box in accessible if box.get(key) is not None]
        return round(sum(values) / len(values), 2) if values else None

    temperature = average("temperature")
    if temperature is None:
        status = "Unknown"
    elif temperature < 10:
        status = "Too Cold"
    elif temperature <= 37:
        status = "Good"
    else:
        status = "Too Hot"

    return {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "configured_senseboxes": len(box_results),
        "accessible_senseboxes": len(accessible),
        "temperature_average": temperature,
        "temperature_status": status,
        "humidity_average": average("humidity"),
        "pressure_average": average("pressure"),
        "senseboxes": box_results,
    }
