"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { createExpense, fetchExpenses, payExpense, reverseExpense } from "@/features/expenses/api";

export function useExpenses(ws) {
  return useQuery({ queryKey: ["expenses", ws], queryFn: () => fetchExpenses(ws), enabled: !!ws });
}

function useInvalidating(ws, fn) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: fn,
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["expenses", ws] });
      qc.invalidateQueries({ queryKey: ["accounts", ws] });
    },
  });
}

export function useCreateExpense(ws) {
  return useInvalidating(ws, (body) => createExpense(ws, body));
}
export function usePayExpense(ws) {
  return useInvalidating(ws, ({ id, body }) => payExpense(ws, id, body));
}
export function useReverseExpense(ws) {
  return useInvalidating(ws, (id) => reverseExpense(ws, id));
}
