/**
 * Purplle Store Intelligence Dashboard
 * Fetches metrics from FastAPI backend and renders Chart.js visualizations.
 * Auto-refreshes every 10 seconds.
 */

const REFRESH_INTERVAL_MS = 10_000;

const API = {
  footfall: "/api/v1/metrics/footfall",
  occupancy: "/api/v1/metrics/occupancy",
  conversion: "/api/v1/metrics/conversion",
  dwell: "/api/v1/metrics/dwell",
  funnel: "/api/v1/funnel/",
};

const CAMERAS = [
  { id: "CAM1", zone: "skincare", label: "Skincare Area" },
  { id: "CAM2", zone: "makeup", label: "Makeup Area" },
  { id: "CAM3", zone: "entrance", label: "Entrance" },
  { id: "CAM4", zone: "staff_room", label: "Staff Room" },
  { id: "CAM5", zone: "billing", label: "Billing Counter" },
];

const ZONE_ORDER = ["entrance", "skincare", "makeup", "staff_room", "billing"];

const CHART_COLORS = {
  purple: "rgba(108, 4, 115, 0.75)",
  purpleLight: "rgba(156, 39, 176, 0.5)",
  teal: "rgba(13, 148, 136, 0.75)",
  orange: "rgba(234, 88, 12, 0.75)",
  pink: "rgba(219, 39, 119, 0.75)",
  slate: "rgba(100, 116, 139, 0.6)",
};

let funnelChart = null;
let occupancyChart = null;
let dwellChart = null;

/** Fetch JSON from an API endpoint; returns null on failure. */
async function fetchJSON(url) {
  try {
    const response = await fetch(url);
    if (!response.ok) return null;
    const data = await response.json();
    return data;
  } catch {
    return null;
  }
}

/** Format a number for display. */
function fmtNum(value) {
  if (value == null || Number.isNaN(value)) return "—";
  return Number(value).toLocaleString();
}

/** Format percentage. */
function fmtPct(value) {
  if (value == null || Number.isNaN(value)) return "—";
  return `${Number(value).toFixed(1)}%`;
}

/** Capitalize zone name for display. */
function fmtZone(zone) {
  return zone.replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase());
}

/** Initialize Chart.js instances. */
function initCharts() {
  const funnelCtx = document.getElementById("funnelChart").getContext("2d");
  funnelChart = new Chart(funnelCtx, {
    type: "bar",
    data: {
      labels: ["Entered", "Skincare", "Makeup", "Billing"],
      datasets: [{
        label: "Visitors",
        data: [0, 0, 0, 0],
        backgroundColor: [
          CHART_COLORS.purple,
          CHART_COLORS.teal,
          CHART_COLORS.pink,
          CHART_COLORS.orange,
        ],
        borderRadius: 6,
        borderSkipped: false,
      }],
    },
    options: {
      indexAxis: "y",
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { display: false },
        tooltip: {
          callbacks: {
            label: (ctx) => ` ${fmtNum(ctx.raw)} visitors`,
          },
        },
      },
      scales: {
        x: {
          beginAtZero: true,
          grid: { color: "rgba(0,0,0,0.04)" },
          ticks: { precision: 0 },
        },
        y: {
          grid: { display: false },
        },
      },
    },
  });

  const occupancyCtx = document.getElementById("occupancyChart").getContext("2d");
  occupancyChart = new Chart(occupancyCtx, {
    type: "bar",
    data: {
      labels: [],
      datasets: [{
        label: "Current Occupancy",
        data: [],
        backgroundColor: CHART_COLORS.purple,
        borderRadius: 6,
      }],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { display: false },
        tooltip: {
          callbacks: {
            label: (ctx) => ` ${fmtNum(ctx.raw)} people`,
          },
        },
      },
      scales: {
        y: {
          beginAtZero: true,
          grid: { color: "rgba(0,0,0,0.04)" },
          ticks: { precision: 0 },
        },
        x: {
          grid: { display: false },
        },
      },
    },
  });

  const dwellCtx = document.getElementById("dwellChart").getContext("2d");
  dwellChart = new Chart(dwellCtx, {
    type: "bar",
    data: {
      labels: [],
      datasets: [
        {
          label: "Avg Dwell (s)",
          data: [],
          backgroundColor: CHART_COLORS.teal,
          borderRadius: 6,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { display: false },
        tooltip: {
          callbacks: {
            label: (ctx) => ` ${Number(ctx.raw).toFixed(1)}s avg dwell`,
          },
        },
      },
      scales: {
        y: {
          beginAtZero: true,
          grid: { color: "rgba(0,0,0,0.04)" },
          title: { display: true, text: "Seconds" },
        },
        x: {
          grid: { display: false },
        },
      },
    },
  });
}

