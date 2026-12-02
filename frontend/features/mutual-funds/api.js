import { apiFetch } from "@/lib/api-client";

const base = (ws) => `/api/v1/workspaces/${ws}/mutual-funds`;

export const fetchFolios = (ws, params = {}) => {
  const q = new URLSearchParams(Object.entries(params).filter(([, v]) => v)).toString();
  return apiFetch(q ? `${base(ws)}?${q}` : base(ws));
};
export const fetchFolio = (ws, id) => apiFetch(`${base(ws)}/${id}`);
export const createFolio = (ws, body) =>
  apiFetch(base(ws), { method: "POST", body: JSON.stringify(body) });
export const updateFolio = (ws, id, body) =>
  apiFetch(`${base(ws)}/${id}`, { method: "PATCH", body: JSON.stringify(body) });
export const closeFolio = (ws, id) =>
  apiFetch(`${base(ws)}/${id}/close`, { method: "POST" });

export const fetchTransactions = (ws, id) => apiFetch(`${base(ws)}/${id}/transactions`);
export const recordTransaction = (ws, id, body) =>
  apiFetch(`${base(ws)}/${id}/transactions`, { method: "POST", body: JSON.stringify(body) });
export const reverseTransaction = (ws, id, tid) =>
  apiFetch(`${base(ws)}/${id}/transactions/${tid}/reverse`, { method: "POST" });

export const fetchNavHistory = (ws, id) => apiFetch(`${base(ws)}/${id}/nav`);
export const addNav = (ws, id, body) =>
  apiFetch(`${base(ws)}/${id}/nav`, { method: "POST", body: JSON.stringify(body) });

export const fetchSips = (ws, id) => apiFetch(`${base(ws)}/${id}/sips`);
export const createSip = (ws, id, body) =>
  apiFetch(`${base(ws)}/${id}/sips`, { method: "POST", body: JSON.stringify(body) });
export const updateSip = (ws, id, sid, body) =>
  apiFetch(`${base(ws)}/${id}/sips/${sid}`, { method: "PATCH", body: JSON.stringify(body) });
