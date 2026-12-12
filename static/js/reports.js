/* Reports & Analytics Rendering */

function renderBarChart(containerId, items, labelKey, valueKey, colorFn) {
  const container = document.getElementById(containerId);
  if (!items || !items.length) {
    container.innerHTML = `<div class="empty-state">No data available yet.</div>`;
    return;
  }
  const maxVal = Math.max(1, ...items.map((i) => Number(i[valueKey] || 0)));
  container.innerHTML = items
    .map((item) => {
      const val = Number(item[valueKey] || 0);
      const pct = Math.round((val / maxVal) * 100);
      const color = colorFn ? colorFn(item[labelKey]) : "#2563eb";
      return `
        <div class="bar-row">
          <span style="font-weight:600;color:#334155;">${escapeHtml(item[labelKey])}</span>
          <div class="bar-track">
            <div class="bar-fill" style="width:${pct}%;background:${color};"></div>
          </div>
          <strong style="text-align:right;">${val.toLocaleString()}</strong>
        </div>`;
    })
    .join("");
}

async function loadReports() {
  try {
    const data = await apiRequest("/api/reports/summary");

    renderBarChart(
      "chartCategoryAllocations",
      data.allocations_by_category,
      "category",
      "total_allocated",
      () => "#2563eb"
    );

    renderBarChart(
      "chartInventoryStock",
      data.inventory_by_category,
      "category",
      "total_units",
      () => "#0ea5e9"
    );

    renderBarChart(
      "chartUrgency",
      data.requests_by_urgency,
      "urgency",
      "count",
      (label) => {
        if (label === "Critical") return "#dc2626";
        if (label === "High") return "#ea580c";
        if (label === "Medium") return "#d97706";
        return "#16a34a";
      }
    );

    renderBarChart(
      "chartStatus",
      data.requests_by_status,
      "status",
      "count",
      (label) => {
        if (label === "Delivered") return "#16a34a";
        if (label === "Allocated") return "#2563eb";
        if (label === "Triaged") return "#ea580c";
        if (label === "Queued") return "#7c3aed";
        return "#64748b";
      }
    );

    renderBarChart(
      "chartRoadHealth",
      data.road_health,
      "road_status",
      "count",
      (label) => {
        if (label === "Open") return "#16a34a";
        if (label === "Damaged") return "#f59e0b";
        return "#dc2626";
      }
    );

    const tbody = document.getElementById("areaReportBody");
    if (!data.area_summary.length) {
      tbody.innerHTML = `<tr><td colspan="9" class="empty-state">No disaster zones recorded.</td></tr>`;
      return;
    }

    tbody.innerHTML = data.area_summary
      .map(
        (a) => `
        <tr>
          <td><strong>${escapeHtml(a.name)}</strong></td>
          <td>${escapeHtml(a.region)}</td>
          <td>${escapeHtml(a.disaster_type)}</td>
          <td><span class="${badgeClass(a.severity)}">${escapeHtml(a.severity)}</span></td>
          <td>${Number(a.affected_population).toLocaleString()}</td>
          <td>${a.total_requests}</td>
          <td><strong>${a.units_received}</strong></td>
          <td>${a.avg_route_km} km</td>
          <td><span class="${badgeClass(a.status)}">${escapeHtml(a.status)}</span></td>
        </tr>`
      )
      .join("");
  } catch (err) {
    showToast(err.message, "error");
  }
}

document.addEventListener("DOMContentLoaded", loadReports);
