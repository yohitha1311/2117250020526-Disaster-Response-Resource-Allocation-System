"""Frontend HTML page routes for all six system modules."""

from flask import Blueprint, render_template

views_bp = Blueprint("views", __name__)


@views_bp.route("/")
def dashboard():
    return render_template("dashboard.html", active_page="dashboard")


@views_bp.route("/areas")
def areas():
    return render_template("areas.html", active_page="areas")


@views_bp.route("/inventory")
def inventory():
    return render_template("inventory.html", active_page="inventory")


@views_bp.route("/requests")
def requests_page():
    return render_template("requests.html", active_page="requests")


@views_bp.route("/allocations")
def allocations():
    return render_template("allocations.html", active_page="allocations")


@views_bp.route("/reports")
def reports():
    return render_template("reports.html", active_page="reports")
