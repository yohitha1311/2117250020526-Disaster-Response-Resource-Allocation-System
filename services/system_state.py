"""In-memory Core Data Structures synchronized with SQLite persistence.

Demonstrates live integration of:
1. Queue (FIFO intake queue for incoming requests)
2. MaxHeapPriorityQueue (triage & dispatch priority queue)
3. AdjacencyListGraph (road network & shortest-path routing)
4. HashDictionary (O(1) lookups for disaster areas and resource inventory)
"""

from data_structures.dictionary_store import HashDictionary
from data_structures.graph import AdjacencyListGraph
from data_structures.priority_queue import MaxHeapPriorityQueue
from data_structures.queue import Queue
from database.db import get_db_connection


class SystemState:
    """Maintains synchronized instances of all 4 core data structures backed by SQLite."""

    def __init__(self, db_path=None):
        self.db_path = db_path
        self.intake_queue = Queue()
        self.priority_heap = MaxHeapPriorityQueue()
        self.road_graph = AdjacencyListGraph()
        self.area_dict = HashDictionary(initial_capacity=16)
        self.resource_dict = HashDictionary(initial_capacity=16)
        self.sync_from_db()

    def sync_from_db(self):
        """Rebuild all 4 core data structures from the current SQLite database state."""
        self.intake_queue.clear()
        self.priority_heap.clear()
        self.road_graph.clear()
        self.area_dict.clear()
        self.resource_dict.clear()

        conn = get_db_connection(self.db_path)
        try:
            # 1. Load Disaster Areas into HashDictionary & Graph nodes
            areas = conn.execute("SELECT * FROM disaster_areas ORDER BY id ASC").fetchall()
            for row in areas:
                area = dict(row)
                self.area_dict.put(area["id"], area)
                self.road_graph.add_node(
                    area["id"],
                    name=area["name"],
                    region=area["region"],
                    disaster_type=area["disaster_type"],
                    severity=area["severity"],
                    affected_population=area["affected_population"],
                    status=area["status"],
                    is_supply_hub=bool(area["is_supply_hub"]),
                    pos_x=area["pos_x"],
                    pos_y=area["pos_y"],
                )

            # 2. Load Road Connections into AdjacencyListGraph
            roads = conn.execute("SELECT * FROM road_connections ORDER BY id ASC").fetchall()
            for road in roads:
                self.road_graph.add_edge(
                    source=road["source_area_id"],
                    destination=road["target_area_id"],
                    weight=road["distance_km"],
                    status=road["road_status"],
                    edge_id=road["id"],
                    bidirectional=True,
                )

            # 3. Load Resource Inventory into HashDictionary
            resources = conn.execute("SELECT * FROM resources ORDER BY id ASC").fetchall()
            for row in resources:
                res = dict(row)
                hub = self.area_dict.get(res["hub_area_id"])
                res["hub_name"] = hub["name"] if hub else "Unknown Hub"
                self.resource_dict.put(res["id"], res)

            # 4. Load Emergency Requests into FIFO Queue (Queued) and Max-Heap (Triaged)
            requests = conn.execute(
                "SELECT * FROM emergency_requests ORDER BY id ASC"
            ).fetchall()
            for row in requests:
                req = dict(row)
                area = self.area_dict.get(req["area_id"])
                res = self.resource_dict.get(req["resource_id"])
                req["area_name"] = area["name"] if area else "Unknown Area"
                req["area_severity"] = area["severity"] if area else "Medium"
                req["affected_population"] = area["affected_population"] if area else 0
                req["resource_name"] = res["name"] if res else "Unknown Resource"
                req["resource_unit"] = res["unit"] if res else "units"
                req["available_stock"] = res["quantity"] if res else 0

                if req["status"] == "Queued":
                    self.intake_queue.enqueue(req)
                elif req["status"] == "Triaged":
                    self.priority_heap.push(req, req["priority_score"])
        finally:
            conn.close()

    def get_data_structures_snapshot(self):
        """Return live state & metrics for all 4 core data structures."""
        self.sync_from_db()
        return {
            "queue": {
                "name": "FIFO Intake Queue",
                "size": self.intake_queue.size(),
                "items": self.intake_queue.to_list(),
            },
            "priority_queue": {
                "name": "Max-Heap Priority Queue",
                "size": self.priority_heap.size(),
                "top": self.priority_heap.peek(),
                "sorted_items": self.priority_heap.to_sorted_list(),
                "heap_array": self.priority_heap.to_heap_array(),
            },
            "graph": {
                "name": "Adjacency List Road Graph",
                "node_count": self.road_graph.node_count(),
                "edge_count": self.road_graph.edge_count(),
                "nodes": self.road_graph.get_all_nodes(),
                "edges": self.road_graph.get_all_edges(),
                "adjacency_list": self.road_graph.to_adjacency_dict(),
            },
            "dictionary": {
                "name": "HashDictionary Lookup Store",
                "areas_stats": self.area_dict.stats(),
                "resources_stats": self.resource_dict.stats(),
            },
        }
