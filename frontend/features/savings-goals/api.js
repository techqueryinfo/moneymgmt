import { apiFetch } from "@/lib/api-client";

const base = (ws) => `/api/v1/workspaces/${ws}/savings-goals`;

export const fetchGoals = (ws, status) =>
  apiFetch(status ? `${base(ws)}?status=${status}` : base(ws));
export const fetchGoal = (ws, id) => apiFetch(`${base(ws)}/${id}`);
export const createGoal = (ws, body) =>
  apiFetch(base(ws), { method: "POST", body: JSON.stringify(body) });
export const updateGoal = (ws, id, body) =>
  apiFetch(`${base(ws)}/${id}`, { method: "PATCH", body: JSON.stringify(body) });
export const completeGoal = (ws, id) =>
  apiFetch(`${base(ws)}/${id}/complete`, { method: "POST" });

export const fetchContributions = (ws, id) => apiFetch(`${base(ws)}/${id}/contributions`);
export const recordContribution = (ws, id, body) =>
  apiFetch(`${base(ws)}/${id}/contributions`, { method: "POST", body: JSON.stringify(body) });
export const reverseContribution = (ws, id, cid) =>
  apiFetch(`${base(ws)}/${id}/contributions/${cid}/reverse`, { method: "POST" });
