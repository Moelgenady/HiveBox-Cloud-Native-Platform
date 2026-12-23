from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.executors.pool import ThreadPoolExecutor
from .cache import refresh_cache
from .storage import store_snapshot

_scheduler = None


def _refresh_and_store(app):
    with app.app_context():
        try:
            payload = refresh_cache()
            store_snapshot(payload)
        except Exception:
            app.logger.exception("Scheduled refresh/store job failed")


def start_scheduler(app):
    global _scheduler
    if _scheduler and _scheduler.running:
        return
    scheduler = BackgroundScheduler(
        executors={"default": ThreadPoolExecutor(1)},
        timezone="UTC",
    )
    scheduler.add_job(
        _refresh_and_store,
        "interval",
        seconds=app.config["CACHE_REFRESH_SECONDS"],
        args=[app],
        id="refresh-and-store",
        max_instances=1,
        coalesce=True,
    )
    scheduler.start()
    _scheduler = scheduler
