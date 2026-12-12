"""SQLite database initialization, connection management, and initial seed data."""

import os
import sqlite3

from config import Config

SCHEMA_FILE = os.path.join(os.path.dirname(__file__), "schema.sql")


def get_db_connection(db_path=None):
    """Open a SQLite connection with dictionary-style Row access and foreign keys enabled."""
    target_path = db_path or Config.DATABASE_PATH
    os.makedirs(os.path.dirname(target_path), exist_ok=True)
    conn = sqlite3.connect(target_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db(db_path=None):
    """Create database tables from schema.sql if they do not already exist."""
    conn = get_db_connection(db_path)
    try:
        with open(SCHEMA_FILE, "r", encoding="utf-8") as f:
            conn.executescript(f.read())
        conn.commit()
    finally:
        conn.close()


def calculate_priority_score(urgency, affected_population, quantity_requested):
    """Compute composite numeric priority score for Max-Heap triage."""
    severity_weight = Config.SEVERITY_WEIGHTS.get(urgency, 15)
    pop_factor = min(50.0, (affected_population or 0) / 150.0)
    qty_factor = min(20.0, (quantity_requested or 0) * 0.25)
    return round(severity_weight + pop_factor + qty_factor, 2)


def seed_database(db_path=None):
    """Populate initial realistic disaster areas, roads, resources, requests, and allocations."""
    conn = get_db_connection(db_path)
    try:
        existing_count = conn.execute("SELECT COUNT(*) FROM disaster_areas").fetchone()[0]
        if existing_count > 0:
            return

        areas = [
            ("Central Logistics Hub", "Central Metro", "Supply Depot", "Low", 0, "Contained", 1, 50.0, 50.0),
            ("North Coast Supply Base", "Northern Bay", "Supply Depot", "Low", 0, "Contained", 1, 18.0, 20.0),
            ("Riverdale Flood Zone", "East Valley", "Flood", "Critical", 4200, "Active", 0, 82.0, 28.0),
            ("Oakridge Earthquake Sector", "West Ridge", "Earthquake", "Critical", 6500, "Active", 0, 18.0, 72.0),
            ("Pinehill Wildfire Perimeter", "North Highlands", "Wildfire", "High", 2100, "Active", 0, 54.0, 15.0),
            ("Harborview Storm District", "South Coast", "Cyclone", "High", 3400, "Active", 0, 80.0, 78.0),
            ("Meadowbrook Relief Camp", "South Plains", "Landslide", "Medium", 1200, "Contained", 0, 46.0, 84.0),
        ]
        conn.executemany(
            """
            INSERT INTO disaster_areas
            (name, region, disaster_type, severity, affected_population, status, is_supply_hub, pos_x, pos_y)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            areas,
        )

        # Fetch inserted area IDs by name
        area_map = {
            row["name"]: row["id"]
            for row in conn.execute("SELECT id, name FROM disaster_areas").fetchall()
        }

        roads = [
            ("Central Logistics Hub", "Pinehill Wildfire Perimeter", 14.0, "Open"),
            ("Central Logistics Hub", "Riverdale Flood Zone", 22.0, "Damaged"),
            ("Central Logistics Hub", "Oakridge Earthquake Sector", 26.0, "Open"),
            ("Central Logistics Hub", "Harborview Storm District", 24.0, "Open"),
            ("Central Logistics Hub", "Meadowbrook Relief Camp", 18.0, "Open"),
            ("North Coast Supply Base", "Pinehill Wildfire Perimeter", 19.0, "Open"),
            ("North Coast Supply Base", "Oakridge Earthquake Sector", 30.0, "Blocked"),
            ("Pinehill Wildfire Perimeter", "Riverdale Flood Zone", 16.0, "Open"),
            ("Oakridge Earthquake Sector", "Meadowbrook Relief Camp", 15.0, "Open"),
            ("Meadowbrook Relief Camp", "Harborview Storm District", 20.0, "Open"),
        ]
        for src, dst, dist, status in roads:
            conn.execute(
                """
                INSERT INTO road_connections (source_area_id, target_area_id, distance_km, road_status)
                VALUES (?, ?, ?, ?)
                """,
                (area_map[src], area_map[dst], dist, status),
            )

        resources = [
            ("Emergency Trauma Kits", "Medical", 280, "kits", 50, area_map["Central Logistics Hub"]),
            ("Potable Water Pallets", "Food & Water", 520, "pallets", 100, area_map["Central Logistics Hub"]),
            ("Thermal Shelter Tents", "Shelter", 180, "units", 40, area_map["North Coast Supply Base"]),
            ("Heavy Rescue Toolkits", "Rescue Gear", 75, "sets", 20, area_map["Central Logistics Hub"]),
            ("Portable Diesel Generators", "Fuel & Power", 45, "units", 15, area_map["North Coast Supply Base"]),
            ("Ready-to-Eat Meal Crates", "Food & Water", 410, "crates", 80, area_map["North Coast Supply Base"]),
            ("Pediatric & IV Medical Packs", "Medical", 18, "packs", 25, area_map["Central Logistics Hub"]),
        ]
        conn.executemany(
            """
            INSERT INTO resources (name, category, quantity, unit, min_threshold, hub_area_id)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            resources,
        )

        res_map = {
            row["name"]: row["id"]
            for row in conn.execute("SELECT id, name FROM resources").fetchall()
        }

        seed_requests = [
            (
                area_map["Oakridge Earthquake Sector"],
                res_map["Emergency Trauma Kits"],
                60,
                "Critical",
                "Dr. Elena Vance",
                "Collapsed clinic requires immediate trauma & surgical kits.",
                "Triaged",
            ),
            (
                area_map["Riverdale Flood Zone"],
                res_map["Potable Water Pallets"],
                120,
                "Critical",
                "Capt. Marcus Reid",
                "Water treatment plant offline due to rising floodwater.",
                "Triaged",
            ),
            (
                area_map["Pinehill Wildfire Perimeter"],
                res_map["Thermal Shelter Tents"],
                40,
                "High",
                "Sarah Lin",
                "Evacuated families stationed at northern ridge staging area.",
                "Triaged",
            ),
            (
                area_map["Harborview Storm District"],
                res_map["Portable Diesel Generators"],
                12,
                "High",
                "Chief Owen Brooks",
                "Coastal shelter grid outage affecting triage center.",
                "Triaged",
            ),
            (
                area_map["Meadowbrook Relief Camp"],
                res_map["Ready-to-Eat Meal Crates"],
                55,
                "Medium",
                "Nadia Patel",
                "Standard 48-hour ration replenishment for camp kitchen.",
                "Queued",
            ),
            (
                area_map["Riverdale Flood Zone"],
                res_map["Heavy Rescue Toolkits"],
                15,
                "High",
                "Lt. Jonah Kim",
                "Swift-water boat and cutting tools deployed.",
                "Allocated",
            ),
            (
                area_map["Oakridge Earthquake Sector"],
                res_map["Ready-to-Eat Meal Crates"],
                80,
                "Critical",
                "Dr. Elena Vance",
                "Emergency food rations air/road convoy dispatched.",
                "Delivered",
            ),
        ]

        pop_lookup = {
            row["id"]: row["affected_population"]
            for row in conn.execute("SELECT id, affected_population FROM disaster_areas").fetchall()
        }

        for area_id, res_id, qty, urgency, requester, notes, status in seed_requests:
            score = calculate_priority_score(urgency, pop_lookup[area_id], qty)
            conn.execute(
                """
                INSERT INTO emergency_requests
                (area_id, resource_id, quantity_requested, urgency, priority_score, requester_name, notes, status)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (area_id, res_id, qty, urgency, score, requester, notes, status),
            )

        req_rows = conn.execute(
            "SELECT id, area_id, resource_id, quantity_requested, priority_score, status FROM emergency_requests"
        ).fetchall()

        for req in req_rows:
            if req["status"] in ("Allocated", "Delivered"):
                hub_id = (
                    area_map["Central Logistics Hub"]
                    if req["resource_id"] == res_map["Heavy Rescue Toolkits"]
                    else area_map["North Coast Supply Base"]
                )
                if req["area_id"] == area_map["Riverdale Flood Zone"]:
                    route_ids = f"[{hub_id}, {area_map['Pinehill Wildfire Perimeter']}, {area_map['Riverdale Flood Zone']}]"
                    route_names = "Central Logistics Hub -> Pinehill Wildfire Perimeter -> Riverdale Flood Zone"
                    dist = 30.0
                else:
                    route_ids = f"[{hub_id}, {area_map['Pinehill Wildfire Perimeter']}, {area_map['Central Logistics Hub']}, {area_map['Oakridge Earthquake Sector']}]"
                    route_names = "North Coast Supply Base -> Pinehill Wildfire Perimeter -> Central Logistics Hub -> Oakridge Earthquake Sector"
                    dist = 59.0
                dispatch_status = "Delivered" if req["status"] == "Delivered" else "In Transit"
                conn.execute(
                    """
                    INSERT INTO allocations
                    (request_id, area_id, resource_id, source_hub_id, quantity_allocated, priority_score,
                     route_path, route_names, total_distance_km, dispatch_status)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        req["id"],
                        req["area_id"],
                        req["resource_id"],
                        hub_id,
                        req["quantity_requested"],
                        req["priority_score"],
                        route_ids,
                        route_names,
                        dist,
                        dispatch_status,
                    ),
                )

        conn.commit()
    finally:
        conn.close()
