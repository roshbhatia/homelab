"use strict";
const $ = (id) => document.getElementById(id);
function el(tag, text, cls) {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  if (cls) node.className = cls;
  return node;
}
// Opened on the home network, the page links to addresses that work without Tailscale.
const onTailnet = location.hostname.endsWith(".ts.net");
let data,
  failed = false,
  fetching = false;

function stale() {
  return Date.now() - Date.parse(data.generatedAt) > 150000;
}
function address(app) {
  const { Tailnet, LAN } = app.routes;
  return onTailnet ? Tailnet || LAN : LAN || Tailnet;
}
function needsTailscale(app) {
  return !onTailnet && !app.routes.LAN;
}
function problems() {
  const list = [];
  if (failed) list.push("This page can't refresh. It may be out of date.");
  else if (stale()) list.push("Checks have stopped. This page is out of date.");
  for (const host of data.hosts)
    if (host.state !== "online") list.push(`${host.name} is not responding`);
  list.push(...data.problems);
  for (const app of data.services)
    if (app.state === "issue")
      list.push(`${app.name} isn't working (${app.detail.split(" · ")[0]})`);
  return list;
}
function appLink(app) {
  const url = address(app);
  const node = el(url ? "a" : "span", undefined, "app");
  if (url) node.href = url;
  node.append(el("strong", app.name), el("span", app.note));
  if (app.state === "issue") node.append(el("em", "Not working", "bad"));
  else if (needsTailscale(app)) node.append(el("em", "Needs Tailscale"));
  return node;
}
function section(title, apps) {
  const node = el("section");
  const list = el("div", undefined, "apps");
  list.append(...apps.map(appLink));
  node.append(el("h2", title), list);
  return node;
}
function matches(query) {
  const rank = (app) =>
    app.name.toLowerCase().startsWith(query)
      ? 0
      : app.name.toLowerCase().includes(query)
        ? 1
        : 2;
  return data.services
    .filter((app) =>
      `${app.name} ${app.note} ${app.group}`.toLowerCase().includes(query),
    )
    .sort((a, b) => rank(a) - rank(b));
}
function table(headings, rows) {
  const node = el("table"),
    head = el("tr"),
    body = el("tbody"),
    top = el("thead");
  for (const heading of headings) {
    const cell = el("th", heading);
    cell.scope = "col";
    head.append(cell);
  }
  for (const cells of rows) {
    const row = el("tr");
    for (const cell of cells) {
      const td = el("td");
      td.append(cell);
      row.append(td);
    }
    body.append(row);
  }
  top.append(head);
  node.append(top, body);
  return node;
}
function details() {
  const inGroup = (group) => data.services.filter((s) => s.group === group);
  const rest = data.groups
    .filter((g) => !data.front.includes(g) && inGroup(g).length)
    .map((g) => section(g, inGroup(g)));
  const checks = el("section");
  checks.append(
    el("h2", "Checks"),
    table(
      ["App", "Runs on", "Result", "Time"],
      data.services.map((s) => [
        s.name,
        s.hosts.join(", ") || "—",
        s.detail,
        s.ms == null ? "—" : `${s.ms} ms`,
      ]),
    ),
  );
  const hosts = el("section");
  hosts.append(
    el("h2", "Machines"),
    table(
      ["Name", "Role", "Result"],
      data.hosts.map((h) => [h.name, h.role, h.detail]),
    ),
  );
  return [...rest, hosts, checks];
}
function render() {
  if (!data) return;
  const query = $("query").value.toLowerCase().trim(),
    showDetails = location.hash === "#details";
  const found = problems();
  $("problems").replaceChildren(...found.map((text) => el("li", text)));
  $("problems").hidden = !found.length;
  if (query) {
    const apps = matches(query);
    $("apps").replaceChildren(
      apps.length ? section("Results", apps) : el("p", "No matching app."),
    );
  } else if (showDetails) $("apps").replaceChildren(...details());
  else
    $("apps").replaceChildren(
      ...data.front.map((group) =>
        section(
          group,
          data.services.filter((s) => s.group === group),
        ),
      ),
    );
  const time = new Date(data.generatedAt).toLocaleTimeString([], {
    hour: "numeric",
    minute: "2-digit",
  });
  $("summary").textContent =
    (found.length ? "" : "Everything is working. ") + `Checked ${time}`;
  $("toggle").textContent = showDetails ? "Back to apps" : "Details";
  $("toggle").href = showDetails ? "#" : "#details";
}
async function refresh() {
  if (fetching) return;
  fetching = true;
  try {
    const response = await fetch("/services.json", {
      cache: "no-store",
      signal: AbortSignal.timeout(8000),
    });
    if (!response.ok) throw Error();
    const next = await response.json();
    if (!Array.isArray(next.services) || !Array.isArray(next.problems))
      throw Error();
    data = next;
    failed = false;
    // Replacing links while one has focus would drop a keyboard user's place.
    if (!$("apps").contains(document.activeElement)) render();
  } catch {
    failed = true;
    if (data) render();
    else $("apps").replaceChildren(el("p", "Can't load the apps. Retrying."));
  } finally {
    fetching = false;
  }
}
$("search").addEventListener("submit", (event) => {
  event.preventDefault();
  const query = $("query").value.toLowerCase().trim();
  const first = data && query && matches(query).find(address);
  if (first) location.href = address(first);
});
$("query").addEventListener("input", render);
addEventListener("hashchange", () => {
  $("query").value = "";
  render();
});
document.addEventListener("visibilitychange", () => {
  if (!document.hidden) refresh();
});
setInterval(() => {
  if (!document.hidden) refresh();
}, 15000);
refresh();
