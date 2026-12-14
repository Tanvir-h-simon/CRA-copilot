// CRA Copilot frontend: plain JavaScript, no framework.
// It talks only to our own API (/api/v1/...). The login token is kept in localStorage.

const API = "/api/v1";
let token = localStorage.getItem("token");
let me = null;               // the logged-in user
let incidents = [];          // open incidents, used by the live countdowns
let products = [];           // products with their finding counts
let current = null;          // product open in the drawer
let currentFindings = [];
let conversationId = null;   // the agent conversation we are in

const $ = (id) => document.getElementById(id);
const canEdit = () => me && (me.role === "admin" || me.role === "security_engineer");

// ---------- helpers ----------

// Every API call goes through here: adds the token and turns errors into readable messages
async function api(path, options = {}) {
  const headers = options.headers || {};
  if (token) headers["Authorization"] = "Bearer " + token;
  if (options.json !== undefined) {
    headers["Content-Type"] = "application/json";
    options.body = JSON.stringify(options.json);
  }
  const response = await fetch(API + path, { ...options, headers });
  if (response.status === 401 && path !== "/auth/login") {
    logout();
    throw new Error("Your session expired. Please sign in again.");
  }
  if (response.status === 204) return null;
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    let detail = data.detail || response.statusText;
    if (Array.isArray(detail)) detail = detail.map((d) => d.msg).join(", ");  // 422 validation errors
    throw new Error(detail);
  }
  return data;
}

// Text from the API is never inserted as raw HTML (it could contain <script>)
function esc(text) {
  return String(text ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}

function toast(text, bad = false) {
  const div = document.createElement("div");
  div.className = "toast" + (bad ? " bad" : "");
  div.textContent = text;
  $("toasts").appendChild(div);
  setTimeout(() => div.remove(), 4000);
}

// "23:37:04" style countdown, or null if there is no deadline
function countdown(due) {
  if (!due) return null;
  let s = Math.floor((new Date(due) - Date.now()) / 1000);
  const late = s < 0;
  s = Math.abs(s);
  const d = Math.floor(s / 86400);
  const h = Math.floor((s % 86400) / 3600);
  const m = Math.floor((s % 3600) / 60);
  const sec = s % 60;
  const pad = (n) => String(n).padStart(2, "0");
  const text = (d ? `${d}d ` : "") + `${pad(h)}:${pad(m)}:${pad(sec)}`;
  return { text, late };
}

const fmtDate = (iso) => (iso ? new Date(iso).toLocaleString([], { dateStyle: "medium", timeStyle: "short" }) : "not set");
const fmtTime = (iso) => new Date(iso).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });

// ---------- theme and colours ----------

const ACCENTS = [
  { id: "forest", name: "Forest", ground: "#00463c", signal: "#c9f27a" },
  { id: "eu", name: "EU blue", ground: "#10298a", signal: "#f5c400" },
  { id: "plum", name: "Plum", ground: "#3b1f5e", signal: "#ffb199" },
  { id: "graphite", name: "Graphite", ground: "#1d2228", signal: "#7ee8da" },
];

function renderSwatches() {
  const active = document.documentElement.dataset.accent;
  $("swatches").innerHTML = ACCENTS.map((a) => `
    <button class="swatch" role="radio" aria-checked="${a.id === active}" aria-label="${a.name} colours"
      title="${a.name}" data-accent="${a.id}" style="background:${a.ground}; --sw-signal:${a.signal}"></button>`).join("");
}

$("swatches").addEventListener("click", (event) => {
  const button = event.target.closest("[data-accent]");
  if (!button) return;
  document.documentElement.dataset.accent = button.dataset.accent;
  localStorage.setItem("accent", button.dataset.accent);
  renderSwatches();
});

$("theme-toggle").addEventListener("click", () => {
  const next = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
  document.documentElement.dataset.theme = next;
  localStorage.setItem("theme", next);
});

