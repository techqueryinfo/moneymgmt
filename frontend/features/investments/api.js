import { apiFetch } from "@/lib/api-client";

const base = (ws) => `/api/v1/workspaces/${ws}/investments`;

export const fetchInvestments = (ws, params = {}) => {
  const q = new URLSearchParams(Object.entries(params).filter(([, v]) => v)).toString();
  return apiFetch(q ? `${base(ws)}?${q}` : base(ws));
};
export const fetchInvestment = (ws, id) => apiFetch(`${base(ws)}/${id}`);
export const fetchSummary = (ws) => apiFetch(`${base(ws)}/summary`);
export const createInvestment = (ws, body) =>
  apiFetch(base(ws), { method: "POST", body: JSON.stringify(body) });
export const updateInvestment = (ws, id, body) =>
  apiFetch(`${base(ws)}/${id}`, { method: "PATCH", body: JSON.stringify(body) });
export const closeInvestment = (ws, id) =>
  apiFetch(`${base(ws)}/${id}/close`, { method: "POST" });
