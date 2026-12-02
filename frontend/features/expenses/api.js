import { apiFetch } from "@/lib/api-client";

const base = (ws) => `/api/v1/workspaces/${ws}/expenses`;

export const fetchExpenses = (ws) => apiFetch(base(ws));
export const createExpense = (ws, body) =>
  apiFetch(base(ws), { method: "POST", body: JSON.stringify(body) });
export const payExpense = (ws, id, body) =>
  apiFetch(`${base(ws)}/${id}/pay`, { method: "POST", body: JSON.stringify(body) });
export const reverseExpense = (ws, id) =>
  apiFetch(`${base(ws)}/${id}/reverse`, { method: "POST" });
