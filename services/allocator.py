"""Priority-Based Resource Allocation engine using Heap, Graph, Queue, and Dictionary."""

import json

from database.db import get_db_connection


class AllocationService:
    """Orchestrates emergency request triage and priority-based resource dispatch."""

    def __init__(self, system_state):
        self.state = system_state

    def promote_next_queued_request(self):
        """Dequeue the oldest request from FIFO Intake Queue and push onto Max-Heap."""
        self.state.sync_from_db()
        if self.state.intake_queue.is_empty():
            return {"success": False, "message": "FIFO Intake Queue is empty."}

        req = self.state.intake_queue.dequeue()
        conn = get_db_connection(self.state.db_path)
        try:
            conn.execute(
                "UPDATE emergency_requests SET status = 'Triaged' WHERE id = ?",
                (req["id"],),
            )
            conn.commit()
        finally:
            conn.close()

        self.state.sync_from_db()
        return {
            "success": True,
            "message": f"Request #{req['id']} dequeued from FIFO Queue and moved to Priority Heap.",
            "request_id": req["id"],
        }

    def promote_all_queued_requests(self):
        """Move all FIFO Queued requests into the Max-Heap Priority Queue."""
        self.state.sync_from_db()
        count = 0
        ids = []
        while not self.state.intake_queue.is_empty():
            req = self.state.intake_queue.dequeue()
            ids.append(req["id"])
            count += 1

        if count == 0:
            return {"success": False, "promoted_count": 0, "message": "No queued requests to triage."}

        conn = get_db_connection(self.state.db_path)
        try:
            placeholders = ",".join("?" for _ in ids)
            conn.execute(
                f"UPDATE emergency_requests SET status = 'Triaged' WHERE id IN ({placeholders})",
                ids,
            )
            conn.commit()
        finally:
            conn.close()

        self.state.sync_from_db()
        return {
            "success": True,
            "promoted_count": count,
            "message": f"Triaged {count} queued request(s) into the Priority Queue.",
        }

    def find_best_route_for_request(self, req):
        """Use HashDictionary + AdjacencyListGraph (Dijkstra) to compute optimal delivery route."""
        resource = self.state.resource_dict.get(req["resource_id"])
        target_area = self.state.area_dict.get(req["area_id"])
        if not resource or not target_area:
            return {"feasible": False, "reason": "Resource or target disaster area not found."}

        if resource["quantity"] < req["quantity_requested"]:
            return {
                "feasible": False,
                "reason": (
                    f"Insufficient stock of {resource['name']} "
                    f"(needed {req['quantity_requested']}, available {resource['quantity']})."
                ),
            }

        hub_id = resource["hub_area_id"]
        route = self.state.road_graph.shortest_path_dijkstra(hub_id, req["area_id"], only_open=True)
        if not route["reachable"]:
            hub_name = resource.get("hub_name", f"Hub #{hub_id}")
            return {
                "feasible": False,
                "reason": f"No unblocked road route from {hub_name} to {target_area['name']}.",
            }

        route_names = []
        for node_id in route["path"]:
            area_info = self.state.area_dict.get(node_id)
            route_names.append(area_info["name"] if area_info else f"Area #{node_id}")

        return {
            "feasible": True,
            "source_hub_id": hub_id,
            "source_hub_name": resource.get("hub_name", f"Hub #{hub_id}"),
            "route_path": route["path"],
            "route_names": " -> ".join(route_names),
            "distance_km": route["distance"],
            "resource": resource,
            "target_area": target_area,
        }

    def allocate_next_priority_request(self):
        """Pop the highest-priority request from Max-Heap and allocate resources if feasible."""
        self.state.sync_from_db()
        if self.state.priority_heap.is_empty():
            return {
                "success": False,
                "message": "Priority Queue is empty. Triage queued requests or submit new ones first.",
            }

        # Inspect top candidate and check feasibility; if top is blocked/short-stocked,
        # skip temporarily while preserving remaining heap candidates.
        skipped = []
        chosen_req = None
        chosen_plan = None

        while not self.state.priority_heap.is_empty():
            candidate = self.state.priority_heap.pop()
            plan = self.find_best_route_for_request(candidate)
            if plan["feasible"]:
                chosen_req = candidate
                chosen_plan = plan
                break
            skipped.append({"request_id": candidate["id"], "reason": plan["reason"]})

        if chosen_req is None:
            return {
                "success": False,
                "message": "No triaged requests could be allocated due to insufficient stock or blocked roads.",
                "skipped": skipped,
            }

        self._commit_allocation(chosen_req, chosen_plan)
        self.state.sync_from_db()
        return {
            "success": True,
            "message": (
                f"Allocated {chosen_req['quantity_requested']} {chosen_plan['resource']['unit']} of "
                f"{chosen_plan['resource']['name']} to {chosen_plan['target_area']['name']} "
                f"via {chosen_plan['route_names']} ({chosen_plan['distance_km']} km)."
            ),
            "allocation": {
                "request_id": chosen_req["id"],
                "area_name": chosen_plan["target_area"]["name"],
                "resource_name": chosen_plan["resource"]["name"],
                "quantity": chosen_req["quantity_requested"],
                "priority_score": chosen_req["priority_score"],
                "route_names": chosen_plan["route_names"],
                "distance_km": chosen_plan["distance_km"],
            },
            "skipped": skipped,
        }

    def allocate_specific_request(self, request_id):
        """Allocate a specific request by ID (useful from UI action button)."""
        self.state.sync_from_db()
        conn = get_db_connection(self.state.db_path)
        try:
            row = conn.execute(
                "SELECT * FROM emergency_requests WHERE id = ?", (request_id,)
            ).fetchone()
            if not row:
                return {"success": False, "message": f"Request #{request_id} not found."}
            req = dict(row)
        finally:
            conn.close()

        if req["status"] in ("Allocated", "Delivered", "Cancelled"):
            return {
                "success": False,
                "message": f"Request #{request_id} is already {req['status']}.",
            }

        plan = self.find_best_route_for_request(req)
        if not plan["feasible"]:
            return {"success": False, "message": plan["reason"]}

        self._commit_allocation(req, plan)
        self.state.sync_from_db()
        return {
            "success": True,
            "message": (
                f"Allocated Request #{req['id']} ({req['quantity_requested']} "
                f"{plan['resource']['unit']} {plan['resource']['name']}) to "
                f"{plan['target_area']['name']} ({plan['distance_km']} km)."
            ),
        }

    def auto_allocate_all(self):
        """Automatically process the Priority Queue in heap order for all feasible requests."""
        self.state.sync_from_db()
        allocated = []
        skipped = []

        while not self.state.priority_heap.is_empty():
            req = self.state.priority_heap.pop()
            # Re-fetch fresh stock via sync/dict inside loop
            plan = self.find_best_route_for_request(req)
            if not plan["feasible"]:
                skipped.append({"request_id": req["id"], "reason": plan["reason"]})
                continue
            self._commit_allocation(req, plan)
            # Update in-memory dictionary quantity immediately so subsequent heap pops see reduced stock
            res = self.state.resource_dict.get(req["resource_id"])
            res["quantity"] -= req["quantity_requested"]
            self.state.resource_dict.put(req["resource_id"], res)
            allocated.append(
                {
                    "request_id": req["id"],
                    "area_name": plan["target_area"]["name"],
                    "resource_name": plan["resource"]["name"],
                    "quantity": req["quantity_requested"],
                    "distance_km": plan["distance_km"],
                    "route_names": plan["route_names"],
                }
            )

        self.state.sync_from_db()
        return {
            "success": len(allocated) > 0,
            "allocated_count": len(allocated),
            "allocated": allocated,
            "skipped": skipped,
            "message": (
                f"Auto-allocation complete: {len(allocated)} dispatched, {len(skipped)} skipped."
            ),
        }

    def _commit_allocation(self, req, plan):
        """Persist stock deduction, request status update, and allocation dispatch log."""
        conn = get_db_connection(self.state.db_path)
        try:
            conn.execute(
                """
                UPDATE resources
                SET quantity = quantity - ?, updated_at = datetime('now')
                WHERE id = ? AND quantity >= ?
                """,
                (req["quantity_requested"], req["resource_id"], req["quantity_requested"]),
            )
            conn.execute(
                "UPDATE emergency_requests SET status = 'Allocated' WHERE id = ?",
                (req["id"],),
            )
            conn.execute(
                """
                INSERT INTO allocations
                (request_id, area_id, resource_id, source_hub_id, quantity_allocated,
                 priority_score, route_path, route_names, total_distance_km, dispatch_status)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'Dispatched')
                """,
                (
                    req["id"],
                    req["area_id"],
                    req["resource_id"],
                    plan["source_hub_id"],
                    req["quantity_requested"],
                    req["priority_score"],
                    json.dumps(plan["route_path"]),
                    plan["route_names"],
                    plan["distance_km"],
                ),
            )
            conn.commit()
        finally:
            conn.close()
