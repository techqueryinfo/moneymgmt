import { API_BASE_URL } from "@/lib/constants";

async function raw(path, options = {}) {
  return fetch(`${API_BASE_URL}${path}`, {
    credentials: "include",
    headers: { "Content-Type": "application/json", ...(options.headers || {}) },
    ...options,
  });
}

export async function apiFetch(path, options = {}) {
  let resp = await raw(path, options);

  if (resp.status === 401 && !path.includes("/auth/")) {
    const refresh = await raw("/api/v1/auth/refresh", { method: "POST" });
    if (refresh.ok) {
      resp = await raw(path, options);
    }
  }

  if (!resp.ok) {
    let detail = { code: "error", message: "Request failed" };
    try {
      detail = (await resp.json()).detail || detail;
    } catch (_) {}
    const err = new Error(detail.message);
    err.detail = detail;
    err.status = resp.status;
    throw err;
  }

  if (resp.status === 204) return null;
  return resp.json();
}