// ---------- login / logout ----------

$("login-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  $("login-error").textContent = "";
  try {
    // The login endpoint expects a form (OAuth2 standard), not JSON
    const form = new URLSearchParams({ username: $("login-email").value, password: $("login-password").value });
    const data = await api("/auth/login", { method: "POST", body: form });
    token = data.access_token;
    localStorage.setItem("token", token);
    await start();
  } catch (error) {
    $("login-error").textContent = error.message;
  }
});

function logout() {
  token = null;
  me = null;
  localStorage.removeItem("token");
  $("me-menu").classList.add("hidden");
  $("app-view").classList.add("hidden");
  $("login-view").classList.remove("hidden");
}
$("logout").addEventListener("click", logout);
$("avatar").addEventListener("click", () => $("me-menu").classList.toggle("hidden"));

async function start() {
  me = await api("/auth/me");
  $("avatar").textContent = me.email[0].toUpperCase();
  $("me-email").textContent = me.email;
  $("me-role").textContent = me.role.replace("_", " ");
  document.querySelectorAll(".editor-only").forEach((el) => el.classList.toggle("hidden", !canEdit()));
  $("login-view").classList.add("hidden");
  $("app-view").classList.remove("hidden");
  renderSwatches();
  showPage("overview");
}

// ---------- pages ----------

function showPage(name) {
  document.querySelectorAll("#nav button").forEach((b) => b.classList.toggle("active", b.dataset.page === name));
  document.querySelectorAll("[data-band]").forEach((el) => el.classList.toggle("hidden", el.dataset.band !== name));
  document.querySelectorAll(".page").forEach((el) => el.classList.toggle("hidden", el.id !== "page-" + name));
  if (name === "overview") loadOverview();
  if (name === "incidents") loadIncidents();
  if (name === "products") loadProducts();
  if (name === "agent") $("chat-input").focus();
}

$("nav").addEventListener("click", (event) => {
  const button = event.target.closest("[data-page]");
  if (button) showPage(button.dataset.page);
});
document.addEventListener("click", (event) => {
  const link = event.target.closest("[data-goto]");
  if (link) showPage(link.dataset.goto);
});

// ---------- data loading ----------

async function loadIncidentData(openOnly = true) {
  incidents = await api(`/incidents?open_only=${openOnly}`);
  const open = incidents.filter((i) => i.status !== "closed" && i.status !== "final_report_sent");
  $("nav-count").textContent = open.length;
  $("nav-count").classList.toggle("hidden", open.length === 0);
}

// Products plus their open findings, counted per severity
async function loadProductData() {
  const search = $("product-search").value.trim();
  const list = await api("/products" + (search ? `?search=${encodeURIComponent(search)}` : ""));
  products = await Promise.all(list.map(async (p) => {
    const [findings, components] = await Promise.all([
      api(`/products/${p.id}/findings?status=open`),
      api(`/products/${p.id}/components`),
    ]);
    const sev = { CRITICAL: 0, HIGH: 0, MEDIUM: 0, LOW: 0 };
    findings.forEach((f) => { sev[f.vulnerability.severity in sev ? f.vulnerability.severity : "LOW"] += 1; });
    const kev = findings.filter((f) => f.vulnerability.in_kev).length;
    return { ...p, open: findings.length, sev, kev, components: components.length };
  }));
  // Highest risk first: exploited, then critical, then total
  products.sort((a, b) => b.kev - a.kev || b.sev.CRITICAL - a.sev.CRITICAL || b.open - a.open);
}

// ---------- overview ----------

