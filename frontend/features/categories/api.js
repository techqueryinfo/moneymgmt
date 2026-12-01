import { apiFetch } from "@/lib/api-client";

const base = (ws) => `/api/v1/workspaces/${ws}/categories`;

export const fetchCategories = (ws) => apiFetch(base(ws));
export const createCategory = (ws, body) =>
  apiFetch(base(ws), { method: "POST", body: JSON.stringify(body) });
export const archiveCategory = (ws, id) =>
  apiFetch(`${base(ws)}/${id}/archive`, { method: "POST" });
