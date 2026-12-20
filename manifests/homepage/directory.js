"use strict";

const query = document.querySelector("#query");
const filterToggle = document.querySelector("#filter-toggle");
const filterPanel = document.querySelector("#filter-panel");
const refreshButton = document.querySelector("#refresh");
const directory = document.querySelector("#services");
const rowTemplate = document.querySelector("#service-row");
const message = document.querySelector("#message");
const count = document.querySelector("#count");
const updated = document.querySelector("#updated");

const refreshInterval = 30000;
const healthLabels = {
  ready: "Backend ready",
  unready: "No ready endpoints for one or more backends",
  unknown: "Backend readiness unavailable",
};
let nextRefreshAt = Date.now();

let rows = [];
let directoryKey;
let inFlight = false;
let failed = false;

function safeUrl(value) {
  if (typeof value !== "string") return null;
  try {
    const url = new URL(value);
    if ((url.protocol === "https:" || url.protocol === "http:") && !url.username && !url.password) {
      return url;
    }
  } catch {
    return null;
  }
  return null;
}

function readServices(data) {
  if (!Array.isArray(data?.services)) throw new TypeError("Invalid directory");
  return data.services.map((entry) => {
    if (typeof entry?.name !== "string" || !entry.name.trim()) {
      throw new TypeError("Invalid service");
    }
    const name = typeof entry.label === "string" && entry.label.trim()
      ? entry.label
      : entry.name;
    const description = typeof entry.desc === "string" && entry.desc.trim() !== "SERVICE"
      ? entry.desc.trim()
      : "";
    return {
      name,
      searchName: entry.name,
      description,
      health: Object.hasOwn(healthLabels, entry.health) ? entry.health : "unknown",
      routes: [
        ["Tailscale", safeUrl(entry.ts)?.href],
        ["LAN", safeUrl(entry.lan)?.href],
      ],
      internal: safeUrl(entry.internal)?.href,
    };
  });
}

function render(services) {
  rows = services.map(({ name, searchName, description, health, routes, internal }) => {
    const row = rowTemplate.content.firstElementChild.cloneNode(true);
    row.querySelector("h2").textContent = name;

    const dot = row.querySelector(".dot");
    dot.dataset.health = health;
    dot.title = healthLabels[health];
    dot.setAttribute("aria-label", healthLabels[health]);

    const descriptionNode = row.querySelector(".desc");
    descriptionNode.textContent = description;
    descriptionNode.hidden = !description;

    const clusterDetails = row.querySelector("details");
    let hasRoute = false;
    for (const [label, address] of routes) {
      if (!address) continue;
      const link = document.createElement("a");
      link.href = address;
      link.textContent = hasRoute ? label.toUpperCase() : address.replace(/^https?:\/\//, "").replace(/\/$/, "");
      link.setAttribute("aria-label", name + " via " + label);
      link.title = address;
      if (hasRoute) link.className = "alt";
      clusterDetails.before(link);
      hasRoute = true;
    }

    if (!hasRoute) {
      const route = document.createElement("span");
      route.textContent = internal ? "CLUSTER INTERNAL" : "NO BROWSER ROUTE";
      clusterDetails.before(route);
    }

    if (internal) {
      clusterDetails.hidden = false;
      clusterDetails.querySelector("code").textContent = internal;
    }

    const searchable = [name, searchName, description].join(" ").toLowerCase();
    return { row, searchable };
  });
  directory.replaceChildren(...rows.map(({ row }) => row));
}

function filter() {
  const terms = query.value.toLowerCase().trim().split(/\s+/).filter(Boolean);
  let visible = 0;
  for (const { row, searchable } of rows) {
    row.hidden = !terms.every((term) => searchable.includes(term));
    if (!row.hidden) visible += 1;
  }

  const loaded = directoryKey !== undefined;
  if (loaded) {
    count.textContent = terms.length ? `${visible} OF ${rows.length}` : `${rows.length} REGISTERED`;
  }

  let status = "";
  if (failed) {
    status = loaded
      ? "Couldn’t refresh. Showing the last loaded directory."
      : "Couldn’t load the service directory. Try refreshing.";
  } else if (!loaded) {
    status = "Loading services…";
  } else if (!rows.length) {
    status = "No services are published.";
  } else if (!visible) {
    status = "No services match your search.";
  }
  if (message.textContent !== status) message.textContent = status;
}

async function refresh() {
  if (inFlight) return;
  inFlight = true;
  refreshButton.setAttribute("aria-disabled", "true");
  updateTimer();
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), 8000);
  try {
    const response = await fetch("/services.json", { cache: "no-store", signal: controller.signal });
    if (!response.ok) throw new Error("Directory request failed");
    const data = await response.json();
    const services = readServices(data);
    const key = JSON.stringify(services);
    if (key !== directoryKey) {
      render(services);
      directoryKey = key;
    }
    failed = false;
    const generatedAt = typeof data.generatedAt === "string" ? Date.parse(data.generatedAt) : NaN;
    if (Number.isFinite(generatedAt)) {
      updated.dateTime = new Date(generatedAt).toISOString();
      updated.textContent = "REPORT GENERATED: " + updated.dateTime.slice(0, 19).replace("T", " ") + " UTC";
    } else {
      updated.removeAttribute("datetime");
      updated.textContent = "REPORT TIME UNAVAILABLE";
    }
  } catch {
    failed = true;
  } finally {
    clearTimeout(timeout);
    refreshButton.removeAttribute("aria-disabled");
    inFlight = false;
    nextRefreshAt = Date.now() + refreshInterval;
    updateTimer();
    filter();
  }
}

function updateTimer() {
  const remaining = Math.max(0, Math.ceil((nextRefreshAt - Date.now()) / 1000));
  refreshButton.textContent = inFlight ? "REFRESHING…" : `NEXT REFRESH: ${remaining}s`;
}

filterToggle.addEventListener("click", () => {
  filterPanel.hidden = !filterPanel.hidden;
  filterToggle.setAttribute("aria-expanded", String(!filterPanel.hidden));
  if (filterPanel.hidden) {
    query.value = "";
    filter();
  } else {
    query.focus();
  }
});
query.addEventListener("input", filter);
refreshButton.addEventListener("click", refresh);
setInterval(() => {
  if (document.hidden) return;
  if (Date.now() >= nextRefreshAt) refresh();
  updateTimer();
}, 1000);
refresh();
