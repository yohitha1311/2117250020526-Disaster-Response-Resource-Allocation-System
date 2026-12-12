# Disaster Response Resource Allocation System (DRRAS)

A full-stack Python **Flask + SQLite + HTML/CSS/JavaScript** web application for coordinating disaster zones, emergency resource inventories, triage queues, optimal road routing, and priority-based supply allocation.

## Core Data Structures Implemented

1. **FIFO Queue (`data_structures/queue.py`)**
   - Singly-linked list queue (`enqueue`, `dequeue`, `peek`) running in $O(1)$ time.
   - Powers incoming emergency request intake buffering (`Queued` state) and Breadth-First Search (`bfs_reachable`) inside the road graph.
2. **Priority Queue using Binary Max-Heap (`data_structures/priority_queue.py`)**
   - Custom array-backed binary max-heap (`push`, `pop`, `_sift_up`, `_sift_down`) with FIFO sequence tie-breaking.
   - Orders triaged emergency requests by composite priority score (severity weight + affected population + requested quantity).
3. **Graph using Adjacency List (`data_structures/graph.py`)**
   - Weighted road network storing supply depots, disaster areas, and road statuses (`Open`, `Damaged`, `Blocked`).
   - Implements **Dijkstra's shortest-path algorithm** (excluding `Blocked` roads and applying a 1.5x penalty to `Damaged` roads) and **BFS reachability**.
4. **Hash Table Dictionary (`data_structures/dictionary_store.py`)**
   - Custom separate-chaining hash map (`HashDictionary`) with automatic rehashing at load factor $> 0.75$.
   - Provides $O(1)$ average lookup for disaster areas and resource inventory items.

## Main Modules

1. **Admin Dashboard (`/`)** — Live KPIs, live inspector for all 4 core data structures, interactive road network preview, low-stock alerts, and recent dispatches.
2. **Disaster Area & Road Graph Management (`/areas`)** — Manage disaster zones and supply hubs, edit road connections & status, view the live Adjacency List, and run the Dijkstra Shortest Path Route Finder.
3. **Resource Inventory Management (`/inventory`)** — Track stock across hubs, filter/search via `HashDictionary`, add/edit/delete supplies, and restock items.
4. **Emergency Request Management (`/requests`)** — Submit new emergency requests into the FIFO Intake Queue and triage them into the Max-Heap Priority Queue.
5. **Priority-Based Resource Allocation (`/allocations`)** — Preview Heap ranks alongside computed Dijkstra routes, allocate top/specific/all feasible requests, and update convoy delivery statuses.
6. **Reports & Analytics (`/reports`)** — Category distribution charts, urgency/status breakdowns, area coverage table, and CSV export (`/api/reports/export`).

## Running Locally
# Build and start the application
docker compose up -d --build

# Check running container
docker compose ps

# Stop the application
docker compose down

```powershell
# 1. Activate virtual environment (or create one with: py -m venv .venv)
.\.venv\Scripts\Activate.ps1

# 2. Install dependencies (already installed if using the existing .venv)
pip install -r requirements.txt

# 3. Start the Flask server
python app.py
```

Open **http://127.0.0.1:5000** in your browser.

## Running Tests

```powershell
.\.venv\Scripts\python.exe -m pytest -v
```
