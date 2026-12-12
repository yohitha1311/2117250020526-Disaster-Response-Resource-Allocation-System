/* Priority-Based Resource Allocation Logic */

async function loadAllocations() {
  try {
    const data = await apiRequest("/api/allocations");

    // Queued notice
    const notice = document.getElementById("queuedNotice");
    if (data.queued_count > 0) {
      notice.innerHTML = `
        <span class="badge badge-queued">${data.queued_count} item(s) waiting in FIFO Queue</span>
        <button class="btn btn-secondary btn-sm" onclick="triageAllFromAllocations()">Triage Queued Now</button>
      `;
    } else {
      notice.innerHTML = `<span class="badge badge-open">FIFO Queue Clear</span>`;
    }

    // Heap info & candidates
    const candidates = data.heap_candidates || [];
    document.getElementById("heapQueueInfo").textContent =
      `${candidates.length} triaged request(s) currently ordered in MaxHeapPriorityQueue`;

    const tbody = document.getElementById("heapCandidatesBody");
    if (!candidates.length) {
      tbody.innerHTML = `<tr><td colspan="8" class="empty-state">Priority Queue is empty. Submit or triage requests to begin allocation.</td></tr>`;
    } else {
      tbody.innerHTML = candidates
        .map((req, idx) => {
          const rp = req.route_preview;
          const feasibleBadge = rp.feasible
            ? `<span class="badge badge-open">Ready (${rp.distance_km} km)</span>`
            : `<span class="badge badge-blocked" title="${escapeHtml(rp.reason)}">Blocked / Short</span>`;
          const routeCell = rp.feasible
            ? `<span class="route-pill">${escapeHtml(rp.route_names)}</span>`
            : `<span style="color:#dc2626;font-size:12px;">${escapeHtml(rp.reason)}</span>`;
          const actionBtn = rp.feasible
            ? `<button class="btn btn-primary btn-sm" onclick="allocateSpecific(${req.id})">Allocate</button>`
            : `<button class="btn btn-secondary btn-sm" disabled>Unavailable</button>`;

          return `
            <tr>
              <td><strong>#${idx + 1}</strong></td>
              <td>Req #${req.id}<br/><span class="${badgeClass(req.urgency)}">${escapeHtml(req.urgency)}</span></td>
              <td><strong>${escapeHtml(req.area_name)}</strong></td>
              <td>${escapeHtml(req.resource_name)}<br/><strong>${req.quantity_requested} ${escapeHtml(req.resource_unit)}</strong> (Stock: ${req.available_stock})</td>
              <td><strong>${req.priority_score}</strong></td>
              <td>${routeCell}</td>
              <td>${feasibleBadge}</td>
              <td>${actionBtn}</td>
            </tr>`;
        })
        .join("");
    }

    // Internal Heap Array visualization
    const heapArrayEl = document.getElementById("heapArrayStrip");
    const heapArr = data.heap_array || [];
    if (!heapArr.length) {
      heapArrayEl.innerHTML = `<span style="color:#64748b;">Heap array is empty: []</span>`;
    } else {
      heapArrayEl.innerHTML = heapArr
        .map(
          (node) => `
          <div class="ds-item" style="min-width:170px;">
            <span><strong>[${node.index}]</strong> Req #${node.item.id} (${escapeHtml(node.item.area_name)})</span>
            <span class="badge badge-critical">${node.priority}</span>
          </div>`
        )
        .join("");
    }

    // Dispatch History Table
    const historyBody = document.getElementById("allocationsHistoryBody");
    if (!data.allocations.length) {
      historyBody.innerHTML = `<tr><td colspan="8" class="empty-state">No dispatches recorded yet.</td></tr>`;
    } else {
      historyBody.innerHTML = data.allocations
        .map(
          (al) => `
          <tr>
            <td>#${al.id}</td>
            <td><strong>${escapeHtml(al.area_name)}</strong></td>
            <td>${escapeHtml(al.resource_name)}</td>
            <td>${al.quantity_allocated} ${escapeHtml(al.unit)}</td>
            <td>${escapeHtml(al.hub_name)}</td>
            <td><span class="route-pill">${escapeHtml(al.route_names)}</span></td>
            <td>${al.total_distance_km} km</td>
            <td>
              <select onchange="updateDispatchStatus(${al.id}, this.value)" style="width:auto;padding:4px 8px;">
                <option value="Dispatched" ${al.dispatch_status === "Dispatched" ? "selected" : ""}>Dispatched</option>
                <option value="In Transit" ${al.dispatch_status === "In Transit" ? "selected" : ""}>In Transit</option>
                <option value="Delivered" ${al.dispatch_status === "Delivered" ? "selected" : ""}>Delivered</option>
              </select>
            </td>
          </tr>`
        )
        .join("");
    }
  } catch (err) {
    showToast(err.message, "error");
  }
}

async function allocateNext() {
  try {
    const res = await apiRequest("/api/allocations/allocate-next", { method: "POST" });
    showToast(res.message, "success");
    loadAllocations();
  } catch (err) {
    showToast(err.message, "error");
  }
}

async function autoAllocateAll() {
  try {
    const res = await apiRequest("/api/allocations/auto-allocate", { method: "POST" });
    showToast(res.message, "success");
    loadAllocations();
  } catch (err) {
    showToast(err.message, "error");
  }
}

async function allocateSpecific(reqId) {
  try {
    const res = await apiRequest(`/api/allocations/allocate/${reqId}`, { method: "POST" });
    showToast(res.message, "success");
    loadAllocations();
  } catch (err) {
    showToast(err.message, "error");
  }
}

async function triageAllFromAllocations() {
  try {
    const res = await apiRequest("/api/requests/triage-all", { method: "POST" });
    showToast(res.message, "success");
    loadAllocations();
  } catch (err) {
    showToast(err.message, "error");
  }
}

async function updateDispatchStatus(allocId, status) {
  try {
    const res = await apiRequest(`/api/allocations/${allocId}/status`, {
      method: "PUT",
      body: JSON.stringify({ dispatch_status: status }),
    });
    showToast(res.message, "success");
    loadAllocations();
  } catch (err) {
    showToast(err.message, "error");
  }
}

document.addEventListener("DOMContentLoaded", loadAllocations);
