import { appState } from "./state.js";

function formatSavedAt(timestamp) {
  return new Intl.DateTimeFormat("en-KE", {
    dateStyle: "medium",
    timeStyle: "short"
  }).format(timestamp);
}

export function setSyncStatus(status, savedAt = null) {
  if (savedAt) appState.lastSavedAt = savedAt;

  const statusElement = document.getElementById("sync-status");
  if (!statusElement) return;

  const messages = {
    connected: ["Connected", appState.lastSavedAt
      ? `Last saved ${formatSavedAt(appState.lastSavedAt)}`
      : "No changes saved this session"],
    saving: ["Saving", "Updating the school database…"],
    saved: ["Saved", `Last saved ${formatSavedAt(appState.lastSavedAt)}`],
    failed: ["Save failed", appState.lastSavedAt
      ? `Last successful save ${formatSavedAt(appState.lastSavedAt)}`
      : "No successful saves this session"]
  };
  const [label, detail] = messages[status];
  statusElement.dataset.state = status;
  document.getElementById("sync-status-label").textContent = label;
  document.getElementById("sync-status-detail").textContent = detail;
}

export async function apiRequest(path, options = {}) {
  const method = (options.method || "GET").toUpperCase();
  const tracksSave = ["POST", "PUT", "PATCH", "DELETE"].includes(method)
    && !path.startsWith("/api/auth/")
    && !path.endsWith("/send-results");
  if (tracksSave) setSyncStatus("saving");

  const headers = { Accept: "application/json" };
  if (options.body !== undefined) headers["Content-Type"] = "application/json";
  if (appState.accessToken) headers.Authorization = `Bearer ${appState.accessToken}`;
  let response;
  try {
    response = await fetch(path, {
      method,
      headers,
      body: options.body === undefined ? undefined : JSON.stringify(options.body)
    });
  } catch {
    if (tracksSave) setSyncStatus("failed");
    throw new Error("Cannot reach the school server. Start it with `python -m web.api_server` and open this page from http://127.0.0.1:8000.");
  }
  let result;
  try {
    result = await response.json();
  } catch {
    if (tracksSave) setSyncStatus("failed");
    throw new Error("The school server returned an invalid response.");
  }
  if (!response.ok) {
    if (tracksSave) setSyncStatus("failed");
    if (response.status === 401 && path !== "/api/auth/login") {
      appState.accessToken = null;
      appState.currentUser = null;
      document.getElementById("app").hidden = true;
      document.getElementById("login-screen").hidden = false;
      document.getElementById("login-error").textContent = "Your session expired. Please sign in again.";
    }
    throw new Error(result.error || "The request could not be completed.");
  }
  if (tracksSave) setSyncStatus("saved", new Date());
  return result;
}
