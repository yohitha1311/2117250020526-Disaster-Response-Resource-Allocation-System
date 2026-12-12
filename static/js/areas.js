/* Disaster Areas & Road Graph Management */

let areasCache = [];
let roadsCache = [];
let graphNodesCache = [];
let highlightedPathIds = [];

async function loadAreasAndGraph() {
  try {
    const [areasRes, roadsRes] = await Promise.all([
      apiRequest("/api/areas"),
      apiRequest("/api/roads"),
    ]);

    areasCache = areasRes.areas;
    roadsCache = roadsRes.roads;
    graphNodesCache = roadsRes.nodes;

    renderAreasTable();
    renderRoadsTable();
    renderAdjacencyList(roadsRes.adjacency_list);
    populateAreaDropdowns();
    renderNetworkGraphSvg(
      document.getElementById("areasGraphSvg"),
      graphNodesCache,
      roadsCache,
      highlightedPathIds
    );
  } catch (err) {
    showToast(err.message, "error");
  }
}

function renderAreasTable() {
  const tbody = document.getElementById("areasTableBody");
  if (!areasCache.length) {
    tbody.innerHTML = `<tr><td colspan="8" class="empty-state">No areas registered.</td></tr>`;
    return;
  }
  tbody.innerHTML = areasCache
    .map(
      (a) => `
      <tr>
        <td>#${a.id}</td>
        <td>
          <strong>${escapeHtml(a.name)}</strong>
          ${a.is_supply_hub ? '<span class="badge badge-hub" style="margin-left:6px;">Supply Hub</span>' : ""}
        </td>
        <td>${escapeHtml(a.disaster_type)}</td>
        <td>${escapeHtml(a.region)}</td>
        <td><span class="${badgeClass(a.severity)}">${escapeHtml(a.severity)}</span></td>
        <td>${Number(a.affected_population).toLocaleString()}</td>
        <td><span class="${badgeClass(a.status)}">${escapeHtml(a.status)}</span></td>
        <td>
          <div class="toolbar">
            <button class="btn btn-secondary btn-sm" onclick="openAreaModal(${a.id})">Edit</button>
            <button class="btn btn-danger btn-sm" onclick="deleteArea(${a.id})">Delete</button>
          </div>
        </td>
      </tr>`
    )
    .join("");
}

function renderRoadsTable() {
  const tbody = document.getElementById("roadsTableBody");
  if (!roadsCache.length) {
    tbody.innerHTML = `<tr><td colspan="4" class="empty-state">No road edges added yet.</td></tr>`;
    return;
  }
  tbody.innerHTML = roadsCache
    .map(
      (r) => `
      <tr>
        <td><strong>${escapeHtml(r.source_name)}</strong> &harr; <strong>${escapeHtml(r.destination_name)}</strong></td>
        <td>${r.weight} km</td>
        <td>
          <select onchange="updateRoadStatus(${r.id}, this.value)" style="width:auto;padding:4px 8px;">
            <option value="Open" ${r.status === "Open" ? "selected" : ""}>Open</option>
            <option value="Damaged" ${r.status === "Damaged" ? "selected" : ""}>Damaged</option>
            <option value="Blocked" ${r.status === "Blocked" ? "selected" : ""}>Blocked</option>
          </select>
        </td>
        <td>
          <button class="btn btn-danger btn-sm" onclick="deleteRoad(${r.id})">Remove</button>
        </td>
      </tr>`
    )
    .join("");
}

function renderAdjacencyList(adj) {
  const container = document.getElementById("adjacencyListView");
  const entries = Object.entries(adj || {});
  if (!entries.length) {
    container.innerHTML = `<div class="empty-state">Graph is empty.</div>`;
    return;
  }
  container.innerHTML = entries
    .map(([nodeId, edges]) => {
      const node = areasCache.find((a) => String(a.id) === String(nodeId));
      const label = node ? node.name : `Node ${nodeId}`;
      const neighbors = edges.length
        ? edges
            .map(
              (e) =>
                `<span class="${badgeClass(e.status)}" style="margin:2px;">${escapeHtml(e.to_name)} (${e.weight}km)</span>`
            )
            .join(" ")
        : `<span style="color:#94a3b8;">No connected roads</span>`;
      return `<div class="ds-item" style="flex-direction:column;align-items:flex-start;">
        <strong>[${nodeId}] ${escapeHtml(label)}</strong>
        <div>${neighbors}</div>
      </div>`;
    })
    .join("");
}

function populateAreaDropdowns() {
  const selects = ["routeSource", "routeTarget", "roadSource", "roadTarget"];
  const optionsHtml = areasCache
    .map((a) => `<option value="${a.id}">${escapeHtml(a.name)}${a.is_supply_hub ? " (Hub)" : ""}</option>`)
    .join("");

  selects.forEach((id) => {
    const el = document.getElementById(id);
    if (!el) return;
    const prev = el.value;
    el.innerHTML = optionsHtml;
    if (prev && areasCache.some((a) => String(a.id) === String(prev))) {
      el.value = prev;
    }
  });

  if (areasCache.length >= 2) {
    const routeTarget = document.getElementById("routeTarget");
    const roadTarget = document.getElementById("roadTarget");
    if (routeTarget && routeTarget.selectedIndex === 0) routeTarget.selectedIndex = 2 % areasCache.length;
    if (roadTarget && roadTarget.selectedIndex === 0) roadTarget.selectedIndex = 1;
  }
}

