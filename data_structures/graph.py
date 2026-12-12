"""Weighted Graph implemented using an Adjacency List for disaster road networks."""

from data_structures.queue import Queue


class _MinHeap:
    """Minimal binary min-heap helper used internally by Dijkstra's algorithm."""

    def __init__(self):
        self._data = []

    def push(self, distance, node_id):
        self._data.append((distance, node_id))
        idx = len(self._data) - 1
        while idx > 0:
            parent = (idx - 1) // 2
            if self._data[idx][0] < self._data[parent][0]:
                self._data[idx], self._data[parent] = self._data[parent], self._data[idx]
                idx = parent
            else:
                break

    def pop(self):
        top = self._data[0]
        last = self._data.pop()
        if self._data:
            self._data[0] = last
            idx = 0
            n = len(self._data)
            while True:
                smallest = idx
                left = 2 * idx + 1
                right = 2 * idx + 2
                if left < n and self._data[left][0] < self._data[smallest][0]:
                    smallest = left
                if right < n and self._data[right][0] < self._data[smallest][0]:
                    smallest = right
                if smallest != idx:
                    self._data[idx], self._data[smallest] = self._data[smallest], self._data[idx]
                    idx = smallest
                else:
                    break
        return top

    def is_empty(self):
        return len(self._data) == 0


