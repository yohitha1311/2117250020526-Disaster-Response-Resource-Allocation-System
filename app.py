"""Main Flask application factory and entry point."""

from flask import Flask

from config import Config
from database.db import init_db, seed_database
from routes.api import api_bp
from routes.views import views_bp
from services.allocator import AllocationService
from services.system_state import SystemState


def create_app(test_config=None):
    """Create and configure the Disaster Response Resource Allocation System Flask app."""
    app = Flask(__name__)
    app.config.from_object(Config)

    if test_config:
        app.config.update(test_config)

    db_path = app.config["DATABASE_PATH"]
    init_db(db_path)
    seed_database(db_path)

    system_state = SystemState(db_path=db_path)
    allocation_service = AllocationService(system_state)

    app.extensions["system_state"] = system_state
    app.extensions["allocation_service"] = allocation_service

    app.register_blueprint(views_bp)
    app.register_blueprint(api_bp)

    return app


app = create_app()

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
