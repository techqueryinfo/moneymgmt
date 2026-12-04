import { apiFetch } from "@/lib/api-client";
import { API_BASE_URL } from "@/lib/constants";

const base = (ws) => `/api/v1/workspaces/${ws}/documents`;

export const fetchDocuments = (ws, params = {}) => {
  const q = new URLSearchParams(params).toString();
  return apiFetch(`${base(ws)}${q ? `?${q}` : ""}`);
};

export const uploadDocument = async (ws, entityType, entityId, file) => {
  const params = new URLSearchParams({ entity_type: entityType });
  if (entityId) params.set("entity_id", entityId);
  const formData = new FormData();
  formData.append("file", file);
  const resp = await fetch(`${API_BASE_URL}${base(ws)}?${params}`, {
    method: "POST",
    credentials: "include",
    body: formData,
  });
  if (!resp.ok) {
    const err = await resp.json().catch(() => ({}));
    throw new Error(err?.detail?.message || "Upload failed");
  }
  return resp.json();
};

export const archiveDocument = (ws, docId) =>
  apiFetch(`${base(ws)}/${docId}`, { method: "DELETE" });

export const downloadDocumentUrl = (ws, docId) =>
  `${API_BASE_URL}${base(ws)}/${docId}/download`;
