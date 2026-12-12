"""REST API endpoints for Disaster Response Resource Allocation System."""

import csv
import io
import sqlite3

from flask import Blueprint, Response, current_app, jsonify, request

from database.db import calculate_priority_score, get_db_connection

api_bp = Blueprint("api", __name__, url_prefix="/api")


def _state():
    return current_app.extensions["system_state"]


def _allocator():
    return current_app.extensions["allocation_service"]


def _db():
    return get_db_connection(current_app.config["DATABASE_PATH"])


# ---------------------------------------------------------------------------
# Dashboard & Live Data Structures Inspection
# ---------------------------------------------------------------------------


@api_bp.route("/dashboard", methods=["GET"])
def get_dashboard():
    state = _state()
    snapshot = state.get_data_structures_snapshot()

    conn = _db()
    try:
        areas = [dict(r) for r in conn.execute("SELECT * FROM disaster_areas").fetchall()]
        resources = [dict(r) for r in conn.execute("SELECT * FROM resources").fetchall()]
        requests_rows = [
            dict(r)
            for r in conn.execute(
                """
                SELECT er.*, da.name AS area_name, res.name AS resource_name, res.unit
                FROM emergency_requests er
                JOIN disaster_areas da ON er.area_id = da.id
                JOIN resources res ON er.resource_id = res.id
                ORDER BY er.id DESC
                """
            ).fetchall()
        ]
        allocations = [
            dict(r)
            for r in conn.execute(
                """
                SELECT al.*, da.name AS area_name, res.name AS resource_name,
                       res.unit, hub.name AS hub_name
                FROM allocations al
                JOIN disaster_areas da ON al.area_id = da.id
                JOIN resources res ON al.resource_id = res.id
                JOIN disaster_areas hub ON al.source_hub_id = hub.id
                ORDER BY al.id DESC
                LIMIT 8
                """
            ).fetchall()
        ]
    finally:
        conn.close()

    disaster_zones = [a for a in areas if not a["is_supply_hub"]]
    critical_zones = [a for a in disaster_zones if a["severity"] == "Critical" and a["status"] == "Active"]
    total_units = sum(r["quantity"] for r in resources)
    low_stock = [r for r in resources if r["quantity"] <= r["min_threshold"]]
    pending_requests = [r for r in requests_rows if r["status"] in ("Queued", "Triaged")]
    completed_allocations = conn_count = len([r for r in requests_rows if r["status"] in ("Allocated", "Delivered")])
    _ = conn_count

    return jsonify(
        {
            "kpis": {
                "total_zones": len(disaster_zones),
                "critical_zones": len(critical_zones),
                "supply_hubs": len([a for a in areas if a["is_supply_hub"]]),
                "total_resource_units": total_units,
                "low_stock_count": len(low_stock),
                "pending_requests": len(pending_requests),
                "queued_count": snapshot["queue"]["size"],
                "heap_count": snapshot["priority_queue"]["size"],
                "completed_allocations": completed_allocations,
            },
            "low_stock_resources": low_stock,
            "recent_allocations": allocations,
            "recent_requests": requests_rows[:6],
            "data_structures": snapshot,
        }
    )


@api_bp.route("/data-structures", methods=["GET"])
def get_data_structures():
    return jsonify(_state().get_data_structures_snapshot())


# ---------------------------------------------------------------------------
# Module 2: Disaster Area & Road Network Management
# ---------------------------------------------------------------------------


@api_bp.route("/areas", methods=["GET"])
def list_areas():
    state = _state()
    state.sync_from_db()
    areas = sorted(state.area_dict.values(), key=lambda x: (not bool(x["is_supply_hub"]), x["id"]))
    return jsonify({"areas": areas})


