/* Resource Inventory Management Logic */

let resourcesCache = [];
let hubsCache = [];

async function loadHubs() {
  const res = await apiRequest("/api/areas");
  const allAreas = res.areas;
  hubsCache = allAreas.filter((a) => a.is_supply_hub);
  if (hubsCache.length === 0) hubsCache = allAreas;

  const select = document.getElementById("resHub");
  select.innerHTML = hubsCache
    .map((h) => `<option value="${h.id}">${escapeHtml(h.name)}</option>`)
    .join("");
}

async function loadResources() {
  try {
    const category = document.getElementById("categoryFilter").value;
    const search = document.getElementById("searchFilter").value.trim();
    const params = new URLSearchParams();
    if (category && category !== "All") params.set("category", category);
    if (search) params.set("search", search);

    const data = await apiRequest(`/api/resources?${params.toString()}`);
    resourcesCache = data.resources;
    const stats = data.dictionary_stats;

    document.getElementById("dictStatsStrip").innerHTML = `
      <span class="badge badge-hub">HashDict Entries: ${stats.size}</span>
      <span class="badge badge-open">Buckets: ${stats.capacity}</span>
      <span class="badge badge-medium">Load Factor: ${stats.load_factor}</span>
    `;

    const tbody = document.getElementById("inventoryTableBody");
    if (!resourcesCache.length) {
      tbody.innerHTML = `<tr><td colspan="8" class="empty-state">No resources match your filter.</td></tr>`;
      return;
    }

    tbody.innerHTML = resourcesCache
      .map((r) => {
        const isLow = r.quantity <= r.min_threshold;
        const statusBadge = isLow
          ? `<span class="badge badge-critical">Low Stock</span>`
          : `<span class="badge badge-open">Healthy</span>`;
        return `
          <tr>
            <td>#${r.id}</td>
            <td><strong>${escapeHtml(r.name)}</strong></td>
            <td>${escapeHtml(r.category)}</td>
            <td>${escapeHtml(r.hub_name)}</td>
            <td><strong>${r.quantity}</strong> ${escapeHtml(r.unit)}</td>
            <td>${r.min_threshold} ${escapeHtml(r.unit)}</td>
            <td>${statusBadge}</td>
            <td>
              <div class="toolbar">
                <button class="btn btn-success btn-sm" onclick="openRestockModal(${r.id})">+ Restock</button>
                <button class="btn btn-secondary btn-sm" onclick="openResourceModal(${r.id})">Edit</button>
                <button class="btn btn-danger btn-sm" onclick="deleteResource(${r.id})">Delete</button>
              </div>
            </td>
          </tr>`;
      })
      .join("");
  } catch (err) {
    showToast(err.message, "error");
  }
}

function openResourceModal(resId = null) {
  document.getElementById("resourceForm").reset();
  document.getElementById("resId").value = "";

  if (resId) {
    const r = resourcesCache.find((x) => x.id === resId);
    if (!r) return;
    document.getElementById("resourceModalTitle").textContent = `Edit Resource #${r.id}`;
    document.getElementById("resId").value = r.id;
    document.getElementById("resName").value = r.name;
    document.getElementById("resCategory").value = r.category;
    document.getElementById("resQuantity").value = r.quantity;
    document.getElementById("resUnit").value = r.unit;
    document.getElementById("resThreshold").value = r.min_threshold;
    document.getElementById("resHub").value = r.hub_area_id;
  } else {
    document.getElementById("resourceModalTitle").textContent = "Add New Resource";
  }
  openModal("resourceModal");
}

async function submitResourceForm(event) {
  event.preventDefault();
  const id = document.getElementById("resId").value;
  const payload = {
    name: document.getElementById("resName").value,
    category: document.getElementById("resCategory").value,
    quantity: Number(document.getElementById("resQuantity").value),
    unit: document.getElementById("resUnit").value,
    min_threshold: Number(document.getElementById("resThreshold").value),
    hub_area_id: Number(document.getElementById("resHub").value),
  };

  try {
    if (id) {
      await apiRequest(`/api/resources/${id}`, { method: "PUT", body: JSON.stringify(payload) });
      showToast("Resource updated.", "success");
    } else {
      await apiRequest("/api/resources", { method: "POST", body: JSON.stringify(payload) });
      showToast("Resource added to inventory.", "success");
    }
    closeModal("resourceModal");
    loadResources();
  } catch (err) {
    showToast(err.message, "error");
  }
}

function openRestockModal(resId) {
  const r = resourcesCache.find((x) => x.id === resId);
  if (!r) return;
  document.getElementById("restockResId").value = r.id;
  document.getElementById("restockResLabel").textContent = `${r.name} (Current: ${r.quantity} ${r.unit})`;
  document.getElementById("restockAmount").value = 50;
  openModal("restockModal");
}

async function submitRestockForm(event) {
  event.preventDefault();
  const id = document.getElementById("restockResId").value;
  const amount = Number(document.getElementById("restockAmount").value);
  try {
    const res = await apiRequest(`/api/resources/${id}/restock`, {
      method: "POST",
      body: JSON.stringify({ amount }),
    });
    showToast(res.message, "success");
    closeModal("restockModal");
    loadResources();
  } catch (err) {
    showToast(err.message, "error");
  }
}

async function deleteResource(id) {
  if (!confirm("Delete this resource from inventory?")) return;
  try {
    await apiRequest(`/api/resources/${id}`, { method: "DELETE" });
    showToast("Resource removed.", "success");
    loadResources();
  } catch (err) {
    showToast(err.message, "error");
  }
}

document.addEventListener("DOMContentLoaded", async () => {
  await loadHubs();
  await loadResources();
});
