const state = { devices: [], alerts: [], filter: "all" };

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
  const online = state.devices.filter((d) => d.status === "online").length;
  $("stat-total").textContent = state.devices.length;
  $("stat-online").textContent = online;
  $("stat-offline").textContent = state.devices.length - online;
  $("stat-alerts").textContent = state.alerts.length;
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

      const next = device.status === "online" ? "offline" : "online";
      const toggle = el("button", "toggle", `set ${next}`);
      toggle.type = "button";
      toggle.addEventListener("click", () => changeStatus(device.device_id, next, toggle));

      item.append(
        el("span", "led"),
        el("span", "device-type", device.device_type),
        main,
        el("code", "device-ip", device.ip_address),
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

function render() {
  renderStats();
  renderDevices();
  renderAlerts();
}

async function refresh() {
  try {
    const [devices, alerts] = await Promise.all([request("/devices"), request("/alerts")]);
    state.devices = devices;
    state.alerts = alerts;
    render();
  } catch (err) {
    toast(err.message, "error");
  }
}

async function checkHealth() {
  const node = $("health");
  try {
    const body = await request("/health");
    node.dataset.state = body.status === "ok" ? "ok" : "down";
    node.lastElementChild.textContent = `api ${body.status}`;
  } catch {
    node.dataset.state = "down";
    node.lastElementChild.textContent = "api unreachable";
  }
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
      toast(`ALERT · ${deviceId} went offline`, "alert");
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
tickClock();
checkHealth();
refresh();
setInterval(tickClock, 1000);
setInterval(() => {
  checkHealth();
  refresh();
}, 5000);
