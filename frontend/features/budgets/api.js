import { apiFetch } from "@/lib/api-client";

const base = (ws) => `/api/v1/workspaces/${ws}/budgets`;

export const fetchBudgets = (ws) => apiFetch(base(ws));
export const createBudget = (ws, body) =>
  apiFetch(base(ws), { method: "POST", body: JSON.stringify(body) });
export const archiveBudget = (ws, id) =>
  apiFetch(`${base(ws)}/${id}/archive`, { method: "POST" });
