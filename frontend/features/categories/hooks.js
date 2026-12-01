"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { archiveCategory, createCategory, fetchCategories } from "@/features/categories/api";

export function useCategories(ws) {
  return useQuery({
    queryKey: ["categories", ws],
    queryFn: () => fetchCategories(ws),
    enabled: !!ws,
  });
}

export function useCreateCategory(ws) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (body) => createCategory(ws, body),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["categories", ws] }),
  });
}

export function useArchiveCategory(ws) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (id) => archiveCategory(ws, id),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["categories", ws] }),
  });
}
