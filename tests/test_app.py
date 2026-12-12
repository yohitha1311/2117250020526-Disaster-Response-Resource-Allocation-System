"""Integration tests for Flask pages, SQLite persistence, API CRUD, and Priority Allocation."""

import os
import tempfile

import pytest

from app import create_app


@pytest.fixture
def client():
    fd, temp_db = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    app = create_app({"TESTING": True, "DATABASE_PATH": temp_db})
    with app.test_client() as test_client:
        yield test_client
    if os.path.exists(temp_db):
        os.remove(temp_db)


def test_all_module_pages_load(client):
    for route in ["/", "/areas", "/inventory", "/requests", "/allocations", "/reports"]:
        res = client.get(route)
        assert res.status_code == 200, f"Failed on {route}"


def test_area_road_inventory_and_allocation_flow(client):
    # 1. Verify dashboard API returns seeded data & all 4 data structures
    dash = client.get("/api/dashboard")
    assert dash.status_code == 200
    dash_data = dash.get_json()
    assert dash_data["kpis"]["total_zones"] >= 5
    assert dash_data["data_structures"]["queue"]["size"] >= 1
    assert dash_data["data_structures"]["priority_queue"]["size"] >= 1

    # 2. Add a new disaster area and road edge
    area_res = client.post(
        "/api/areas",
        json={
            "name": "Summit Outpost",
            "region": "Alpine",
            "disaster_type": "Landslide",
            "severity": "Critical",
            "affected_population": 3000,
            "status": "Active",
            "is_supply_hub": False,
            "pos_x": 35,
            "pos_y": 35,
        },
    )
    assert area_res.status_code == 201
    new_area_id = area_res.get_json()["area"]["id"]

    road_res = client.post(
        "/api/roads",
        json={
            "source_area_id": 1,
            "target_area_id": new_area_id,
            "distance_km": 12.5,
            "road_status": "Open",
        },
    )
    assert road_res.status_code == 201

    sp_res = client.get(f"/api/graph/shortest-path?source=1&target={new_area_id}")
    assert sp_res.status_code == 200
    assert sp_res.get_json()["reachable"] is True
    assert sp_res.get_json()["distance_km"] == 12.5

    # 3. Add a resource and restock it
    res_create = client.post(
        "/api/resources",
        json={
            "name": "Emergency Blankets",
            "category": "Shelter",
            "quantity": 100,
            "unit": "packs",
            "min_threshold": 20,
            "hub_area_id": 1,
        },
    )
    assert res_create.status_code == 201
    new_res_id = res_create.get_json()["resource"]["id"]

    restock = client.post(f"/api/resources/{new_res_id}/restock", json={"amount": 50})
    assert restock.status_code == 200
    assert restock.get_json()["resource"]["quantity"] == 150

    # 4. Submit Emergency Request -> FIFO Queue -> Triage -> Allocate
    req_create = client.post(
        "/api/requests",
        json={
            "area_id": new_area_id,
            "resource_id": new_res_id,
            "quantity_requested": 40,
            "urgency": "Critical",
            "requester_name": "Test Lead",
        },
    )
    assert req_create.status_code == 201
    req_id = req_create.get_json()["request_id"]

    # Triage all queued items into Max-Heap
    triage_res = client.post("/api/requests/triage-all")
    assert triage_res.status_code == 200

    # Allocate this specific request and verify stock deduction (150 - 40 = 110)
    alloc_res = client.post(f"/api/allocations/allocate/{req_id}")
    assert alloc_res.status_code == 200

    updated_resources = client.get("/api/resources?search=Emergency%20Blankets").get_json()["resources"]
    assert len(updated_resources) == 1
    assert updated_resources[0]["quantity"] == 110

    # 5. Reports summary and CSV export
    rep = client.get("/api/reports/summary")
    assert rep.status_code == 200
    csv_res = client.get("/api/reports/export")
    assert csv_res.status_code == 200
    assert "text/csv" in csv_res.content_type
