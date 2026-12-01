import { apiFetch } from "@/lib/api-client";

const base = (ws) => `/api/v1/workspaces/${ws}/accounts`;

export const fetchAccounts = (ws) => apiFetch(base(ws));
export const createAccount = (ws, body) =>
  apiFetch(base(ws), { method: "POST", body: JSON.stringify(body) });
export const updateBalance = (ws, id, body) =>
  apiFetch(`${base(ws)}/${id}/balance`, { method: "POST", body: JSON.stringify(body) });
