"""Flask blueprints package."""

from routes.api import api_bp
from routes.views import views_bp

__all__ = ["views_bp", "api_bp"]
