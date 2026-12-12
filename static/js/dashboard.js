/* Admin Dashboard Logic */

async function loadDashboard() {
  try {
    const data = await apiRequest("/api/dashboard");
    const kpis = data.kpis;
    const ds = data.data_structures;

    // KPI Cards
    document.getElementById("kpiZones").textContent = kpis.total_zones;
    document.getElementById("kpiCritical").textContent = `${kpis.critical_zones} Critical active zones`;

    document.getElementById("kpiUnits").textContent = kpis.total_resource_units.toLocaleString();
    document.getElementById("kpiLowStock").textContent =
      kpis.low_stock_count > 0 ? `${kpis.low_stock_count} item(s) below threshold` : "All stock levels healthy";

    document.getElementById("kpiPending").textContent = kpis.pending_requests;
    document.getElementById("kpiQueueSplit").textContent =
      `${kpis.queued_count} in FIFO Queue • ${kpis.heap_count} in Priority Heap`;

    document.getElementById("kpiAllocated").textContent = kpis.completed_allocations;
    document.getElementById("kpiHubs").textContent = `${kpis.supply_hubs} active supply hubs`;

    // 1. FIFO Queue Inspector
    document.getElementById("dsQueueSize").textContent = `${ds.queue.size} items`;
    const qList = document.getElementById("dsQueueList");
    if (ds.queue.items.length === 0) {
      qList.innerHTML = `<div class="empty-state">Intake queue is empty.</div>`;
    } else {
      qList.innerHTML = ds.queue.items
        .map(
          (item, idx) => `
          <div class="ds-item">
            <div>
              <strong>#${item.id} ${escapeHtml(item.area_name)}</strong><br/>
              <span style="color:#64748b;">${escapeHtml(item.resource_name)} (${item.quantity_requested})</span>
            </div>
            <span class="badge badge-queued">Pos ${idx + 1}</span>
          </div>`
        )
        .join("");
    }

    // 2. Max-Heap Priority Queue Inspector
    document.getElementById("dsHeapSize").textContent = `${ds.priority_queue.size} items`;
    const hList = document.getElementById("dsHeapList");
    if (ds.priority_queue.sorted_items.length === 0) {
      hList.innerHTML = `<div class="empty-state">Priority heap is empty.</div>`;
    } else {
      hList.innerHTML = ds.priority_queue.sorted_items
        .map(
          (entry, idx) => `
          <div class="ds-item">
            <div>
              <strong>${idx === 0 ? "TOP: " : ""}#${entry.item.id} ${escapeHtml(entry.item.area_name)}</strong><br/>
              <span style="color:#64748b;">${escapeHtml(entry.item.resource_name)} (${entry.item.quantity_requested})</span>
            </div>
            <span class="${badgeClass(entry.item.urgency)}">${entry.priority}</span>
          </div>`
        )
        .join("");
    }

    // 3. Adjacency List Graph Inspector
    document.getElementById("dsGraphCounts").textContent = `${ds.graph.node_count}N / ${ds.graph.edge_count}E`;
    const gSummary = document.getElementById("dsGraphSummary");
    const blockedCount = ds.graph.edges.filter((e) => e.status === "Blocked").length;
    const damagedCount = ds.graph.edges.filter((e) => e.status === "Damaged").length;
    const openCount = ds.graph.edges.filter((e) => e.status === "Open").length;
    gSummary.innerHTML = `
      <div class="ds-item"><span>Total Graph Nodes</span><strong>${ds.graph.node_count}</strong></div>
      <div class="ds-item"><span>Open Roads</span><span class="badge badge-open">${openCount}</span></div>
      <div class="ds-item"><span>Damaged Roads (1.5x cost)</span><span class="badge badge-damaged">${damagedCount}</span></div>
      <div class="ds-item"><span>Blocked Roads (Excluded)</span><span class="badge badge-blocked">${blockedCount}</span></div>
    `;

    // 4. HashDictionary Inspector
    const aStats = ds.dictionary.areas_stats;
    const rStats = ds.dictionary.resources_stats;
    document.getElementById("dsDictCount").textContent = `${aStats.size + rStats.size} entries`;
    document.getElementById("dsDictStats").innerHTML = `
      <div class="ds-item"><span>Areas HashDict</span><strong>${aStats.size} / ${aStats.capacity} buckets</strong></div>
      <div class="ds-item"><span>Areas Load Factor</span><strong>${aStats.load_factor}</strong></div>
      <div class="ds-item"><span>Resources HashDict</span><strong>${rStats.size} / ${rStats.capacity} buckets</strong></div>
      <div class="ds-item"><span>Hash Collisions</span><strong>${aStats.collisions + rStats.collisions}</strong></div>
    `;

    // Render SVG Network Map
    renderNetworkGraphSvg(
      document.getElementById("dashboardGraphSvg"),
      ds.graph.nodes,
      ds.graph.edges
    );

    // Low Stock Alerts
    const alertsEl = document.getElementById("lowStockAlerts");
    if (data.low_stock_resources.length === 0) {
      alertsEl.innerHTML = `<div class="ds-item" style="background:#f0fdf4;border-color:#bbf7d0;">
        <span>All inventory items are above minimum thresholds.</span>
        <span class="badge badge-open">OK</span>
      </div>`;
    } else {
      alertsEl.innerHTML = data.low_stock_resources
        .map(
          (r) => `
          <div class="ds-item" style="background:#fef2f2;border-color:#fecaca;margin-bottom:6px;">
            <div>
              <strong>Low Stock: ${escapeHtml(r.name)}</strong>
              <span style="color:#991b1b;"> (${r.quantity} ${escapeHtml(r.unit)} left, min ${r.min_threshold})</span>
            </div>
            <a href="/inventory" class="btn btn-danger btn-sm">Restock</a>
          </div>`
        )
        .join("");
    }

    // Recent Allocations Table
    const tbody = document.getElementById("recentAllocationsBody");
    if (data.recent_allocations.length === 0) {
      tbody.innerHTML = `<tr><td colspan="5" class="empty-state">No allocations dispatched yet.</td></tr>`;
    } else {
      tbody.innerHTML = data.recent_allocations
        .map(
          (al) => `
          <tr>
            <td><strong>${escapeHtml(al.area_name)}</strong></td>
            <td>${escapeHtml(al.resource_name)}</td>
            <td>${al.quantity_allocated} ${escapeHtml(al.unit)}</td>
            <td><span class="route-pill">${al.total_distance_km} km</span></td>
            <td><span class="${badgeClass(al.dispatch_status)}">${escapeHtml(al.dispatch_status)}</span></td>
          </tr>`
        )
        .join("");
    }
  } catch (err) {
    showToast(err.message, "error");
  }
}

async function triageNextFromDashboard() {
  try {
    const res = await apiRequest("/api/requests/triage-next", { method: "POST" });
    showToast(res.message, "success");
    loadDashboard();
  } catch (err) {
    showToast(err.message, "error");
  }
}

async function allocateTopFromDashboard() {
  try {
    const res = await apiRequest("/api/allocations/allocate-next", { method: "POST" });
    showToast(res.message, "success");
    loadDashboard();
  } catch (err) {
    showToast(err.message, "error");
  }
}

async function runDashboardAutoAllocate() {
  try {
    const res = await apiRequest("/api/allocations/auto-allocate", { method: "POST" });
    showToast(res.message, "success");
    loadDashboard();
  } catch (err) {
    showToast(err.message, "error");
  }
}

document.addEventListener("DOMContentLoaded", loadDashboard);