/** Update KPI card values. */
function updateKPIs(footfall, conversion, funnel, occupancy) {
  document.getElementById("kpi-footfall").textContent = fmtNum(footfall?.total_visitors);
  document.getElementById("kpi-entered").textContent = fmtNum(funnel?.entered);
  document.getElementById("kpi-conversion").textContent = fmtPct(conversion?.conversion_rate);
  document.getElementById("kpi-occupancy").textContent = fmtNum(
    Object.values(occupancy?.zones || {}).reduce((sum, n) => sum + (n || 0), 0)
  );
}

/** Render store zone overview tiles. */
function updateZoneOverview(occupancy) {
  const container = document.getElementById("zone-overview");
  const zones = occupancy?.zones || {};

  container.innerHTML = ZONE_ORDER.map((zone) => {
    const count = zones[zone] ?? 0;
    const activeClass = count > 0 ? "active" : "";
    return `
      <div class="col-sm-6 col-md-4">
        <div class="zone-tile ${activeClass}">
          <div class="zone-tile-name">${fmtZone(zone)}</div>
          <div class="zone-tile-count">${fmtNum(count)}</div>
          <div class="zone-tile-label">current occupancy</div>
        </div>
      </div>`;
  }).join("");
}

/** Render multi-camera status panel from occupancy data. */
function updateCameraStatus(occupancy, funnel) {
  const container = document.getElementById("camera-status");
  const zones = occupancy?.zones || {};

  container.innerHTML = CAMERAS.map((cam) => {
    const occ = zones[cam.zone] ?? 0;
    let status = "idle";
    let statusLabel = "Idle";

    if (occ > 0) {
      status = "active";
      statusLabel = "Active";
    } else if (funnel && hasFunnelActivity(funnel, cam.zone)) {
      status = "processing";
      statusLabel = "Data";
    }

    return `
      <li class="list-group-item camera-item">
        <div>
          <div class="camera-name"><i class="bi bi-camera-video me-1"></i>${cam.id}</div>
          <div class="camera-zone">${cam.label}</div>
        </div>
        <span class="status-pill ${status}">${statusLabel}</span>
      </li>`;
  }).join("");
}

/** Check if funnel data shows activity for a zone. */
function hasFunnelActivity(funnel, zone) {
  const map = {
    entrance: funnel.entered,
    skincare: funnel.visited_skincare,
    makeup: funnel.visited_makeup,
    billing: funnel.reached_billing,
    staff_room: 0,
  };
  return (map[zone] || 0) > 0;
}

/** Update funnel chart and badge. */
function updateFunnelChart(funnel) {
  if (!funnel) return;

  funnelChart.data.datasets[0].data = [
    funnel.entered,
    funnel.visited_skincare,
    funnel.visited_makeup,
    funnel.reached_billing,
  ];
  funnelChart.update();

  document.getElementById("funnel-conversion-badge").textContent =
    `Funnel conversion: ${fmtPct(funnel.conversion_rate)}`;
}

/** Update occupancy bar chart. */
function updateOccupancyChart(occupancy) {
  if (!occupancy) return;

  const labels = ZONE_ORDER.map(fmtZone);
  const data = ZONE_ORDER.map((z) => occupancy.zones?.[z] ?? 0);

  occupancyChart.data.labels = labels;
  occupancyChart.data.datasets[0].data = data;
  occupancyChart.update();
}