async function loadOverview() {
  try {
    await Promise.all([loadIncidentData(true), loadProductData()]);
  } catch (error) {
    toast(error.message, true);
    return;
  }
  const due = incidents.filter((i) => i.next_deadline_at).sort((a, b) => new Date(a.next_deadline_at) - new Date(b.next_deadline_at));
  const totalOpen = products.reduce((n, p) => n + p.open, 0);
  const exploited = products.reduce((n, p) => n + p.kev, 0);

  if (due.length === 0) {
    $("ov-title").textContent = "No CRA report is due right now";
    $("ov-sub").textContent = "No actively exploited vulnerability in a product sold in the EU. Scan your products after every release.";
  } else {
    const first = due[0];
    $("ov-title").textContent = `${due.length} CRA report${due.length > 1 ? "s" : ""} due, the first at ${fmtTime(first.next_deadline_at)}`;
    $("ov-sub").textContent = `${first.product_name} has an actively exploited vulnerability (${first.cve_id}). Its next report is the ${first.next_deadline.replace("_", " ")}.`;
  }
  $("ov-stats").innerHTML = `
    <div><b>${totalOpen}</b><span>open findings</span></div>
    <div><b class="hot">${exploited}</b><span>actively exploited</span></div>
    <div><b class="sig">${products.length}</b><span>products</span></div>`;

  $("ov-tickets").innerHTML = due.length === 0
    ? '<div class="ticket calm">All reporting clocks are quiet.</div>'
    : due.slice(0, 4).map((i) => `
      <div class="ticket">
        <div class="time" data-due="${esc(i.next_deadline_at)}"></div>
        <div class="what"><b>${esc(i.product_name)}, ${esc(i.cve_id)}</b>
          <span>${esc(REPORTS[i.next_deadline])} due ${esc(fmtDate(i.next_deadline_at))}</span></div>
        <button class="btn signal" data-draft="${i.id}">Draft</button>
      </div>`).join("");

  $("ov-products").innerHTML = productRows(products.slice(0, 5));
  tick();
}

function productRows(list) {
  if (list.length === 0) return '<div class="empty">No products yet.</div>';
  return list.map((p) => {
    const pct = (n) => (p.open ? (n / p.open) * 100 : 0);
    const tag = p.kev ? `<span class="tag hot">${p.kev} exploited</span>`
      : p.open ? '<span class="tag">no exploits</span>' : '<span class="tag ok">clean</span>';
    return `
      <button class="risk-row" data-product="${p.id}">
        <div><div class="name">${esc(p.name)}</div>
          <div class="meta">v${esc(p.version)} · ${p.on_eu_market ? "EU market" : "not in EU"} · ${p.components} components</div></div>
        <div class="num">${p.open}</div>
        <div class="tagcell">${tag}</div>
        <div class="bar" title="Critical ${p.sev.CRITICAL}, high ${p.sev.HIGH}, medium ${p.sev.MEDIUM}, low ${p.sev.LOW}">
          <span class="sev-CRITICAL" style="width:${pct(p.sev.CRITICAL)}%"></span><span class="sev-HIGH" style="width:${pct(p.sev.HIGH)}%"></span>
          <span class="sev-MEDIUM" style="width:${pct(p.sev.MEDIUM)}%"></span><span class="sev-LOW" style="width:${pct(p.sev.LOW)}%"></span>
        </div>
      </button>`;
  }).join("") + `<div class="legend"><span><i class="sev sev-CRITICAL"></i>Critical</span><span><i class="sev sev-HIGH"></i>High</span>
    <span><i class="sev sev-MEDIUM"></i>Medium</span><span><i class="sev sev-LOW"></i>Low or unknown</span></div>`;
}

// Questions from the overview go to the agent page
$("ov-chips").addEventListener("click", (event) => {
  const chip = event.target.closest(".chip");
  if (chip) askAgent(chip.textContent);
});
$("ov-ask").addEventListener("submit", (event) => {
  event.preventDefault();
  askAgent($("ov-q").value);
  $("ov-q").value = "";
});

// ---------- incidents ----------