@api_bp.route("/areas", methods=["POST"])
def create_area():
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    region = (data.get("region") or "").strip()
    disaster_type = (data.get("disaster_type") or "Flood").strip()
    severity = data.get("severity") or "Medium"
    affected_population = int(data.get("affected_population") or 0)
    status = data.get("status") or "Active"
    is_supply_hub = 1 if data.get("is_supply_hub") else 0
    pos_x = float(data.get("pos_x") if data.get("pos_x") is not None else 50.0)
    pos_y = float(data.get("pos_y") if data.get("pos_y") is not None else 50.0)

    if not name or not region:
        return jsonify({"error": "Area name and region are required."}), 400
    if affected_population < 0:
        return jsonify({"error": "Affected population cannot be negative."}), 400

    conn = _db()
    try:
        cursor = conn.execute(
            """
            INSERT INTO disaster_areas
            (name, region, disaster_type, severity, affected_population, status, is_supply_hub, pos_x, pos_y)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (name, region, disaster_type, severity, affected_population, status, is_supply_hub, pos_x, pos_y),
        )
        conn.commit()
        new_id = cursor.lastrowid
    except sqlite3.IntegrityError:
        return jsonify({"error": f"An area named '{name}' already exists."}), 409
    finally:
        conn.close()

    state = _state()
    state.sync_from_db()
    return jsonify({"message": "Disaster area created.", "area": state.area_dict.get(new_id)}), 201


@api_bp.route("/areas/<int:area_id>", methods=["PUT"])
def update_area(area_id):
    data = request.get_json(silent=True) or {}
    conn = _db()
    try:
        existing = conn.execute("SELECT * FROM disaster_areas WHERE id = ?", (area_id,)).fetchone()
        if not existing:
            return jsonify({"error": "Disaster area not found."}), 404

        name = (data.get("name") or existing["name"]).strip()
        region = (data.get("region") or existing["region"]).strip()
        disaster_type = (data.get("disaster_type") or existing["disaster_type"]).strip()
        severity = data.get("severity") or existing["severity"]
        affected_population = (
            int(data["affected_population"])
            if data.get("affected_population") is not None
            else existing["affected_population"]
        )
        status = data.get("status") or existing["status"]
        is_supply_hub = (
            1 if data["is_supply_hub"] else 0
            if "is_supply_hub" in data
            else existing["is_supply_hub"]
        )
        pos_x = float(data["pos_x"]) if data.get("pos_x") is not None else existing["pos_x"]
        pos_y = float(data["pos_y"]) if data.get("pos_y") is not None else existing["pos_y"]

        conn.execute(
            """
            UPDATE disaster_areas
            SET name = ?, region = ?, disaster_type = ?, severity = ?,
                affected_population = ?, status = ?, is_supply_hub = ?, pos_x = ?, pos_y = ?
            WHERE id = ?
            """,
            (name, region, disaster_type, severity, affected_population, status, is_supply_hub, pos_x, pos_y, area_id),
        )
        conn.commit()
    except sqlite3.IntegrityError:
        return jsonify({"error": "Area name must be unique."}), 409
    finally:
        conn.close()

    state = _state()
    state.sync_from_db()
    return jsonify({"message": "Disaster area updated.", "area": state.area_dict.get(area_id)})


@api_bp.route("/areas/<int:area_id>", methods=["DELETE"])
def delete_area(area_id):
    conn = _db()
    try:
        cur = conn.execute("DELETE FROM disaster_areas WHERE id = ?", (area_id,))
        conn.commit()
        if cur.rowcount == 0:
            return jsonify({"error": "Disaster area not found."}), 404
    finally:
        conn.close()

    _state().sync_from_db()
    return jsonify({"message": "Disaster area deleted."})


@api_bp.route("/roads", methods=["GET"])
def list_roads():
    state = _state()
    state.sync_from_db()
    edges = state.road_graph.get_all_edges(deduplicate=True)
    for edge in edges:
        src = state.area_dict.get(edge["source"])
        dst = state.area_dict.get(edge["destination"])
        edge["source_name"] = src["name"] if src else f"Area {edge['source']}"
        edge["destination_name"] = dst["name"] if dst else f"Area {edge['destination']}"
    return jsonify(
        {
            "roads": edges,
            "adjacency_list": state.road_graph.to_adjacency_dict(),
            "nodes": state.road_graph.get_all_nodes(),
        }
    )


@api_bp.route("/roads", methods=["POST"])
def create_road():
    data = request.get_json(silent=True) or {}
    try:
        src = int(data.get("source_area_id"))
        dst = int(data.get("target_area_id"))
        distance_km = float(data.get("distance_km"))
    except (TypeError, ValueError):
        return jsonify({"error": "Valid source, destination, and distance (km) are required."}), 400

    road_status = data.get("road_status") or "Open"
    if src == dst:
        return jsonify({"error": "Source and destination cannot be the same area."}), 400
    if distance_km <= 0:
        return jsonify({"error": "Distance must be greater than 0 km."}), 400

    a, b = min(src, dst), max(src, dst)
    conn = _db()
    try:
        conn.execute(
            """
            INSERT INTO road_connections (source_area_id, target_area_id, distance_km, road_status)
            VALUES (?, ?, ?, ?)
            """,
            (a, b, distance_km, road_status),
        )
        conn.commit()
    except sqlite3.IntegrityError:
        return jsonify({"error": "A road connection between these two areas already exists."}), 409
    finally:
        conn.close()

    _state().sync_from_db()
    return jsonify({"message": "Road connection added to Graph."}), 201


@api_bp.route("/roads/<int:road_id>", methods=["PUT"])
def update_road(road_id):
    data = request.get_json(silent=True) or {}
    conn = _db()
    try:
        existing = conn.execute("SELECT * FROM road_connections WHERE id = ?", (road_id,)).fetchone()
        if not existing:
            return jsonify({"error": "Road connection not found."}), 404

        distance_km = float(data.get("distance_km") or existing["distance_km"])
        road_status = data.get("road_status") or existing["road_status"]
        conn.execute(
            "UPDATE road_connections SET distance_km = ?, road_status = ? WHERE id = ?",
            (distance_km, road_status, road_id),
        )
        conn.commit()
    finally:
        conn.close()

    _state().sync_from_db()
    return jsonify({"message": "Road connection updated."})


@api_bp.route("/roads/<int:road_id>", methods=["DELETE"])
def delete_road(road_id):
    conn = _db()
    try:
        cur = conn.execute("DELETE FROM road_connections WHERE id = ?", (road_id,))
        conn.commit()
        if cur.rowcount == 0:
            return jsonify({"error": "Road connection not found."}), 404
    finally:
        conn.close()

    _state().sync_from_db()
    return jsonify({"message": "Road connection removed from Graph."})


@api_bp.route("/graph/shortest-path", methods=["GET"])
def shortest_path():
    try:
        source = int(request.args.get("source"))
        target = int(request.args.get("target"))
    except (TypeError, ValueError):
        return jsonify({"error": "Provide integer 'source' and 'target' area IDs."}), 400

    state = _state()
    state.sync_from_db()
    result = state.road_graph.shortest_path_dijkstra(source, target, only_open=True)
    bfs_order = state.road_graph.bfs_reachable(source, only_open=True)
    path_names = [
        state.area_dict.get(nid, {}).get("name", f"Area {nid}") for nid in result["path"]
    ]
    return jsonify(
        {
            "reachable": result["reachable"],
            "distance_km": result["distance"],
            "path_ids": result["path"],
            "path_names": path_names,
            "bfs_reachable_ids": bfs_order,
        }
    )


# ---------------------------------------------------------------------------
# Module 3: Resource Inventory Management
# ---------------------------------------------------------------------------


@api_bp.route("/resources", methods=["GET"])
def list_resources():
    state = _state()
    state.sync_from_db()
    category = (request.args.get("category") or "").strip()
    search = (request.args.get("search") or "").strip().lower()

    items = state.resource_dict.values()
    if category and category != "All":
        items = [r for r in items if r["category"] == category]
    if search:
        items = [
            r
            for r in items
            if search in r["name"].lower()
            or search in r["category"].lower()
            or search in (r.get("hub_name") or "").lower()
        ]

    items.sort(key=lambda r: r["id"])
    return jsonify({"resources": items, "dictionary_stats": state.resource_dict.stats()})


@api_bp.route("/resources", methods=["POST"])
def create_resource():
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    category = data.get("category") or "Medical"
    unit = (data.get("unit") or "units").strip()
    try:
        quantity = int(data.get("quantity") or 0)
        min_threshold = int(data.get("min_threshold") or 20)
        hub_area_id = int(data.get("hub_area_id"))
    except (TypeError, ValueError):
        return jsonify({"error": "Valid quantity, threshold, and storage hub are required."}), 400

    if not name or quantity < 0 or min_threshold < 0:
        return jsonify({"error": "Name is required and quantities must be non-negative."}), 400

    conn = _db()
    try:
        cur = conn.execute(
            """
            INSERT INTO resources (name, category, quantity, unit, min_threshold, hub_area_id)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (name, category, quantity, unit, min_threshold, hub_area_id),
        )
        conn.commit()
        new_id = cur.lastrowid
    finally:
        conn.close()

    state = _state()
    state.sync_from_db()
    return jsonify({"message": "Resource added to inventory.", "resource": state.resource_dict.get(new_id)}), 201


