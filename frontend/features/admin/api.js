import { apiFetch } from "@/lib/api-client";

export const fetchAdminStats = () => apiFetch("/api/v1/admin/stats");

export const fetchAdminUsers = (params = {}) => {
  const q = new URLSearchParams();
  if (params.search) q.set("search", params.search);
  if (params.limit)  q.set("limit",  params.limit);
  if (params.offset) q.set("offset", params.offset);
  return apiFetch(`/api/v1/admin/users?${q}`);
};

export const fetchAdminWorkspaces = (params = {}) => {
  const q = new URLSearchParams();
  if (params.search) q.set("search", params.search);
  if (params.limit)  q.set("limit",  params.limit);
  if (params.offset) q.set("offset", params.offset);
  return apiFetch(`/api/v1/admin/workspaces?${q}`);
};

export const activateUser   = (id) => apiFetch(`/api/v1/admin/users/${id}/activate`,   { method: "PATCH" });
export const deactivateUser = (id) => apiFetch(`/api/v1/admin/users/${id}/deactivate`, { method: "PATCH" });
export const makeAdmin      = (id) => apiFetch(`/api/v1/admin/users/${id}/make-admin`, { method: "PATCH" });
export const removeAdmin    = (id) => apiFetch(`/api/v1/admin/users/${id}/remove-admin`, { method: "PATCH" });

export const resetUserPassword = (id, newPassword) =>
  apiFetch(`/api/v1/admin/users/${id}/reset-password`, {
    method: "POST",
    body: JSON.stringify({ new_password: newPassword }),
  });
