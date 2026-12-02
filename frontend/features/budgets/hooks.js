"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { archiveBudget, createBudget, fetchBudgets } from "@/features/budgets/api";

export function useBudgets(ws) {
  return useQuery({ queryKey: ["budgets", ws], queryFn: () => fetchBudgets(ws), enabled: !!ws });
}

function useInvalidating(ws, fn) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: fn,
    onSuccess: () => qc.invalidateQueries({ queryKey: ["budgets", ws] }),
  });
}

export function useCreateBudget(ws) {
  return useInvalidating(ws, (body) => createBudget(ws, body));
}
export function useArchiveBudget(ws) {
  return useInvalidating(ws, (id) => archiveBudget(ws, id));
}
