"use strict";
const $ = (id) => document.getElementById(id);
function el(tag, text, cls) {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  if (cls) node.className = cls;
  return node;
}
const patterns = {
  folder: [
    "..........",
    ".####.....",
    ".#..#####.",
    "##########",
    "#........#",
    "#........#",
    "#........#",
    "##########",
  ],
  host: [
    ".########.",
    "##......##",
    "##......##",
    "##......##",
    ".########.",
    "....##....",
    "..######..",
    "..........",
  ],
  stack: [
    "##########",
    "#......#.#",
    "##########",
    "..........",
    "##########",
    "#......#.#",
    "##########",
    "..........",
  ],
  media: [
    "..######..",
    ".##....##.",
    "##..##..##",
    "#..#..#..#",
    "#..#..#..#",
    "##..##..##",
    ".##....##.",
    "..######..",
  ],
  down: [
    "....##....",
    "....##....",
    "....##....",
    "..######..",
    "...####...",
    "....##....",
    "#........#",
    "##########",
  ],
  alert: [
    "....##....",
    "...####...",
    "...#..#...",
    "..##..##..",
    ".###..###.",
    ".########.",
    "####..####",
    "##########",
  ],
};
const glyphs = {
  "All services": "folder",
  Hosts: "host",
  "Needs attention": "alert",
  Infrastructure: "stack",
  "Media library": "media",
  Downloads: "down",
};
function icon(label, scale = 1) {
  const canvas = el("canvas");
  canvas.width = 12;
  canvas.height = 10;
  canvas.style.width = 12 * scale + "px";
  canvas.style.height = 10 * scale + "px";
  canvas.setAttribute("aria-hidden", "true");
  const ctx = canvas.getContext("2d");
  ctx.fillStyle = "#647c72";
  (patterns[glyphs[label]] || patterns.folder).forEach((row, y) =>
    [...row].forEach((ch, x) => {
      if (ch === "#") ctx.fillRect(x + 1, y + 1, 1, 1);
    }),
  );
  return canvas;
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
  b.append(icon(name), el("span", name), el("span", String(total), "total"));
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
  const problems =
    services.filter((s) => s.state === "issue").length +
    hosts.filter((h) => h.state === "issue").length;
  $("views").replaceChildren(
    navButton("all", "All services", services.length),
    navButton("hosts", "Hosts", hosts.length),
    navButton("attention", "Needs attention", problems),
  );
  $("groups").replaceChildren(
    ...groups.map((g) =>
      navButton("group", g, services.filter((s) => s.group === g).length),
    ),
  );
  $("heading").textContent = current.name;
  $("view-icon").replaceChildren(
    icon(current.kind === "host" ? "Hosts" : current.name, 2),
  );
  const q = $("query").value.toLowerCase().trim(),
    isHosts = current.kind === "hosts",
    attention = current.kind === "attention";
  $("query").placeholder = isHosts ? "Search hosts…" : "Search this view…";
  let rows = services.filter(
    (s) =>
      !isHosts &&
      (!attention || s.state === "issue") &&
      (current.kind !== "host" || s.hosts.includes(current.name)) &&
      (current.kind !== "group" || s.group === current.name),
  );
  if (isHosts || attention)
    rows = rows.concat(hosts.filter((h) => !attention || h.state === "issue"));
  rows = rows.filter((s) =>
    [s.name, s.group, s.role, ...(s.hosts || [])]
      .join(" ")
      .toLowerCase()
      .includes(q),
  );
  const list = $("listing"),
    head = el("div", undefined, "list-head");
  for (const t of [
    isHosts ? "Host" : attention ? "Resource" : "Service",
    isHosts ? "Role" : attention ? "Host / role" : "Host",
    "Health",
  ])
    head.append(el("span", t));
  list.replaceChildren(head);
  for (const item of rows) {
    const row = el("div", undefined, "entry"),
      title = el("div", undefined, "namewrap"),
      host = el("div", undefined, "route-links");
    if (item.routes) {
      const entries = Object.entries(item.routes).sort(
        ([a], [b]) =>
          ["Tailnet", "LAN", "Cluster"].indexOf(a) -
          ["Tailnet", "LAN", "Cluster"].indexOf(b),
      );
      const first = link(entries[0][1], item.name, "name");
      first.prepend(icon(item.group));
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
      b.prepend(icon("Hosts"));
      title.append(b);
      host.append(el("span", item.role, "host-label"));
    }
    row.append(title, host, health(item, item.checkedRoute));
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
    warnings.push(
      q
        ? "No matches."
        : attention
          ? "No issues in the last checks."
          : "No published services on this host.",
    );
  $("notice").textContent = warnings.join(" ");
  $("summary").textContent =
    rows.length +
    " " +
    (isHosts ? "host" : attention ? "resource" : "service") +
    (rows.length === 1 ? "" : "s");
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