const REPORTS = {
  early_warning: "Early warning",
  notification: "Notification",
  final_report: "Final report",
};
const NEXT_STATUS = {
  open: ["early_warning_sent", "Early warning sent"],
  early_warning_sent: ["notification_sent", "Notification sent"],
  notification_sent: ["final_report_sent", "Final report sent"],
  final_report_sent: ["closed", "Close incident"],
};
const ORDER = ["open", "early_warning_sent", "notification_sent", "final_report_sent", "closed"];

async function loadIncidents() {
  const openOnly = document.querySelector("#inc-filter .active").dataset.open;
  try {
    await loadIncidentData(openOnly === "true");
  } catch (error) {
    toast(error.message, true);
    return;
  }
  if (incidents.length === 0) {
    $("incidents-list").innerHTML = '<div class="empty">No incidents. A scan opens one automatically when it finds an actively exploited vulnerability in a product sold in the EU.</div>';
    return;
  }
  $("incidents-list").innerHTML = incidents.map((i) => {
    const stage = ORDER.indexOf(i.status);
    const steps = [
      ["Early warning", "24 hours", i.early_warning_due],
      ["Notification", "72 hours", i.notification_due],
      ["Final report", "14 days after fix", i.final_report_due],
    ].map(([title, rule, dueAt], n) => {
      let cls = "";
      if (stage > n) cls = "done";
      else if (stage === n) cls = i.overdue ? "late" : "now";
      return `<div class="step ${cls}"><b>${title}</b><span class="muted">${rule} · ${esc(fmtDate(dueAt))}</span></div>`;
    }).join("");
    const next = NEXT_STATUS[i.status];
    const actions = [];
    if (canEdit() && next) actions.push(`<button class="btn solid" data-incident="${i.id}" data-status="${next[0]}">Mark: ${next[1]}</button>`);
    if (canEdit() && i.status === "notification_sent" && !i.fix_available_at) {
      actions.push(`<button class="btn line" data-fix="${i.id}">Fix is available now</button>`);
    }
    if (i.next_deadline) actions.push(`<button class="btn line" data-draft="${i.id}">Draft ${esc(REPORTS[i.next_deadline].toLowerCase())} with AI</button>`);
    return `
      <article class="incident">
        <div>
          <h3>${esc(i.product_name)}</h3>
          <div class="muted"><span class="mono">${esc(i.cve_id || "no CVE id")}</span> · <span class="tag hot">${esc(i.severity)}</span> · status ${esc(i.status.replaceAll("_", " "))}</div>
        </div>
        <div class="count" data-due="${esc(i.next_deadline_at || "")}"></div>
        <div class="steps">${steps}</div>
        <div class="inc-actions">${actions.join("")}</div>
      </article>`;
  }).join("");
  tick();
}

$("inc-filter").addEventListener("click", (event) => {
  const button = event.target.closest("button");
  if (!button) return;
  document.querySelectorAll("#inc-filter button").forEach((b) => b.classList.toggle("active", b === button));
  loadIncidents();
});

$("incidents-list").addEventListener("click", async (event) => {
  const statusBtn = event.target.closest("[data-status]");
  const fixBtn = event.target.closest("[data-fix]");
  try {
    if (statusBtn) {
      statusBtn.disabled = true;
      await api(`/incidents/${statusBtn.dataset.incident}`, { method: "PATCH", json: { status: statusBtn.dataset.status } });
      toast("Incident updated. The next clock is running.");
      loadIncidents();
    }
    if (fixBtn) {
      await api(`/incidents/${fixBtn.dataset.fix}`, { method: "PATCH", json: { fix_available_at: new Date().toISOString() } });
      toast("Fix recorded. The 14 day final report clock started.");
      loadIncidents();
    }
  } catch (error) {
    toast(error.message, true);
    if (statusBtn) statusBtn.disabled = false;
  }
});

