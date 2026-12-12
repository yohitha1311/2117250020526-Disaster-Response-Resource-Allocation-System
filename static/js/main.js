/* Shared frontend helpers for Disaster Response Resource Allocation System */

function toggleSidebar(open) {
  const sidebar = document.getElementById("sidebar");
  const overlay = document.getElementById("sidebarOverlay");
  if (!sidebar || !overlay) return;
  sidebar.classList.toggle("open", open);
  overlay.classList.toggle("open", open);
}

function showToast(message, type = "info") {
  const container = document.getElementById("toastContainer");
  if (!container) return;
  const toast = document.createElement("div");
  toast.className = `toast ${type}`;
  toast.textContent = message;
  container.appendChild(toast);
  setTimeout(() => {
    toast.remove();
  }, 4200);
}

async function apiRequest(url, options = {}) {
  const config = {
    headers: { "Content-Type": "application/json" },
    ...options,
  };
  const response = await fetch(url, config);
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new Error(data.error || data.message || `Request failed (${response.status})`);
  }
  return data;
}

function badgeClass(value) {
  const normalized = String(value || "").toLowerCase().replace(/\s+/g, "-");
  return `badge badge-${normalized}`;
}

function escapeHtml(text) {
  const div = document.createElement("div");
  div.textContent = text == null ? "" : String(text);
  return div.innerHTML;
}

function openModal(id) {
  const el = document.getElementById(id);
  if (el) el.classList.add("open");
}

function closeModal(id) {
  const el = document.getElementById(id);
  if (el) el.classList.remove("open");
}

/**
 * Render an interactive SVG road network graph from nodes and edges.
 * Supports optional highlighted shortest-path node IDs.
 */
function renderNetworkGraphSvg(svgElement, nodes, edges, highlightPath = []) {
  if (!svgElement) return;
  const width = 640;
  const height = 320;
  const padX = 55;
  const padY = 40;

  const nodeMap = {};
  nodes.forEach((n) => {
    nodeMap[n.id] = {
      ...n,
      cx: padX + ((n.pos_x ?? 50) / 100) * (width - padX * 2),
      cy: padY + ((n.pos_y ?? 50) / 100) * (height - padY * 2),
    };
  });

  const highlightedEdgeSet = new Set();
  for (let i = 0; i < highlightPath.length - 1; i++) {
    const a = highlightPath[i];
    const b = highlightPath[i + 1];
    highlightedEdgeSet.add(`${Math.min(a, b)}-${Math.max(a, b)}`);
  }

  let svgParts = [];

  // Draw road edges
  edges.forEach((edge) => {
    const src = nodeMap[edge.source];
    const dst = nodeMap[edge.destination];
    if (!src || !dst) return;

    const pairKey = `${Math.min(edge.source, edge.destination)}-${Math.max(edge.source, edge.destination)}`;
    const isHighlighted = highlightedEdgeSet.has(pairKey);

    let stroke = "#475569";
    let dash = "";
    let strokeWidth = 2.2;

    if (edge.status === "Blocked") {
      stroke = "#ef4444";
      dash = "6,5";
    } else if (edge.status === "Damaged") {
      stroke = "#f59e0b";
      dash = "4,3";
    } else {
      stroke = "#22c55e";
    }

    if (isHighlighted) {
      stroke = "#38bdf8";
      strokeWidth = 4.5;
      dash = "";
    }

    const midX = (src.cx + dst.cx) / 2;
    const midY = (src.cy + dst.cy) / 2;

    svgParts.push(
      `<line x1="${src.cx}" y1="${src.cy}" x2="${dst.cx}" y2="${dst.cy}" stroke="${stroke}" stroke-width="${strokeWidth}" stroke-dasharray="${dash}" opacity="0.9" />`
    );
    svgParts.push(
      `<rect x="${midX - 18}" y="${midY - 9}" width="36" height="17" rx="4" fill="#1e293b" stroke="${stroke}" stroke-width="0.8" />`
    );
    svgParts.push(
      `<text x="${midX}" y="${midY + 3}" text-anchor="middle" fill="#e2e8f0" font-size="9.5" font-weight="600">${edge.weight}km</text>`
    );
  });

  // Draw area/hub nodes
  Object.values(nodeMap).forEach((node) => {
    const inPath = highlightPath.includes(node.id);
    let fill = "#3b82f6";
    if (!node.is_supply_hub) {
      if (node.severity === "Critical") fill = "#ef4444";
      else if (node.severity === "High") fill = "#f97316";
      else if (node.severity === "Medium") fill = "#eab308";
      else fill = "#22c55e";
    }

    const ring = inPath ? `<circle cx="${node.cx}" cy="${node.cy}" r="18" fill="none" stroke="#38bdf8" stroke-width="3" />` : "";
    const shape = node.is_supply_hub
      ? `<rect x="${node.cx - 11}" y="${node.cy - 11}" width="22" height="22" rx="5" fill="${fill}" stroke="#ffffff" stroke-width="2" />`
      : `<circle cx="${node.cx}" cy="${node.cy}" r="11" fill="${fill}" stroke="#ffffff" stroke-width="2" />`;

    const label = escapeHtml(node.name);
    svgParts.push(ring);
    svgParts.push(shape);
    svgParts.push(
      `<text x="${node.cx}" y="${node.cy + 24}" text-anchor="middle" fill="#f8fafc" font-size="10.5" font-weight="600">${label}</text>`
    );
  });

  svgElement.setAttribute("viewBox", `0 0 ${width} ${height}`);
  svgElement.innerHTML = svgParts.join("");
}
