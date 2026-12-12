"""Unit tests for all 4 core Data Structures."""

import pytest

from data_structures import (
    AdjacencyListGraph,
    HashDictionary,
    MaxHeapPriorityQueue,
    Queue,
)


def test_fifo_queue_operations():
    q = Queue()
    assert q.is_empty() is True
    assert q.size() == 0
    assert q.peek() is None

    q.enqueue("req-1")
    q.enqueue("req-2")
    q.enqueue("req-3")

    assert q.size() == 3
    assert q.peek() == "req-1"
    assert q.to_list() == ["req-1", "req-2", "req-3"]

    assert q.dequeue() == "req-1"
    assert q.dequeue() == "req-2"
    assert q.size() == 1
    assert q.dequeue() == "req-3"
    assert q.is_empty() is True

    with pytest.raises(IndexError):
        q.dequeue()


def test_max_heap_priority_queue_ordering_and_tie_breaking():
    pq = MaxHeapPriorityQueue()
    assert pq.is_empty() is True
    assert pq.peek() is None

    pq.push("low-task", 20)
    pq.push("high-task-first", 100)
    pq.push("medium-task", 60)
    pq.push("high-task-second", 100)

    assert pq.size() == 4
    assert pq.peek() == "high-task-first"

    # Higher priority pops first; equal priorities break ties in FIFO order
    assert pq.pop() == "high-task-first"
    assert pq.pop() == "high-task-second"
    assert pq.pop() == "medium-task"
    assert pq.pop() == "low-task"
    assert pq.is_empty() is True

    with pytest.raises(IndexError):
        pq.pop()


def test_adjacency_list_graph_bfs_and_dijkstra():
    graph = AdjacencyListGraph()
    graph.add_node(1, name="Hub")
    graph.add_node(2, name="Zone A")
    graph.add_node(3, name="Zone B")
    graph.add_node(4, name="Zone C")

    # Direct road 1->3 is Blocked; open detour 1->2->3 should be chosen
    graph.add_edge(1, 3, weight=10, status="Blocked")
    graph.add_edge(1, 2, weight=8, status="Open")
    graph.add_edge(2, 3, weight=7, status="Open")
    graph.add_edge(3, 4, weight=5, status="Damaged")  # 1.5x penalty => 7.5

    reachable = graph.bfs_reachable(1, only_open=True)
    assert set(reachable) == {1, 2, 3, 4}

    route_to_3 = graph.shortest_path_dijkstra(1, 3, only_open=True)
    assert route_to_3["reachable"] is True
    assert route_to_3["path"] == [1, 2, 3]
    assert route_to_3["distance"] == 15.0

    route_to_4 = graph.shortest_path_dijkstra(1, 4, only_open=True)
    assert route_to_4["reachable"] is True
    assert route_to_4["path"] == [1, 2, 3, 4]
    assert route_to_4["distance"] == 22.5

    # Block 2->3 so 3 and 4 become unreachable
    graph.update_edge_status(2, 3, "Blocked")
    unreachable = graph.shortest_path_dijkstra(1, 4, only_open=True)
    assert unreachable["reachable"] is False
    assert unreachable["path"] == []


def test_hash_dictionary_crud_and_rehashing():
    d = HashDictionary(initial_capacity=8)
    for i in range(25):
        d.put(f"res_{i}", {"qty": i * 10})

    assert len(d) == 25
    assert d.contains("res_12") is True
    assert d.get("res_12") == {"qty": 120}
    assert d.get("missing", "fallback") == "fallback"

    # Update existing key
    d.put("res_12", {"qty": 999})
    assert d.get("res_12") == {"qty": 999}
    assert len(d) == 25

    # Remove key
    removed = d.remove("res_12")
    assert removed == {"qty": 999}
    assert d.contains("res_12") is False

    stats = d.stats()
    assert stats["capacity"] >= 32
    assert stats["load_factor"] <= 0.75
