const API_BASE = import.meta.env.VITE_API_BASE || "http://localhost:8000";

function getToken() {
  return localStorage.getItem("dg_token");
}

async function request(path, options = {}) {
  const token = getToken();
  const headers = {
    ...(options.body instanceof FormData ? {} : { "Content-Type": "application/json" }),
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
    ...(options.headers || {}),
  };
  const res = await fetch(`${API_BASE}${path}`, { ...options, headers });
  if (res.status === 401) {
    localStorage.removeItem("dg_token");
    window.dispatchEvent(new Event("dg-unauthorized"));
    throw new Error("Session expired or unauthorized. Please sign in again.");
  }
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || "API request failed");
  }
  const ct = res.headers.get("content-type") || "";
  if (ct.includes("application/pdf") || ct.includes("text/csv")) {
    return res.blob();
  }
  return res.json();
}

export const enterpriseApi = {
  API_BASE,
  login: (username, password) =>
    request("/api/auth/login", { method: "POST", body: JSON.stringify({ username, password }) }),
  register: (payload) =>
    request("/api/auth/register", { method: "POST", body: JSON.stringify(payload) }),
  me: () => request("/api/auth/me"),
  getUsers: () => request("/api/users"),
  createUser: (payload) => request("/api/users", { method: "POST", body: JSON.stringify(payload) }),
  updateUser: (id, payload) => request(`/api/users/${id}`, { method: "PATCH", body: JSON.stringify(payload) }),
  getMqttStatus: () => request("/api/mqtt/status"),

  getDashboardOverview: (rangeDays = 7, startDate = "", endDate = "") => {
    const params = new URLSearchParams({ range_days: String(rangeDays) });
    if (startDate && endDate) {
      params.set("start_date", startDate);
      params.set("end_date", endDate);
    }
    return request(`/api/dashboard/overview?${params.toString()}`);
  },
  globalSearch: (q) => request(`/api/search?q=${encodeURIComponent(q)}`),
  getLocations: () => request("/api/locations"),
  compareLocations: (ids) => request(`/api/locations/compare?ids=${ids.join(",")}`),

  predictBlockage: (payload) =>
    request("/api/ai/blockage", { method: "POST", body: JSON.stringify(payload) }),
  getBlockageHistory: () => request("/api/ai/blockage/history"),

  predictFlood: (payload) =>
    request("/api/ai/flood-forecast", { method: "POST", body: JSON.stringify(payload) }),
  getFloodHistory: () => request("/api/ai/flood-forecast/history"),
  getMlMetrics: () => request("/api/ai/metrics"),

  analyzeRootCause: (payload) =>
    request("/api/ai/root-cause", { method: "POST", body: JSON.stringify(payload) }),
  getRootCauseHistory: () => request("/api/ai/root-cause/history"),

  getMaintenance: () => request("/api/maintenance"),
  createMaintenance: (payload) =>
    request("/api/maintenance", { method: "POST", body: JSON.stringify(payload) }),
  updateMaintenance: (id, payload) =>
    request(`/api/maintenance/${id}`, { method: "PATCH", body: JSON.stringify(payload) }),

  runSimulation: (payload) =>
    request("/api/simulator/run", { method: "POST", body: JSON.stringify(payload) }),
  getSimulationHistory: () => request("/api/simulator/history"),

  getIncidents: () => request("/api/incidents"),
  createIncident: (payload) =>
    request("/api/incidents", { method: "POST", body: JSON.stringify(payload) }),
  updateIncident: (id, payload) =>
    request(`/api/incidents/${id}`, { method: "PATCH", body: JSON.stringify(payload) }),

  getSensors: () => request("/api/sensors"),
  getWeather: () => request("/api/weather"),
  getNotifications: () => request("/api/notifications"),
  markNotificationRead: (id) => request(`/api/notifications/${id}/read`, { method: "PATCH" }),

  queryAssistant: (question) =>
    request("/api/assistant/query", { method: "POST", body: JSON.stringify({ question }) }),

  uploadCsv: (file) => {
    const fd = new FormData();
    fd.append("file", file);
    return request("/api/data/upload-csv", { method: "POST", body: fd });
  },
  downloadSampleCsv: () => request("/api/data/sample-csv"),
  downloadPdfReport: () => request("/api/reports/pdf"),

  getSettings: () => request("/api/settings"),
  updateSetting: (key, value) =>
    request("/api/settings", { method: "PUT", body: JSON.stringify({ key, value }) }),
};
