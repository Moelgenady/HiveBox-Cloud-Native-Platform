from prometheus_client import Counter, Gauge

SENSOR_FETCH_TOTAL = Counter(
    "hivebox_sensor_fetch_total", "Sensor fetch attempts", ["result"]
)
CACHE_REFRESH_TOTAL = Counter(
    "hivebox_cache_refresh_total", "Cache refresh attempts", ["result"]
)
SNAPSHOT_STORE_TOTAL = Counter(
    "hivebox_snapshot_store_total", "Snapshot storage attempts", ["result"]
)
SENSEBOXES_CONFIGURED = Gauge(
    "hivebox_senseboxes_configured", "Configured senseBoxes"
)
SENSEBOXES_ACCESSIBLE = Gauge(
    "hivebox_senseboxes_accessible", "Accessible senseBoxes"
)