// "Draft with AI" buttons (overview tickets and incident cards)
document.addEventListener("click", (event) => {
  const button = event.target.closest("[data-draft]");
  if (!button) return;
  const i = incidents.find((x) => String(x.id) === button.dataset.draft);
  if (!i) return;
  const report = REPORTS[i.next_deadline] || "report";
  askAgent(`Draft the CRA ${report.toLowerCase()} for ${i.product_name}, vulnerability ${i.cve_id}. ` +
    `Use the incident data and list every element that CRA Article 14 requires for it. Mark unknown facts as [TO FILL IN].`);
});

// One timer updates every countdown on the page
function tick() {
  document.querySelectorAll("[data-due]").forEach((el) => {
    const c = countdown(el.dataset.due);
    if (!c) { el.innerHTML = el.classList.contains("count") ? "<small>no deadline running</small>" : "--:--"; return; }
    el.classList.toggle("late", c.late);
    el.innerHTML = el.classList.contains("count")
      ? `${c.text}<small>${c.late ? "overdue" : "left"}</small>`
      : (c.late ? "-" : "") + c.text;
  });
}
setInterval(tick, 1000);

// ---------- products ----------

async function loadProducts() {
  try {
    await loadProductData();
    $("products-list").innerHTML = productRows(products);
  } catch (error) {
    toast(error.message, true);
  }
}

let searchTimer;
$("product-search").addEventListener("input", () => {
  clearTimeout(searchTimer);
  searchTimer = setTimeout(loadProducts, 300);  // wait until the user stops typing
});

$("new-product-btn").addEventListener("click", () => $("product-form").classList.toggle("hidden"));

// Fill the slug from the name: "Shop Backend" -> "shop-backend"
$("p-name").addEventListener("input", () => {
  $("p-slug").value = $("p-name").value.toLowerCase().trim().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
});

$("product-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  try {
    const product = await api("/products", {
      method: "POST",
      json: { name: $("p-name").value, slug: $("p-slug").value, version: $("p-version").value, on_eu_market: $("p-eu").checked },
    });
    event.target.reset();
    event.target.classList.add("hidden");
    toast(`${product.name} created. Upload its requirements.txt next.`);
    await loadProducts();
    openDrawer(product.id);
  } catch (error) {
    toast(error.message, true);
  }
});

document.addEventListener("click", (event) => {
  const row = event.target.closest("[data-product]");
  if (row) openDrawer(Number(row.dataset.product));
});

// ---------- product drawer ----------

async function openDrawer(id) {
  current = products.find((p) => p.id === id) || (await api(`/products/${id}`));
  $("d-title").textContent = current.name;
  $("d-meta").textContent = `${current.slug} · v${current.version} · ${current.on_eu_market ? "sold in the EU" : "not sold in the EU"}`;
  $("d-status").textContent = "";
  $("drawer").classList.add("open");
  $("drawer").setAttribute("aria-hidden", "false");
  $("backdrop").classList.remove("hidden");
  await loadFindings();
}

function closeDrawer() {
  $("drawer").classList.remove("open");
  $("drawer").setAttribute("aria-hidden", "true");
  $("backdrop").classList.add("hidden");
}
$("d-close").addEventListener("click", closeDrawer);
$("backdrop").addEventListener("click", closeDrawer);
document.addEventListener("keydown", (event) => { if (event.key === "Escape") closeDrawer(); });

async function loadFindings() {
  const [findings, components] = await Promise.all([
    api(`/products/${current.id}/findings`),
    api(`/products/${current.id}/components`),
  ]);
  currentFindings = findings;
  const open = findings.filter((f) => f.status === "open");
  $("d-stats").innerHTML = `
    <div><b>${components.length}</b>components</div>
    <div><b>${open.length}</b>open findings</div>
    <div><b>${open.filter((f) => f.vulnerability.severity === "CRITICAL").length}</b>critical</div>
    <div><b>${open.filter((f) => f.vulnerability.in_kev).length}</b>exploited</div>`;
  renderFindings();
}

