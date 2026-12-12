"""Application configuration for the Disaster Response Resource Allocation System."""

import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DATABASE_DIR = os.path.join(BASE_DIR, "database")
DATABASE_PATH = os.path.join(DATABASE_DIR, "disaster_response.db")


class Config:
    """Flask configuration defaults."""

    SECRET_KEY = os.environ.get("SECRET_KEY", "disaster-response-dev-key-2026")
    DATABASE_PATH = os.environ.get("DATABASE_PATH", DATABASE_PATH)
    JSON_SORT_KEYS = False

    # Priority calculation weights for emergency requests
    SEVERITY_WEIGHTS = {
        "Critical": 100,
        "High": 70,
        "Medium": 40,
        "Low": 15,
    }
