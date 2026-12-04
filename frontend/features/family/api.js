import { apiFetch } from "@/lib/api-client";

const base = (ws) => `/api/v1/workspaces/${ws}/family-members`;

export const fetchMembers = (ws) => apiFetch(base(ws));
export const fetchMemberSummary = (ws, memberId) =>
  apiFetch(`${base(ws)}/${memberId}/summary`);
export const createMember = (ws, body) =>
  apiFetch(base(ws), { method: "POST", body: JSON.stringify(body) });
export const archiveMember = (ws, id) =>
  apiFetch(`${base(ws)}/${id}/archive`, { method: "POST" });
