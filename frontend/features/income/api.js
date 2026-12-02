import { apiFetch } from "@/lib/api-client";

const base = (ws) => `/api/v1/workspaces/${ws}/income`;

export const fetchIncome = (ws) => apiFetch(base(ws));
export const createIncome = (ws, body) =>
  apiFetch(base(ws), { method: "POST", body: JSON.stringify(body) });
export const receiveIncome = (ws, id, body) =>
  apiFetch(`${base(ws)}/${id}/receive`, { method: "POST", body: JSON.stringify(body) });
export const reverseIncome = (ws, id) =>
  apiFetch(`${base(ws)}/${id}/reverse`, { method: "POST" });