function openAreaModal(areaId = null) {
  const form = document.getElementById("areaForm");
  form.reset();
  document.getElementById("areaId").value = "";

  if (areaId) {
    const area = areasCache.find((a) => a.id === areaId);
    if (!area) return;
    document.getElementById("areaModalTitle").textContent = `Edit Area #${area.id}`;
    document.getElementById("areaId").value = area.id;
    document.getElementById("areaName").value = area.name;
    document.getElementById("areaRegion").value = area.region;
    document.getElementById("areaType").value = area.disaster_type;
    document.getElementById("areaSeverity").value = area.severity;
    document.getElementById("areaPopulation").value = area.affected_population;
    document.getElementById("areaStatus").value = area.status;
    document.getElementById("areaPosX").value = area.pos_x;
    document.getElementById("areaPosY").value = area.pos_y;
    document.getElementById("areaIsHub").checked = Boolean(area.is_supply_hub);
  } else {
    document.getElementById("areaModalTitle").textContent = "Add Disaster Area / Supply Hub";
  }
  openModal("areaModal");
}

async function submitAreaForm(event) {
  event.preventDefault();
  const id = document.getElementById("areaId").value;
  const payload = {
    name: document.getElementById("areaName").value,
    region: document.getElementById("areaRegion").value,
    disaster_type: document.getElementById("areaType").value,
    severity: document.getElementById("areaSeverity").value,
    affected_population: Number(document.getElementById("areaPopulation").value),
    status: document.getElementById("areaStatus").value,
    pos_x: Number(document.getElementById("areaPosX").value),
    pos_y: Number(document.getElementById("areaPosY").value),
    is_supply_hub: document.getElementById("areaIsHub").checked,
  };

  try {
    if (id) {
      await apiRequest(`/api/areas/${id}`, { method: "PUT", body: JSON.stringify(payload) });
      showToast("Disaster area updated.", "success");
    } else {
      await apiRequest("/api/areas", { method: "POST", body: JSON.stringify(payload) });
      showToast("Disaster area created and added to Graph & HashDictionary.", "success");
    }
    closeModal("areaModal");
    loadAreasAndGraph();
  } catch (err) {
    showToast(err.message, "error");
  }
}

async function deleteArea(id) {
  if (!confirm("Delete this area and its connected roads/requests?")) return;
  try {
    await apiRequest(`/api/areas/${id}`, { method: "DELETE" });
    showToast("Area deleted.", "success");
    loadAreasAndGraph();
  } catch (err) {
    showToast(err.message, "error");
  }
}

async function submitRoadForm(event) {
  event.preventDefault();
  const payload = {
    source_area_id: Number(document.getElementById("roadSource").value),
    target_area_id: Number(document.getElementById("roadTarget").value),
    distance_km: Number(document.getElementById("roadDistance").value),
    road_status: document.getElementById("roadStatus").value,
  };

  try {
    const res = await apiRequest("/api/roads", { method: "POST", body: JSON.stringify(payload) });
    showToast(res.message, "success");
    loadAreasAndGraph();
  } catch (err) {
    showToast(err.message, "error");
  }
}

async function updateRoadStatus(roadId, status) {
  try {
    await apiRequest(`/api/roads/${roadId}`, {
      method: "PUT",
      body: JSON.stringify({ road_status: status }),
    });
    showToast(`Road status updated to ${status}.`, "success");
    loadAreasAndGraph();
  } catch (err) {
    showToast(err.message, "error");
  }
}

async function deleteRoad(roadId) {
  try {
    await apiRequest(`/api/roads/${roadId}`, { method: "DELETE" });
    showToast("Road edge removed.", "success");
    loadAreasAndGraph();
  } catch (err) {
    showToast(err.message, "error");
  }
}

async function findShortestRoute() {
  const source = document.getElementById("routeSource").value;
  const target = document.getElementById("routeTarget").value;
  const box = document.getElementById("routeResultBox");

  try {
    const res = await apiRequest(`/api/graph/shortest-path?source=${source}&target=${target}`);
    if (!res.reachable) {
      highlightedPathIds = [];
      box.innerHTML = `<div class="ds-item" style="background:#fef2f2;border-color:#fecaca;">
        <span><strong>No open route available</strong> (roads blocked or disconnected).</span>
        <span class="badge badge-blocked">Unreachable</span>
      </div>`;
    } else {
      highlightedPathIds = res.path_ids;
      box.innerHTML = `<div class="ds-item" style="background:#eff6ff;border-color:#bfdbfe;flex-direction:column;align-items:flex-start;">
        <div><strong>Optimal Route (${res.distance_km} km):</strong> ${escapeHtml(res.path_names.join(" -> "))}</div>
        <div style="color:#475569;margin-top:4px;">BFS Reachable Nodes from Source: ${res.bfs_reachable_ids.length}</div>
      </div>`;
    }
    renderNetworkGraphSvg(
      document.getElementById("areasGraphSvg"),
      graphNodesCache,
      roadsCache,
      highlightedPathIds
    );
  } catch (err) {
    showToast(err.message, "error");
  }
}

function clearHighlightedRoute() {
  highlightedPathIds = [];
  document.getElementById("routeResultBox").innerHTML =
    `<div class="ds-item">Select a source and target node to run Dijkstra's algorithm.</div>`;
  renderNetworkGraphSvg(
    document.getElementById("areasGraphSvg"),
    graphNodesCache,
    roadsCache,
    []
  );
}

document.addEventListener("DOMContentLoaded", loadAreasAndGraph);
