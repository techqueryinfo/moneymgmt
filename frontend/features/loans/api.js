import { apiFetch } from "@/lib/api-client";

const base = (ws) => `/api/v1/workspaces/${ws}/loans`;

export const fetchLoans = (ws, status) =>
  apiFetch(status ? `${base(ws)}?status=${status}` : base(ws));
export const fetchLoan = (ws, id) => apiFetch(`${base(ws)}/${id}`);
export const createLoan = (ws, body) =>
  apiFetch(base(ws), { method: "POST", body: JSON.stringify(body) });
export const updateLoan = (ws, id, body) =>
  apiFetch(`${base(ws)}/${id}`, { method: "PATCH", body: JSON.stringify(body) });
export const closeLoan = (ws, id) =>
  apiFetch(`${base(ws)}/${id}/close`, { method: "POST" });

export const fetchSchedule = (ws, id) => apiFetch(`${base(ws)}/${id}/schedule`);

export const fetchPayments = (ws, id) => apiFetch(`${base(ws)}/${id}/payments`);
export const recordPayment = (ws, id, body) =>
  apiFetch(`${base(ws)}/${id}/payments`, { method: "POST", body: JSON.stringify(body) });
export const reversePayment = (ws, id, pid) =>
  apiFetch(`${base(ws)}/${id}/payments/${pid}/reverse`, { method: "POST" });

export const fetchPrepayments = (ws, id) => apiFetch(`${base(ws)}/${id}/prepayments`);
export const recordPrepayment = (ws, id, body) =>
  apiFetch(`${base(ws)}/${id}/prepayments`, { method: "POST", body: JSON.stringify(body) });
export const reversePrepayment = (ws, id, pid) =>
  apiFetch(`${base(ws)}/${id}/prepayments/${pid}/reverse`, { method: "POST" });

export const fetchRateChanges = (ws, id) => apiFetch(`${base(ws)}/${id}/rate-changes`);
export const recordRateChange = (ws, id, body) =>
  apiFetch(`${base(ws)}/${id}/rate-changes`, { method: "POST", body: JSON.stringify(body) });

export const fetchBalanceOverrides = (ws, id) => apiFetch(`${base(ws)}/${id}/balance-overrides`);
export const recordBalanceOverride = (ws, id, body) =>
  apiFetch(`${base(ws)}/${id}/balance-overrides`, { method: "POST", body: JSON.stringify(body) });
