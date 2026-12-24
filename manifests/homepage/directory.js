"use strict";
const $ = (id) => document.getElementById(id);
function el(tag, text, cls) {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  if (cls) node.className = cls;
  return node;
}
const states = {
  online: "Online",
  issue: "Issue",
  auth: "Sign-in",
  redirect: "Redirect",
  unknown: "Unknown",
  stale: "Stale",
};
let data,
  failed = false,
  fetching = false,
  current = { kind: "all", name: "All services" };
function stale() {
  return !data || Date.now() - Date.parse(data.generatedAt) > 150000;
}
function select(kind, name) {
  current = { kind, name };
  $("query").value = "";
  render();
}
function navButton(kind, name, total) {
  const b = el("button");
  b.type = "button";
  b.append(el("span", name), el("span", String(total), "total"));
  if (current.kind === kind && current.name === name)
    b.setAttribute("aria-current", "page");
  b.onclick = () => select(kind, name);
  return b;
}
function link(url, label, cls) {
  let target;
  try {
    target = new URL(url);
  } catch {
    return el("span", label, cls);
  }
  if (!["http:", "https:"].includes(target.protocol))
    return el("span", label, cls);
  const a = el("a", label, cls);
  a.href = target.href;
  return a;
}
function health(item, source) {
  const d = el("details"),
    state = stale() ? "stale" : item.state;
  const s = el("summary", states[state] || "Unknown", "status");
  s.dataset.state = state;
  const http = item.detail?.match(/^HTTP (\d{3})\b/);
  if (http) s.append(el("span", http[1], "code"));
  d.append(
    s,
    el(
      "p",
      [
        source,
        item.detail,
        item.ms != null ? item.ms + " ms" : "",
        stale() ? "Last observation is out of date" : "",
      ]
        .filter(Boolean)
        .join(" · "),
    ),
  );
  return d;
}
function hostButton(name) {
  const b = el("button", name, "host-link");
  b.onclick = () => select("host", name);
  return b;
}
function render() {
  if (!data) return;
  const services = data.services,
    hosts = data.hosts,
    groups = [...new Set(services.map((s) => s.group))].sort();
  $("views").replaceChildren(
    navButton("all", "All services", services.length),
    navButton("hosts", "Hosts", hosts.length),
  );
  $("groups").replaceChildren(
    ...groups.map((g) =>
      navButton("group", g, services.filter((s) => s.group === g).length),
    ),
  );
  $("heading").textContent = current.name;
  const q = $("query").value.toLowerCase().trim(),
    isHosts = current.kind === "hosts";
  $("query").placeholder = isHosts ? "Search hosts…" : "Search this view…";
  let rows = isHosts
    ? hosts
    : services.filter(
        (s) =>
          (current.kind !== "host" || s.hosts.includes(current.name)) &&
          (current.kind !== "group" || s.group === current.name),
      );
  rows = rows.filter((s) =>
    [s.name, s.group, s.role, ...(s.hosts || [])]
      .join(" ")
      .toLowerCase()
      .includes(q),
  );
  const list = $("listing");
  const expanded = new Set(
    Array.from(
      list.querySelectorAll("details[open]"),
      (d) => d.closest("tr").dataset.name,
    ),
  );
  const head = el("tr");
  for (const label of isHosts
    ? ["Host", "Role", "Node health"]
    : ["Service", "Host", "HTTP check", "Latency"]) {
    const cell = el("th", label);
    cell.scope = "col";
    head.append(cell);
  }
  $("columns").replaceChildren(head);
  list.replaceChildren();
  for (const item of rows) {
    const row = el("tr", undefined, "entry"),
      title = el("th"),
      host = el("td");
    title.scope = "row";
    row.dataset.name = item.name;
    if (item.routes) {
      const entries = Object.entries(item.routes).sort(
        ([a], [b]) =>
          ["Tailnet", "LAN", "Cluster"].indexOf(a) -
          ["Tailnet", "LAN", "Cluster"].indexOf(b),
      );
      const first = link(entries[0][1], item.name, "name");
      title.append(first);
      for (const [label, url] of entries.slice(1))
        title.append(link(url, label, "alternate"));
      host.append(
        ...(item.hosts.length
          ? item.hosts.map(hostButton)
          : [el("span", "—", "host-label")]),
      );
    } else {
      const b = hostButton(item.name);
      b.classList.add("name");
      title.append(b);
      host.append(el("span", item.role, "host-label"));
    }
    const check = health(item, item.checkedRoute);
    check.open = expanded.has(item.name);
    const state = el("td");
    state.append(check);
    row.append(title, host, state);
    if (!isHosts)
      row.append(el("td", item.ms == null ? "—" : item.ms + " ms", "latency"));
    list.append(row);
  }
  const warnings = [];
  if (failed) warnings.push("Refresh failed. Showing the last snapshot.");
  if (stale()) warnings.push("Checks are stale.");
  if (current.kind === "host") {
    const h = hosts.find((h) => h.name === current.name);
    if (h)
      warnings.push(
        h.role +
          " · " +
          (stale() ? "Stale" : states[h.state]) +
          " · " +
          h.detail,
      );
  }
  if (!rows.length)
    warnings.push(q ? "No matches." : "No published services on this host.");
  $("notice").textContent = warnings.join(" ");
  $("checked").dateTime = data.generatedAt;
  $("checked").textContent =
    "Checked " +
    new Date(data.generatedAt).toLocaleTimeString([], {
      hour: "2-digit",
      minute: "2-digit",
    });
}
async function refresh() {
  if (fetching) return;
  fetching = true;
  $("refresh").disabled = true;
  try {
    const r = await fetch("/services.json", {
      cache: "no-store",
      signal: AbortSignal.timeout(8000),
    });
    if (!r.ok) throw Error();
    const next = await r.json();
    if (
      !Array.isArray(next.services) ||
      !Array.isArray(next.hosts) ||
      !Number.isFinite(Date.parse(next.generatedAt))
    )
      throw Error();
    failed = false;
    if (!data || data.generatedAt !== next.generatedAt) {
      data = next;
      render();
    } else if (stale() || $("notice").textContent.includes("Refresh failed"))
      render();
  } catch {
    failed = true;
    if (data) render();
    else $("notice").textContent = "Directory unavailable. Try Refresh.";
  } finally {
    fetching = false;
    $("refresh").disabled = false;
  }
}
$("query").addEventListener("input", render);
$("refresh").onclick = refresh;
document.addEventListener("visibilitychange", () => {
  if (!document.hidden) refresh();
});
setInterval(() => {
  if (!document.hidden) refresh();
}, 15000);
refresh();
