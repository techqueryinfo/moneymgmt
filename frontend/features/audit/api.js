import { apiFetch } from "@/lib/api-client";

export const fetchAuditLog = (ws, params = {}) => {
  const q = new URLSearchParams(params).toString();
  return apiFetch(`/api/v1/workspaces/${ws}/audit-log${q ? `?${q}` : ""}`);
};