/** Update dwell time chart or show empty state. */
function updateDwellChart(dwell) {
  const emptyEl = document.getElementById("dwell-empty");
  const canvasEl = document.getElementById("dwellChart");

  // API returns { "skincare": 12.5, "makeup": 8.2, ... }
  const entries =
    dwell && typeof dwell === "object" && !Array.isArray(dwell)
      ? Object.entries(dwell).filter(([, value]) => value != null)
      : [];

  if (entries.length === 0) {
    emptyEl.classList.remove("d-none");
    canvasEl.classList.add("d-none");
    return;
  }

  emptyEl.classList.add("d-none");
  canvasEl.classList.remove("d-none");

  entries.sort(([zoneA], [zoneB]) => ZONE_ORDER.indexOf(zoneA) - ZONE_ORDER.indexOf(zoneB));

  dwellChart.data.labels = entries.map(([zone]) => fmtZone(zone));
  dwellChart.data.datasets[0].data = entries.map(([, value]) => Number(value));
  dwellChart.update();
}

/** Populate recent events summary table from available API data. */
function updateEventsTable(footfall, conversion, funnel, occupancy) {
  const tbody = document.getElementById("events-table-body");
  const rows = [];

  if (footfall) {
    rows.push({
      metric: "Footfall",
      zone: "All zones",
      value: fmtNum(footfall.total_visitors),
      source: "metrics/footfall",
    });
  }

  if (conversion) {
    rows.push({
      metric: "Purchasers",
      zone: "Billing",
      value: fmtNum(conversion.purchasers),
      source: "metrics/conversion",
    });
    rows.push({
      metric: "Conversion Rate",
      zone: "Entrance → Billing",
      value: fmtPct(conversion.conversion_rate),
      source: "metrics/conversion",
    });
  }

  if (funnel) {
    rows.push({
      metric: "Funnel Entry",
      zone: "Entrance",
      value: fmtNum(funnel.entered),
      source: "funnel",
    });
    rows.push({
      metric: "Reached Billing",
      zone: "Billing",
      value: fmtNum(funnel.reached_billing),
      source: "funnel",
    });
  }

  if (occupancy?.zones) {
    for (const zone of ZONE_ORDER) {
      const count = occupancy.zones[zone];
      if (count != null && count > 0) {
        rows.push({
          metric: "Zone Occupancy",
          zone: fmtZone(zone),
          value: fmtNum(count),
          source: "metrics/occupancy",
        });
      }
    }
  }

  if (rows.length === 0) {
    tbody.innerHTML =
      '<tr><td colspan="4" class="text-center text-muted py-4">No data available yet. Run the pipeline to ingest events.</td></tr>';
    return;
  }

  tbody.innerHTML = rows
    .map(
      (r) => `
    <tr>
      <td>${r.metric}</td>
      <td>${r.zone}</td>
      <td><strong>${r.value}</strong></td>
      <td><span class="source-badge">${r.source}</span></td>
    </tr>`
    )
    .join("");
}

/** Update last-refreshed timestamp. */
function updateTimestamp() {
  const el = document.getElementById("last-updated");
  const now = new Date();
  el.textContent = `Last updated: ${now.toLocaleTimeString()}`;
}

/** Fetch all endpoints and refresh the dashboard. */
async function refreshDashboard() {
  const [footfall, occupancy, conversion, dwell, funnel] = await Promise.all([
    fetchJSON(API.footfall),
    fetchJSON(API.occupancy),
    fetchJSON(API.conversion),
    fetchJSON(API.dwell),
    fetchJSON(API.funnel),
  ]);

  updateKPIs(footfall, conversion, funnel, occupancy);
  updateZoneOverview(occupancy);
  updateCameraStatus(occupancy, funnel);
  updateFunnelChart(funnel);
  updateOccupancyChart(occupancy);
  updateDwellChart(dwell);
  updateEventsTable(footfall, conversion, funnel, occupancy);
  updateTimestamp();
}

/** Bootstrap the dashboard. */
document.addEventListener("DOMContentLoaded", () => {
  initCharts();
  refreshDashboard();
  setInterval(refreshDashboard, REFRESH_INTERVAL_MS);
});