function renderFindings() {
  const sev = document.querySelector("#sev-filter .active").dataset.sev;
  const text = $("finding-search").value.trim().toLowerCase();
  const list = currentFindings.filter((f) => {
    const v = f.vulnerability;
    if (sev === "KEV" && !v.in_kev) return false;
    if (!["ALL", "KEV"].includes(sev) && v.severity !== sev) return false;
    const haystack = `${f.component.package_name} ${v.cve_id || ""} ${v.osv_id}`.toLowerCase();
    return !text || haystack.includes(text);
  });
  if (list.length === 0) {
    $("findings").innerHTML = `<div class="empty">${currentFindings.length ? "No findings match this filter." : "No findings yet. Upload a requirements.txt and run a scan."}</div>`;
    return;
  }
  $("findings").innerHTML = list.map((f) => {
    const v = f.vulnerability;
    const status = canEdit()
      ? `<select data-finding="${f.id}" aria-label="Status">${["open", "fixed", "not_affected"].map((s) =>
          `<option value="${s}" ${s === f.status ? "selected" : ""}>${s.replace("_", " ")}</option>`).join("")}</select>`
      : `<span class="tag">${esc(f.status)}</span>`;
    return `
      <div class="finding">
        <div class="title"><i class="sev sev-${esc(v.severity)}"></i>${esc(f.component.package_name)} ${esc(f.component.version)}
          <span class="mono muted"> ${esc(v.cve_id || v.osv_id)}</span></div>
        <div class="right">
          ${v.in_kev ? '<span class="tag hot">exploited</span>' : ""}
          <span class="tag">${esc(v.severity)}${v.cvss_score ? " " + v.cvss_score : ""}</span>
          ${status}
        </div>
        <div class="sub">${esc(v.summary)}${v.fixed_version ? ` · fixed in <b>${esc(v.fixed_version)}</b>` : ""}</div>
      </div>`;
  }).join("");
}

$("sev-filter").addEventListener("click", (event) => {
  const chip = event.target.closest(".chip");
  if (!chip) return;
  document.querySelectorAll("#sev-filter .chip").forEach((c) => c.classList.toggle("active", c === chip));
  renderFindings();
});
$("finding-search").addEventListener("input", renderFindings);

$("findings").addEventListener("change", async (event) => {
  const select = event.target.closest("select[data-finding]");
  if (!select) return;
  try {
    await api(`/findings/${select.dataset.finding}`, { method: "PATCH", json: { status: select.value } });
    const f = currentFindings.find((x) => String(x.id) === select.dataset.finding);
    if (f) f.status = select.value;
    toast("Finding updated.");
  } catch (error) {
    toast(error.message, true);
  }
});

// SBOM upload: click to choose a file, or drag and drop it
async function uploadSbom(file) {
  if (!file) return;
  const form = new FormData();
  form.append("file", file);
  $("d-status").textContent = `Uploading ${file.name}...`;
  try {
    const r = await api(`/products/${current.id}/sbom`, { method: "POST", body: form });
    $("d-status").textContent = `Saved ${r.components_saved} components` +
      (r.skipped_lines.length ? ` (skipped ${r.skipped_lines.length} unpinned lines)` : "") + ". Now run a scan.";
    loadFindings();
  } catch (error) {
    $("d-status").textContent = error.message;
  }
}
$("sbom-file").addEventListener("change", (event) => { uploadSbom(event.target.files[0]); event.target.value = ""; });
const zone = $("dropzone");
["dragenter", "dragover"].forEach((type) => zone.addEventListener(type, (e) => { e.preventDefault(); zone.classList.add("over"); }));
["dragleave", "drop"].forEach((type) => zone.addEventListener(type, (e) => { e.preventDefault(); zone.classList.remove("over"); }));
zone.addEventListener("drop", (e) => uploadSbom(e.dataTransfer.files[0]));

