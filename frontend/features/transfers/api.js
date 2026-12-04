import { apiFetch } from "@/lib/api-client";

const base = (ws) => `/api/v1/workspaces/${ws}/transfers`;

export const fetchTransfers = (ws) => apiFetch(base(ws));
export const createTransfer = (ws, body) =>
  apiFetch(base(ws), { method: "POST", body: JSON.stringify(body) });
export const reverseTransfer = (ws, id) =>
  apiFetch(`${base(ws)}/${id}/reverse`, { method: "POST" });
