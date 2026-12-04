import { apiFetch } from "@/lib/api-client";

const base = (ws) => `/api/v1/workspaces/${ws}/notifications`;

export const fetchAlerts = (ws) => apiFetch(base(ws));
export const dismissAlert = (ws, alertKey) =>
  apiFetch(`${base(ws)}/dismiss`, { method: "POST", body: JSON.stringify({ alert_key: alertKey }) });
