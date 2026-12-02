import { apiFetch } from "@/lib/api-client";

const base = (ws) => `/api/v1/workspaces/${ws}/insurance`;

export const fetchPolicies = (ws, status) =>
  apiFetch(status ? `${base(ws)}?status=${status}` : base(ws));
export const fetchPolicy = (ws, id) => apiFetch(`${base(ws)}/${id}`);
export const createPolicy = (ws, body) =>
  apiFetch(base(ws), { method: "POST", body: JSON.stringify(body) });
export const updatePolicy = (ws, id, body) =>
  apiFetch(`${base(ws)}/${id}`, { method: "PATCH", body: JSON.stringify(body) });
export const archivePolicy = (ws, id) =>
  apiFetch(`${base(ws)}/${id}/archive`, { method: "POST" });

export const fetchCoverageSummary = (ws) => apiFetch(`${base(ws)}/summary`);

export const fetchPolicyPayments = (ws, id) => apiFetch(`${base(ws)}/${id}/payments`);
export const recordPremium = (ws, id, body) =>
  apiFetch(`${base(ws)}/${id}/payments`, { method: "POST", body: JSON.stringify(body) });
export const reversePremium = (ws, id, pid) =>
  apiFetch(`${base(ws)}/${id}/payments/${pid}/reverse`, { method: "POST" });
