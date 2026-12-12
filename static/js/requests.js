/* Emergency Request Management Logic */

async function loadFormOptions() {
  const [areasRes, resourcesRes] = await Promise.all([
    apiRequest("/api/areas"),
    apiRequest("/api/resources"),
  ]);

  const disasterZones = areasRes.areas.filter((a) => !a.is_supply_hub);
  const areaOptions = (disasterZones.length ? disasterZones : areasRes.areas)
    .map(
      (a) =>
        `<option value="${a.id}">${escapeHtml(a.name)} (${a.severity}, Pop: ${a.affected_population.toLocaleString()})</option>`
    )
    .join("");
  document.getElementById("reqArea").innerHTML = areaOptions;

  const resOptions = resourcesRes.resources
    .map(
      (r) =>
        `<option value="${r.id}">${escapeHtml(r.name)} (${r.quantity} ${escapeHtml(r.unit)} @ ${escapeHtml(r.hub_name)})</option>`
    )
    .join("");
  document.getElementById("reqResource").innerHTML = resOptions;
}

async function loadRequests() {
  try {
    const data = await apiRequest("/api/requests");

    // FIFO Queue panel
    const q = data.fifo_queue || [];
    document.getElementById("fifoQueueBadge").textContent = `${q.length} queued`;
    const qBox = document.getElementById("fifoQueueContainer");
    if (!q.length) {
      qBox.innerHTML = `<div class="empty-state">FIFO Intake Queue is currently empty.</div>`;
    } else {
      qBox.innerHTML = q
        .map(
          (item, idx) => `
          <div class="ds-item">
            <div>
              <strong>#${item.id} ${escapeHtml(item.area_name)}</strong>
              <div style="color:#64748b;">
                Needs ${item.quantity_requested} ${escapeHtml(item.resource_unit)} of ${escapeHtml(item.resource_name)}
              </div>
              <div style="color:#94a3b8;font-size:11px;">Score: ${item.priority_score} &bull; ${escapeHtml(item.requester_name)}</div>
            </div>
            <div style="text-align:right;">
              <span class="badge badge-queued">Queue #${idx + 1}</span>
              <div style="margin-top:4px;"><span class="${badgeClass(item.urgency)}">${escapeHtml(item.urgency)}</span></div>
            </div>
          </div>`
        )
        .join("");
    }

    // All Requests Table
    const tbody = document.getElementById("requestsTableBody");
    if (!data.requests.length) {
      tbody.innerHTML = `<tr><td colspan="9" class="empty-state">No emergency requests submitted yet.</td></tr>`;
      return;
    }

    tbody.innerHTML = data.requests
      .map((r) => {
        const canCancel = r.status === "Queued" || r.status === "Triaged";
        const cancelBtn = canCancel
          ? `<button class="btn btn-danger btn-sm" onclick="cancelRequest(${r.id})">Cancel</button>`
          : `<span style="color:#94a3b8;">--</span>`;
        return `
          <tr>
            <td>#${r.id}</td>
            <td><strong>${escapeHtml(r.area_name)}</strong></td>
            <td>${escapeHtml(r.resource_name)}</td>
            <td>${r.quantity_requested} ${escapeHtml(r.unit)}</td>
            <td><span class="${badgeClass(r.urgency)}">${escapeHtml(r.urgency)}</span></td>
            <td><strong>${r.priority_score}</strong></td>
            <td>${escapeHtml(r.requester_name)}</td>
            <td><span class="${badgeClass(r.status)}">${escapeHtml(r.status)}</span></td>
            <td>${cancelBtn}</td>
          </tr>`;
      })
      .join("");
  } catch (err) {
    showToast(err.message, "error");
  }
}

async function submitRequestForm(event) {
  event.preventDefault();
  const payload = {
    area_id: Number(document.getElementById("reqArea").value),
    resource_id: Number(document.getElementById("reqResource").value),
    quantity_requested: Number(document.getElementById("reqQuantity").value),
    urgency: document.getElementById("reqUrgency").value,
    requester_name: document.getElementById("reqRequester").value,
    notes: document.getElementById("reqNotes").value,
    auto_triage: document.getElementById("reqAutoTriage").checked,
  };

  try {
    const res = await apiRequest("/api/requests", {
      method: "POST",
      body: JSON.stringify(payload),
    });
    showToast(res.message, "success");
    document.getElementById("reqNotes").value = "";
    loadRequests();
  } catch (err) {
    showToast(err.message, "error");
  }
}

async function triageNextRequest() {
  try {
    const res = await apiRequest("/api/requests/triage-next", { method: "POST" });
    showToast(res.message, "success");
    loadRequests();
  } catch (err) {
    showToast(err.message, "error");
  }
}

async function triageAllRequests() {
  try {
    const res = await apiRequest("/api/requests/triage-all", { method: "POST" });
    showToast(res.message, "success");
    loadRequests();
  } catch (err) {
    showToast(err.message, "error");
  }
}

async function cancelRequest(id) {
  if (!confirm(`Cancel emergency request #${id}?`)) return;
  try {
    const res = await apiRequest(`/api/requests/${id}/cancel`, { method: "PUT" });
    showToast(res.message, "success");
    loadRequests();
  } catch (err) {
    showToast(err.message, "error");
  }
}

document.addEventListener("DOMContentLoaded", async () => {
  await loadFormOptions();
  await loadRequests();
});