@api_bp.route("/resources/<int:resource_id>", methods=["PUT"])
def update_resource(resource_id):
    data = request.get_json(silent=True) or {}
    conn = _db()
    try:
        existing = conn.execute("SELECT * FROM resources WHERE id = ?", (resource_id,)).fetchone()
        if not existing:
            return jsonify({"error": "Resource not found."}), 404

        name = (data.get("name") or existing["name"]).strip()
        category = data.get("category") or existing["category"]
        quantity = int(data["quantity"]) if data.get("quantity") is not None else existing["quantity"]
        unit = (data.get("unit") or existing["unit"]).strip()
        min_threshold = (
            int(data["min_threshold"]) if data.get("min_threshold") is not None else existing["min_threshold"]
        )
        hub_area_id = int(data["hub_area_id"]) if data.get("hub_area_id") is not None else existing["hub_area_id"]

        if quantity < 0 or min_threshold < 0:
            return jsonify({"error": "Quantities must be non-negative."}), 400

        conn.execute(
            """
            UPDATE resources
            SET name = ?, category = ?, quantity = ?, unit = ?, min_threshold = ?,
                hub_area_id = ?, updated_at = datetime('now')
            WHERE id = ?
            """,
            (name, category, quantity, unit, min_threshold, hub_area_id, resource_id),
        )
        conn.commit()
    finally:
        conn.close()

    state = _state()
    state.sync_from_db()
    return jsonify({"message": "Resource updated.", "resource": state.resource_dict.get(resource_id)})