$("scan-btn").addEventListener("click", async () => {
  const button = $("scan-btn");
  button.disabled = true;
  button.textContent = "Scanning... (up to a minute)";
  try {
    const r = await api(`/products/${current.id}/scan`, { method: "POST" });
    $("d-status").textContent = `${r.findings_total} findings, ${r.new_findings} new. Actively exploited: ${r.kev_cve_ids.join(", ") || "none"}.`;
    if (r.incidents_opened) toast(`${r.incidents_opened} CRA incident opened. The 24 hour clock is running.`, true);
    await loadFindings();
  } catch (error) {
    $("d-status").textContent = error.message;
  }
  button.disabled = false;
  button.textContent = "Scan against OSV.dev and CISA KEV";
});

// ---------- agent ----------

// Small markdown: **bold**, `code` and "- " / "* " / "1. " lists (enough for the agent's answers)
function renderMarkdown(text) {
  const inline = (s) => s.replace(/\*\*(.+?)\*\*/g, "<b>$1</b>").replace(/`([^`]+)`/g, '<span class="mono">$1</span>');
  let html = "";
  let list = null;
  for (const line of esc(text).split("\n")) {
    const item = line.match(/^\s*(?:[-*]|\d+\.)\s+(.*)/);
    if (item && !list) { html += "<ul>"; list = true; }
    if (!item && list) { html += "</ul>"; list = null; }
    if (item) html += `<li>${inline(item[1])}</li>`;
    else if (line.trim()) html += `<p>${inline(line)}</p>`;
  }
  return html + (list ? "</ul>" : "");
}

function addMessage(role, text, tools) {
  $("chat-empty").classList.add("hidden");
  const div = document.createElement("div");
  div.className = "msg " + role;
  if (role === "user") {
    div.textContent = text;
  } else {
    div.innerHTML = renderMarkdown(text) +
      (tools && tools.length ? `<div class="trace">${tools.map((t) => `<span>${esc(t)}()</span>`).join("")}</div>` : "") +
      '<div class="msg-tools"><button type="button" data-copy>Copy</button></div>';
    div.querySelector("[data-copy]").addEventListener("click", () => {
      navigator.clipboard.writeText(text).then(() => toast("Answer copied."));
    });
  }
  $("chat-log").appendChild(div);
  div.scrollIntoView({ behavior: "smooth", block: "end" });
  return div;
}

async function sendMessage(message) {
  message = message.trim();
  if (!message) return;
  addMessage("user", message);
  const thinking = document.createElement("div");
  thinking.className = "msg bot";
  thinking.innerHTML = '<span class="typing"><i></i><i></i><i></i></span>';
  $("chat-log").appendChild(thinking);
  const button = $("chat-form").querySelector("button");
  button.disabled = true;
  try {
    // The server keeps the conversation; we only send its id back
    const data = await api("/chat", { method: "POST", json: { message, conversation_id: conversationId } });
    conversationId = data.conversation_id;
    thinking.remove();
    addMessage("bot", data.answer, data.tools_used);
  } catch (error) {
    thinking.remove();
    addMessage("bot", "Sorry, that failed: " + error.message);
  }
  button.disabled = false;
}

function askAgent(question) {
  showPage("agent");
  sendMessage(question);
}

$("chat-form").addEventListener("submit", (event) => {
  event.preventDefault();
  const text = $("chat-input").value;
  $("chat-input").value = "";
  sendMessage(text);
});
// Enter sends, Shift+Enter makes a new line
$("chat-input").addEventListener("keydown", (event) => {
  if (event.key === "Enter" && !event.shiftKey) {
    event.preventDefault();
    $("chat-form").requestSubmit();
  }
});
$("chat-empty").addEventListener("click", (event) => {
  const chip = event.target.closest(".chip");
  if (chip) sendMessage(chip.textContent);
});
$("new-chat").addEventListener("click", () => {
  conversationId = null;
  $("chat-log").querySelectorAll(".msg").forEach((m) => m.remove());
  $("chat-empty").classList.remove("hidden");
});

// ---------- start ----------
renderSwatches();
if (token) start().catch(logout);