class AdjacencyListGraph:
    """Weighted graph representing Disaster Areas, Supply Depots, and Road Connections.

    Uses an adjacency list (`dict[node_id, list[edge_dict]]`) to store edges efficiently.
    Supports BFS reachability (using our custom FIFO Queue) and Dijkstra's shortest path.
    """

    def __init__(self):
        self._adjacency_list = {}
        self._nodes = {}

    def add_node(self, node_id, **metadata):
        """Add or update a node (disaster area or supply depot) in the graph."""
        if node_id not in self._adjacency_list:
            self._adjacency_list[node_id] = []
        self._nodes[node_id] = {"id": node_id, **metadata}

    def remove_node(self, node_id):
        """Remove a node and all incident edges from the graph."""
        self._nodes.pop(node_id, None)
        self._adjacency_list.pop(node_id, None)
        for source_id in self._adjacency_list:
            self._adjacency_list[source_id] = [
                edge for edge in self._adjacency_list[source_id] if edge["to"] != node_id
            ]

    def add_edge(self, source, destination, weight, status="Open", edge_id=None, bidirectional=True):
        """Add or update a weighted road edge between two nodes."""
        if source not in self._adjacency_list:
            self.add_node(source)
        if destination not in self._adjacency_list:
            self.add_node(destination)

        self._upsert_directed_edge(source, destination, float(weight), status, edge_id)
        if bidirectional:
            self._upsert_directed_edge(destination, source, float(weight), status, edge_id)

    def _upsert_directed_edge(self, source, destination, weight, status, edge_id):
        edges = self._adjacency_list[source]
        for edge in edges:
            if edge["to"] == destination:
                edge["weight"] = weight
                edge["status"] = status
                if edge_id is not None:
                    edge["id"] = edge_id
                return
        edges.append(
            {
                "id": edge_id,
                "to": destination,
                "weight": weight,
                "status": status,
            }
        )

    def update_edge_status(self, source, destination, status, bidirectional=True):
        """Update the operational status (e.g., Open, Blocked, Damaged) of a road edge."""
        for edge in self._adjacency_list.get(source, []):
            if edge["to"] == destination:
                edge["status"] = status
        if bidirectional:
            for edge in self._adjacency_list.get(destination, []):
                if edge["to"] == source:
                    edge["status"] = status

    def remove_edge(self, source, destination, bidirectional=True):
        """Delete a road edge between source and destination."""
        if source in self._adjacency_list:
            self._adjacency_list[source] = [
                edge for edge in self._adjacency_list[source] if edge["to"] != destination
            ]
        if bidirectional and destination in self._adjacency_list:
            self._adjacency_list[destination] = [
                edge for edge in self._adjacency_list[destination] if edge["to"] != source
            ]

    def get_neighbors(self, node_id, only_open=False):
        """Return adjacent edges for `node_id`."""
        edges = self._adjacency_list.get(node_id, [])
        if only_open:
            return [edge for edge in edges if edge.get("status") != "Blocked"]
        return list(edges)

    def bfs_reachable(self, start_id, only_open=True):
        """Find all nodes reachable from `start_id` using Breadth-First Search (Queue)."""
        if start_id not in self._adjacency_list:
            return []

        visited = {start_id}
        order = []
        bfs_queue = Queue()
        bfs_queue.enqueue(start_id)

        while not bfs_queue.is_empty():
            current = bfs_queue.dequeue()
            order.append(current)
            for edge in self.get_neighbors(current, only_open=only_open):
                neighbor = edge["to"]
                if neighbor not in visited:
                    visited.add(neighbor)
                    bfs_queue.enqueue(neighbor)

        return order

    def shortest_path_dijkstra(self, start_id, end_id, only_open=True):
        """Compute shortest route from `start_id` to `end_id` using Dijkstra's algorithm.

        Blocked edges are excluded when `only_open=True`. Damaged roads remain passable
        with a 1.5x travel-time penalty to reflect slower emergency transit.
        """
        if start_id not in self._adjacency_list or end_id not in self._adjacency_list:
            return {"reachable": False, "distance": None, "path": []}

        if start_id == end_id:
            return {"reachable": True, "distance": 0.0, "path": [start_id]}

        distances = {node_id: float("inf") for node_id in self._adjacency_list}
        previous = {}
        distances[start_id] = 0.0

        pq = _MinHeap()
        pq.push(0.0, start_id)
        visited = set()

        while not pq.is_empty():
            current_dist, current_node = pq.pop()
            if current_node in visited:
                continue
            visited.add(current_node)

            if current_node == end_id:
                break

            for edge in self.get_neighbors(current_node, only_open=only_open):
                neighbor = edge["to"]
                if neighbor in visited:
                    continue
                effective_weight = edge["weight"] * (1.5 if edge.get("status") == "Damaged" else 1.0)
                candidate_dist = current_dist + effective_weight
                if candidate_dist < distances[neighbor]:
                    distances[neighbor] = candidate_dist
                    previous[neighbor] = current_node
                    pq.push(candidate_dist, neighbor)

        if distances[end_id] == float("inf"):
            return {"reachable": False, "distance": None, "path": []}

        path = []
        step = end_id
        while step is not None:
            path.append(step)
            step = previous.get(step)
        path.reverse()

        return {
            "reachable": True,
            "distance": round(distances[end_id], 2),
            "path": path,
        }

    def get_all_nodes(self):
        """Return metadata for all graph nodes."""
        return list(self._nodes.values())

    def get_all_edges(self, deduplicate=True):
        """Return all edges; deduplicates symmetric undirected edges by default."""
        result = []
        seen = set()
        for source, edges in self._adjacency_list.items():
            for edge in edges:
                dest = edge["to"]
                if deduplicate:
                    pair = (min(source, dest), max(source, dest))
                    if pair in seen:
                        continue
                    seen.add(pair)
                result.append(
                    {
                        "id": edge.get("id"),
                        "source": source,
                        "destination": dest,
                        "weight": edge["weight"],
                        "status": edge["status"],
                    }
                )
        return result

    def to_adjacency_dict(self):
        """Return a serializable view of the adjacency list for inspection."""
        return {
            str(node_id): [
                {
                    "to": edge["to"],
                    "to_name": self._nodes.get(edge["to"], {}).get("name", f"Node {edge['to']}"),
                    "weight": edge["weight"],
                    "status": edge["status"],
                }
                for edge in edges
            ]
            for node_id, edges in self._adjacency_list.items()
        }

    def clear(self):
        """Clear all nodes and edges from the graph."""
        self._adjacency_list.clear()
        self._nodes.clear()

    def node_count(self):
        return len(self._nodes)

    def edge_count(self):
        return len(self.get_all_edges(deduplicate=True))
