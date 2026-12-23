
from flask import Flask
from prometheus_flask_exporter import PrometheusMetrics

from .config import Config
from .extensions import db
from .routes import api


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.from_object(Config)

    if test_config:
        app.config.update(test_config)

    db.init_app(app)

    metrics = PrometheusMetrics.for_app_factory(
        path="/metrics",
        export_defaults=True,
    )
    metrics.init_app(app)

    app.register_blueprint(api, url_prefix="/api")

    with app.app_context():
        if app.config.get("AUTO_CREATE_DB", True):
            db.create_all()

    if app.config.get("START_SCHEDULER", True):
        from .services.scheduler import start_scheduler
        start_scheduler(app)

    return app
