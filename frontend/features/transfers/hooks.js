"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { createTransfer, fetchTransfers, reverseTransfer } from "@/features/transfers/api";

export function useTransfers(ws) {
  return useQuery({ queryKey: ["transfers", ws], queryFn: () => fetchTransfers(ws), enabled: !!ws });
}

function useInvalidating(ws, fn) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: fn,
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["transfers", ws] });
      qc.invalidateQueries({ queryKey: ["accounts", ws] });
    },
  });
}

export function useCreateTransfer(ws) {
  return useInvalidating(ws, (body) => createTransfer(ws, body));
}
export function useReverseTransfer(ws) {
  return useInvalidating(ws, (id) => reverseTransfer(ws, id));
}