@api_bp.route("/resources/<int:resource_id>/restock", methods=["POST"])
def restock_resource(resource_id):
    data = request.get_json(silent=True) or {}
    try:
        amount = int(data.get("amount"))
    except (TypeError, ValueError):
        return jsonify({"error": "Valid restock amount is required."}), 400

    if amount <= 0:
        return jsonify({"error": "Restock amount must be positive."}), 400

    conn = _db()
    try:
        cur = conn.execute(
            "UPDATE resources SET quantity = quantity + ?, updated_at = datetime('now') WHERE id = ?",
            (amount, resource_id),
        )
        conn.commit()
        if cur.rowcount == 0:
            return jsonify({"error": "Resource not found."}), 404
    finally:
        conn.close()

    state = _state()
    state.sync_from_db()
    return jsonify({"message": f"Added {amount} units to stock.", "resource": state.resource_dict.get(resource_id)})


@api_bp.route("/resources/<int:resource_id>", methods=["DELETE"])
def delete_resource(resource_id):
    conn = _db()
    try:
        cur = conn.execute("DELETE FROM resources WHERE id = ?", (resource_id,))
        conn.commit()
        if cur.rowcount == 0:
            return jsonify({"error": "Resource not found."}), 404
    finally:
        conn.close()

    _state().sync_from_db()
    return jsonify({"message": "Resource deleted from inventory."})


# ---------------------------------------------------------------------------
# Module 4: Emergency Request Management (FIFO Queue -> Max-Heap)
# ---------------------------------------------------------------------------


@api_bp.route("/requests", methods=["GET"])
def list_requests():
    state = _state()
    state.sync_from_db()
    conn = _db()
    try:
        rows = [
            dict(r)
            for r in conn.execute(
                """
                SELECT er.*, da.name AS area_name, da.severity AS area_severity,
                       da.affected_population, res.name AS resource_name, res.unit,
                       res.quantity AS available_stock
                FROM emergency_requests er
                JOIN disaster_areas da ON er.area_id = da.id
                JOIN resources res ON er.resource_id = res.id
                ORDER BY er.id DESC
                """
            ).fetchall()
        ]
    finally:
        conn.close()

    return jsonify(
        {
            "requests": rows,
            "fifo_queue": state.intake_queue.to_list(),
            "priority_heap": state.priority_heap.to_sorted_list(),
        }
    )


