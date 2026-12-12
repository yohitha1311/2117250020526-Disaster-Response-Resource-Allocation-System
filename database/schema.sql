-- SQLite Schema for Disaster Response Resource Allocation System

CREATE TABLE IF NOT EXISTS disaster_areas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    region TEXT NOT NULL,
    disaster_type TEXT NOT NULL,
    severity TEXT NOT NULL CHECK (severity IN ('Critical', 'High', 'Medium', 'Low')),
    affected_population INTEGER NOT NULL DEFAULT 0,
    status TEXT NOT NULL DEFAULT 'Active' CHECK (status IN ('Active', 'Contained', 'Resolved')),
    is_supply_hub INTEGER NOT NULL DEFAULT 0,
    pos_x REAL NOT NULL DEFAULT 50.0,
    pos_y REAL NOT NULL DEFAULT 50.0,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS road_connections (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source_area_id INTEGER NOT NULL,
    target_area_id INTEGER NOT NULL,
    distance_km REAL NOT NULL,
    road_status TEXT NOT NULL DEFAULT 'Open' CHECK (road_status IN ('Open', 'Damaged', 'Blocked')),
    FOREIGN KEY (source_area_id) REFERENCES disaster_areas(id) ON DELETE CASCADE,
    FOREIGN KEY (target_area_id) REFERENCES disaster_areas(id) ON DELETE CASCADE,
    UNIQUE(source_area_id, target_area_id)
);

CREATE TABLE IF NOT EXISTS resources (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    category TEXT NOT NULL CHECK (category IN ('Medical', 'Food & Water', 'Shelter', 'Rescue Gear', 'Fuel & Power')),
    quantity INTEGER NOT NULL DEFAULT 0,
    unit TEXT NOT NULL,
    min_threshold INTEGER NOT NULL DEFAULT 20,
    hub_area_id INTEGER NOT NULL,
    updated_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (hub_area_id) REFERENCES disaster_areas(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS emergency_requests (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    area_id INTEGER NOT NULL,
    resource_id INTEGER NOT NULL,
    quantity_requested INTEGER NOT NULL,
    urgency TEXT NOT NULL CHECK (urgency IN ('Critical', 'High', 'Medium', 'Low')),
    priority_score REAL NOT NULL DEFAULT 0,
    requester_name TEXT NOT NULL DEFAULT 'Field Coordinator',
    notes TEXT DEFAULT '',
    status TEXT NOT NULL DEFAULT 'Queued' CHECK (status IN ('Queued', 'Triaged', 'Allocated', 'Delivered', 'Cancelled')),
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (area_id) REFERENCES disaster_areas(id) ON DELETE CASCADE,
    FOREIGN KEY (resource_id) REFERENCES resources(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS allocations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    request_id INTEGER NOT NULL,
    area_id INTEGER NOT NULL,
    resource_id INTEGER NOT NULL,
    source_hub_id INTEGER NOT NULL,
    quantity_allocated INTEGER NOT NULL,
    priority_score REAL NOT NULL,
    route_path TEXT NOT NULL,
    route_names TEXT NOT NULL,
    total_distance_km REAL NOT NULL,
    dispatch_status TEXT NOT NULL DEFAULT 'Dispatched' CHECK (dispatch_status IN ('Dispatched', 'In Transit', 'Delivered')),
    allocated_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (request_id) REFERENCES emergency_requests(id) ON DELETE CASCADE,
    FOREIGN KEY (area_id) REFERENCES disaster_areas(id) ON DELETE CASCADE,
    FOREIGN KEY (resource_id) REFERENCES resources(id) ON DELETE CASCADE,
    FOREIGN KEY (source_hub_id) REFERENCES disaster_areas(id) ON DELETE CASCADE
);
