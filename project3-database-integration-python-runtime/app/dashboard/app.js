const SNAPSHOT_KEY = "netpulse.v3.snapshot";

function loadSnapshot() {
  try {
    return JSON.parse(localStorage.getItem(SNAPSHOT_KEY));
  } catch {
    return null;
  }
}

const state = {
  devices: [],
  alerts: [],
  summary: null,
  probes: {},
  labRuns: [],
  filter: "all",
  apiUp: null,
  snapshot: loadSnapshot(),
  verifyReason: loadSnapshot() ? "page reload" : null,
  verdict: null,
};

const $ = (id) => document.getElementById(id);

class ApiError extends Error {
  constructor(status, message) {
    super(message);
    this.status = status;
  }
}

function describeError(body, status) {
  const detail = body && body.detail;
  if (Array.isArray(detail)) {
    return detail.map((d) => `${d.loc[d.loc.length - 1]}: ${d.msg}`).join(" · ");
  }
  return typeof detail === "string" ? detail : `Request failed (HTTP ${status})`;
}

async function request(path, options = {}) {
  const res = await fetch(path, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  const body = await res.json().catch(() => null);
  if (!res.ok) throw new ApiError(res.status, describeError(body, res.status));
  return body;
}

function el(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

let toastTimer;
function toast(message, kind = "info") {
  const node = $("toast");
  node.textContent = message;
  node.dataset.kind = kind;
  node.classList.add("is-visible");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => node.classList.remove("is-visible"), 3200);
}

function renderStats() {
  const summary = state.summary || { total_devices: 0, online_count: 0, offline_count: 0, device_types: [] };
  $("stat-total").textContent = summary.total_devices;
  $("stat-online").textContent = summary.online_count;
  $("stat-offline").textContent = summary.offline_count;
  $("stat-alerts").textContent = state.alerts.length;

  const types = $("stat-types");
  if (summary.device_types.length === 0) {
    types.textContent = "—";
  } else {
    types.replaceChildren(...summary.device_types.map((t) => el("span", "type-tag", t)));
  }
}

function renderDevices() {
  const list = $("device-list");
  const visible = state.devices.filter((d) => state.filter === "all" || d.device_type === state.filter);
  list.replaceChildren(
    ...visible.map((device) => {
      const item = el("li", "device");
      item.dataset.status = device.status;

      const main = el("div", "device-main");
      main.append(el("strong", null, device.name), el("span", "device-id", device.device_id));
      const probe = state.probes[device.device_id];
      if (probe) {
        const badge = el("span", "probe-badge", `${probe.reachable ? "reachable" : "unreachable"} · ${probe.ms}ms · simulated`);
        main.append(badge);
      }

      const probeBtn = el("button", "probe-btn", "probe");
      probeBtn.type = "button";
      probeBtn.addEventListener("click", () => probeDevice(device.device_id, probeBtn));

      const next = device.status === "online" ? "offline" : "online";
      const toggle = el("button", "toggle", `set ${next}`);
      toggle.type = "button";
      toggle.addEventListener("click", () => changeStatus(device.device_id, next, toggle));

      item.append(
        el("span", "led"),
        el("span", "device-type", device.device_type),
        main,
        el("code", "device-ip", device.ip_address),
        probeBtn,
        toggle,
      );
      return item;
    }),
  );
  $("rack-empty").hidden = visible.length > 0;
}

function renderAlerts() {
  const list = $("alert-list");
  const newestFirst = [...state.alerts].reverse();
  list.replaceChildren(
    ...newestFirst.map((alert) => {
      const item = el("li");
      const time = new Date(alert.timestamp).toISOString().replace("T", " ").slice(0, 19);
      item.append(
        el("span", "alert-time", `${time}Z`),
        el("span", "alert-device", alert.device_id),
        el("span", "alert-msg", alert.message),
      );
      return item;
    }),
  );
  $("alerts-empty").hidden = state.alerts.length > 0;
}

function renderLab() {
  const slowest = Math.max(1, ...state.labRuns.map((r) => r.ms));
  $("lab-runs").replaceChildren(
    ...state.labRuns.map((run) => {
      const item = el("li", `lab-run lab-${run.mode}`);
      const bar = el("span", "lab-bar");
      bar.style.width = `${Math.max(4, (run.ms / slowest) * 100)}%`;
      const track = el("span", "lab-track");
      track.append(bar);
      item.append(
        el("span", "lab-mode", run.mode),
        track,
        el("span", "lab-ms", `${run.ms}ms`),
        el("span", "lab-meta", `${run.count} probe${run.count === 1 ? "" : "s"}`),
      );
      return item;
    }),
  );
  $("lab-empty").hidden = state.labRuns.length > 0;
}

function renderPersistence() {
  const snap = state.snapshot;
  $("persist-snapshot").textContent = snap
    ? `${snap.deviceIds.length} devices · ${snap.alertCount} alerts · ${snap.at.slice(11, 19)} UTC`
    : "—";

  const verdictNode = $("persist-verdict");
  const v = state.verdict;
  if (!v) return;
  verdictNode.dataset.state = v.ok ? "ok" : "fail";
  verdictNode.textContent = v.ok
    ? `✓ ${v.kept}/${v.expected} devices · ${v.alerts}/${v.expectedAlerts} alerts restored (${v.reason})`
    : `✗ only ${v.kept}/${v.expected} devices · ${v.alerts}/${v.expectedAlerts} alerts returned (${v.reason})`;
}

function verifyAgainstSnapshot() {
  const snap = state.snapshot;
  if (!state.verifyReason || !snap) return;
  const ids = new Set(state.devices.map((d) => d.device_id));
  const kept = snap.deviceIds.filter((id) => ids.has(id)).length;
  state.verdict = {
    ok: kept === snap.deviceIds.length && state.alerts.length >= snap.alertCount,
    kept,
    expected: snap.deviceIds.length,
    alerts: state.alerts.length,
    expectedAlerts: snap.alertCount,
    reason: state.verifyReason,
  };
  if (state.verifyReason === "server restart") {
    toast(state.verdict.ok ? "Restart check passed · data loaded from SQLite" : "Restart check failed", state.verdict.ok ? "info" : "error");
  }
  state.verifyReason = null;
}

function saveSnapshot() {
  state.snapshot = {
    deviceIds: state.devices.map((d) => d.device_id),
    alertCount: state.alerts.length,
    at: new Date().toISOString(),
  };
  localStorage.setItem(SNAPSHOT_KEY, JSON.stringify(state.snapshot));
}

function render() {
  renderStats();
  renderDevices();
  renderAlerts();
  renderLab();
  renderPersistence();
}

async function refresh() {
  try {
    const [devices, alerts, summary] = await Promise.all([
      request("/devices"),
      request("/alerts"),
      request("/devices/summary"),
    ]);
    state.devices = devices;
    state.alerts = alerts;
    state.summary = summary;
    verifyAgainstSnapshot();
    saveSnapshot();
    render();
  } catch (err) {
    if (state.apiUp !== false) toast(err.message, "error");
  }
}

function probePath(deviceId) {
  return `/devices/${encodeURIComponent(deviceId)}/probe`;
}

async function probeDevice(deviceId, button) {
  button.disabled = true;
  button.textContent = "probing…";
  const started = performance.now();
  try {
    const result = await request(probePath(deviceId));
    state.probes[deviceId] = { reachable: result.reachable, ms: Math.round(performance.now() - started) };
    renderDevices();
  } catch (err) {
    toast(err.message, "error");
    button.disabled = false;
    button.textContent = "probe";
  }
}

async function runLab(mode, buttons) {
  const ids = state.devices.map((d) => d.device_id);
  if (ids.length === 0) {
    toast("Register at least one device first", "error");
    return;
  }
  buttons.forEach((b) => (b.disabled = true));
  const started = performance.now();
  try {
    if (mode === "sequential") {
      for (const id of ids) await request(probePath(id));
    } else {
      await Promise.all(ids.map((id) => request(probePath(id))));
    }
    const ms = Math.round(performance.now() - started);
    state.labRuns = [{ mode, ms, count: ids.length }, ...state.labRuns].slice(0, 6);
    renderLab();
  } catch (err) {
    toast(err.message, "error");
  } finally {
    buttons.forEach((b) => (b.disabled = false));
  }
}

function setupLab() {
  const buttons = [...document.querySelectorAll(".lab-actions button")];
  buttons.forEach((button) => {
    button.addEventListener("click", () => runLab(button.dataset.mode, buttons));
  });
}

async function checkHealth() {
  const node = $("health");
  let up = false;
  try {
    const body = await request("/health");
    up = body.status === "ok";
    node.dataset.state = up ? "ok" : "down";
    node.lastElementChild.textContent = `api ${body.status}`;
  } catch {
    node.dataset.state = "down";
    node.lastElementChild.textContent = "api unreachable";
  }
  if (state.apiUp === false && up) {
    state.verifyReason = "server restart";
    state.apiUp = up;
    await refresh();
    return;
  }
  state.apiUp = up;
}

async function changeStatus(deviceId, status, button) {
  button.disabled = true;
  const alertsBefore = state.alerts.length;
  try {
    await request(`/devices/${encodeURIComponent(deviceId)}/status`, {
      method: "PATCH",
      body: JSON.stringify({ status }),
    });
    await refresh();
    if (state.alerts.length > alertsBefore) {
      toast(`ALERT · ${deviceId} offline · status + alert committed in one transaction`, "alert");
    } else {
      toast(`${deviceId} → ${status}`);
    }
  } catch (err) {
    toast(err.message, "error");
    button.disabled = false;
  }
}

function setupForm() {
  const form = $("register-form");
  const errorBox = $("form-error");
  const submit = form.querySelector("button[type=submit]");

  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    errorBox.textContent = "";
    form.querySelectorAll("input").forEach((input) => input.removeAttribute("aria-invalid"));

    const payload = Object.fromEntries(new FormData(form));
    payload.device_id = payload.device_id.trim();
    payload.name = payload.name.trim();
    payload.ip_address = payload.ip_address.trim();

    submit.disabled = true;
    try {
      const device = await request("/devices", { method: "POST", body: JSON.stringify(payload) });
      form.reset();
      toast(`${device.device_id} registered`);
      await refresh();
    } catch (err) {
      errorBox.textContent = err.status === 409 ? `${payload.device_id} already exists (409)` : err.message;
      if (err.status === 422) {
        ["device_id", "name", "ip_address"].forEach((field) => {
          if (err.message.includes(field)) form.elements[field].setAttribute("aria-invalid", "true");
        });
      }
    } finally {
      submit.disabled = false;
    }
  });
}

function setupFilters() {
  document.querySelectorAll(".chip").forEach((chip) => {
    chip.addEventListener("click", () => {
      document.querySelectorAll(".chip").forEach((c) => c.classList.remove("is-active"));
      chip.classList.add("is-active");
      state.filter = chip.dataset.filter;
      renderDevices();
    });
  });
}

function tickClock() {
  $("clock").textContent = `${new Date().toISOString().slice(11, 19)} UTC`;
}

setupForm();
setupFilters();
setupLab();
tickClock();
checkHealth();
refresh();
setInterval(tickClock, 1000);
setInterval(() => {
  checkHealth();
  refresh();
}, 5000);
