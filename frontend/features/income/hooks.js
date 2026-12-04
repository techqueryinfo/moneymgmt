"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { createIncome, fetchIncome, receiveIncome, reverseIncome } from "@/features/income/api";

export function useIncome(ws) {
  return useQuery({ queryKey: ["income", ws], queryFn: () => fetchIncome(ws), enabled: !!ws });
}

function useInvalidating(ws, fn) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: fn,
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["income", ws] });
      qc.invalidateQueries({ queryKey: ["accounts", ws] });
    },
  });
}

export function useCreateIncome(ws) {
  return useInvalidating(ws, (body) => createIncome(ws, body));
}
export function useReceiveIncome(ws) {
  return useInvalidating(ws, ({ id, body }) => receiveIncome(ws, id, body));
}
export function useReverseIncome(ws) {
  return useInvalidating(ws, (id) => reverseIncome(ws, id));
}