@api_bp.route("/requests", methods=["POST"])
def create_request():
    data = request.get_json(silent=True) or {}
    try:
        area_id = int(data.get("area_id"))
        resource_id = int(data.get("resource_id"))
        quantity_requested = int(data.get("quantity_requested"))
    except (TypeError, ValueError):
        return jsonify({"error": "Valid disaster area, resource, and quantity are required."}), 400

    if quantity_requested <= 0:
        return jsonify({"error": "Requested quantity must be greater than zero."}), 400

    urgency = data.get("urgency") or "High"
    requester_name = (data.get("requester_name") or "Field Coordinator").strip()
    notes = (data.get("notes") or "").strip()
    auto_triage = bool(data.get("auto_triage", False))
    initial_status = "Triaged" if auto_triage else "Queued"

    state = _state()
    state.sync_from_db()
    area = state.area_dict.get(area_id)
    res = state.resource_dict.get(resource_id)
    if not area or not res:
        return jsonify({"error": "Selected disaster area or resource does not exist."}), 404

    score = calculate_priority_score(urgency, area["affected_population"], quantity_requested)

    conn = _db()
    try:
        cur = conn.execute(
            """
            INSERT INTO emergency_requests
            (area_id, resource_id, quantity_requested, urgency, priority_score, requester_name, notes, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (area_id, resource_id, quantity_requested, urgency, score, requester_name, notes, initial_status),
        )
        conn.commit()
        new_id = cur.lastrowid
    finally:
        conn.close()

    state.sync_from_db()
    msg = (
        f"Emergency Request #{new_id} submitted directly to Priority Heap (Score: {score})."
        if auto_triage
        else f"Emergency Request #{new_id} added to FIFO Intake Queue (Score: {score})."
    )
    return jsonify({"message": msg, "request_id": new_id, "priority_score": score}), 201


@api_bp.route("/requests/triage-next", methods=["POST"])
def triage_next_request():
    result = _allocator().promote_next_queued_request()
    code = 200 if result["success"] else 400
    return jsonify(result), code


@api_bp.route("/requests/triage-all", methods=["POST"])
def triage_all_requests():
    result = _allocator().promote_all_queued_requests()
    code = 200 if result["success"] else 400
    return jsonify(result), code


@api_bp.route("/requests/<int:request_id>/cancel", methods=["PUT"])
def cancel_request(request_id):
    conn = _db()
    try:
        existing = conn.execute("SELECT status FROM emergency_requests WHERE id = ?", (request_id,)).fetchone()
        if not existing:
            return jsonify({"error": "Emergency request not found."}), 404
        if existing["status"] in ("Allocated", "Delivered"):
            return jsonify({"error": "Cannot cancel a request that has already been allocated."}), 400
        conn.execute("UPDATE emergency_requests SET status = 'Cancelled' WHERE id = ?", (request_id,))
        conn.commit()
    finally:
        conn.close()

    _state().sync_from_db()
    return jsonify({"message": f"Request #{request_id} cancelled."})


# ---------------------------------------------------------------------------
# Module 5: Priority-Based Resource Allocation
# ---------------------------------------------------------------------------


@api_bp.route("/allocations", methods=["GET"])
def list_allocations():
    state = _state()
    state.sync_from_db()
    allocator = _allocator()

    heap_candidates = []
    for entry in state.priority_heap.to_sorted_list():
        item = dict(entry["item"])
        plan = allocator.find_best_route_for_request(item)
        item["route_preview"] = {
            "feasible": plan["feasible"],
            "reason": plan.get("reason", ""),
            "route_names": plan.get("route_names", "Unavailable"),
            "distance_km": plan.get("distance_km"),
            "source_hub_name": plan.get("source_hub_name"),
        }
        heap_candidates.append(item)

    conn = _db()
    try:
        allocations = [
            dict(r)
            for r in conn.execute(
                """
                SELECT al.*, da.name AS area_name, res.name AS resource_name,
                       res.unit, res.category, hub.name AS hub_name
                FROM allocations al
                JOIN disaster_areas da ON al.area_id = da.id
                JOIN resources res ON al.resource_id = res.id
                JOIN disaster_areas hub ON al.source_hub_id = hub.id
                ORDER BY al.id DESC
                """
            ).fetchall()
        ]
    finally:
        conn.close()

    return jsonify(
        {
            "heap_candidates": heap_candidates,
            "heap_array": state.priority_heap.to_heap_array(),
            "queued_count": state.intake_queue.size(),
            "allocations": allocations,
        }
    )


@api_bp.route("/allocations/allocate-next", methods=["POST"])
def allocate_next():
    result = _allocator().allocate_next_priority_request()
    code = 200 if result["success"] else 400
    return jsonify(result), code


@api_bp.route("/allocations/auto-allocate", methods=["POST"])
def auto_allocate():
    result = _allocator().auto_allocate_all()
    code = 200 if result["success"] else 400
    return jsonify(result), code


@api_bp.route("/allocations/allocate/<int:request_id>", methods=["POST"])
def allocate_specific(request_id):
    result = _allocator().allocate_specific_request(request_id)
    code = 200 if result["success"] else 400
    return jsonify(result), code


@api_bp.route("/allocations/<int:alloc_id>/status", methods=["PUT"])
def update_allocation_status(alloc_id):
    data = request.get_json(silent=True) or {}
    new_status = data.get("dispatch_status")
    if new_status not in ("Dispatched", "In Transit", "Delivered"):
        return jsonify({"error": "Invalid dispatch status."}), 400

    conn = _db()
    try:
        existing = conn.execute("SELECT request_id FROM allocations WHERE id = ?", (alloc_id,)).fetchone()
        if not existing:
            return jsonify({"error": "Allocation record not found."}), 404
        conn.execute(
            "UPDATE allocations SET dispatch_status = ? WHERE id = ?",
            (new_status, alloc_id),
        )
        if new_status == "Delivered":
            conn.execute(
                "UPDATE emergency_requests SET status = 'Delivered' WHERE id = ?",
                (existing["request_id"],),
            )
        conn.commit()
    finally:
        conn.close()

    _state().sync_from_db()
    return jsonify({"message": f"Dispatch #{alloc_id} updated to {new_status}."})


# ---------------------------------------------------------------------------
# Module 6: Reports & Analytics
# ---------------------------------------------------------------------------


@api_bp.route("/reports/summary", methods=["GET"])
def reports_summary():
    conn = _db()
    try:
        by_category = [
            dict(r)
            for r in conn.execute(
                """
                SELECT res.category,
                       COUNT(al.id) AS allocation_count,
                       COALESCE(SUM(al.quantity_allocated), 0) AS total_allocated
                FROM resources res
                LEFT JOIN allocations al ON res.id = al.resource_id
                GROUP BY res.category
                ORDER BY total_allocated DESC
                """
            ).fetchall()
        ]
        by_urgency = [
            dict(r)
            for r in conn.execute(
                """
                SELECT urgency, COUNT(*) AS count
                FROM emergency_requests
                GROUP BY urgency
                """
            ).fetchall()
        ]
        by_status = [
            dict(r)
            for r in conn.execute(
                """
                SELECT status, COUNT(*) AS count
                FROM emergency_requests
                GROUP BY status
                """
            ).fetchall()
        ]
        area_summary = [
            dict(r)
            for r in conn.execute(
                """
                SELECT da.id, da.name, da.region, da.disaster_type, da.severity,
                       da.affected_population, da.status,
                       COUNT(DISTINCT er.id) AS total_requests,
                       COALESCE(SUM(al.quantity_allocated), 0) AS units_received,
                       ROUND(COALESCE(AVG(al.total_distance_km), 0), 2) AS avg_route_km
                FROM disaster_areas da
                LEFT JOIN emergency_requests er ON da.id = er.area_id
                LEFT JOIN allocations al ON da.id = al.area_id
                WHERE da.is_supply_hub = 0
                GROUP BY da.id
                ORDER BY da.affected_population DESC
                """
            ).fetchall()
        ]
        road_health = [
            dict(r)
            for r in conn.execute(
                "SELECT road_status, COUNT(*) AS count FROM road_connections GROUP BY road_status"
            ).fetchall()
        ]
        inventory_stock = [
            dict(r)
            for r in conn.execute(
                """
                SELECT category, SUM(quantity) AS total_units, COUNT(*) AS item_count
                FROM resources
                GROUP BY category
                """
            ).fetchall()
        ]
    finally:
        conn.close()

    return jsonify(
        {
            "allocations_by_category": by_category,
            "requests_by_urgency": by_urgency,
            "requests_by_status": by_status,
            "area_summary": area_summary,
            "road_health": road_health,
            "inventory_by_category": inventory_stock,
        }
    )


@api_bp.route("/reports/export", methods=["GET"])
def export_report_csv():
    conn = _db()
    try:
        rows = conn.execute(
            """
            SELECT al.id AS allocation_id, al.allocated_at, da.name AS disaster_area,
                   da.severity, hub.name AS source_hub, res.name AS resource_name,
                   res.category, al.quantity_allocated, res.unit, al.priority_score,
                   al.total_distance_km, al.route_names, al.dispatch_status
            FROM allocations al
            JOIN disaster_areas da ON al.area_id = da.id
            JOIN disaster_areas hub ON al.source_hub_id = hub.id
            JOIN resources res ON al.resource_id = res.id
            ORDER BY al.id DESC
            """
        ).fetchall()
    finally:
        conn.close()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(
        [
            "Allocation ID",
            "Allocated At",
            "Disaster Area",
            "Severity",
            "Source Hub",
            "Resource",
            "Category",
            "Quantity",
            "Unit",
            "Priority Score",
            "Distance (km)",
            "Route Path",
            "Dispatch Status",
        ]
    )
    for row in rows:
        writer.writerow(list(row))

    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=disaster_allocations_report.csv"},
    )
