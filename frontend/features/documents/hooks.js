"use client";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { archiveDocument, fetchDocuments, uploadDocument } from "./api";

export function useDocuments(ws, params) {
  return useQuery({
    queryKey: ["documents", ws, params],
    queryFn: () => fetchDocuments(ws, params),
    enabled: !!ws,
  });
}

export function useUploadDocument(ws) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ entityType, entityId, file }) => uploadDocument(ws, entityType, entityId, file),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["documents", ws] }),
  });
}

export function useArchiveDocument(ws) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (docId) => archiveDocument(ws, docId),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["documents", ws] }),
  });
}
