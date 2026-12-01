"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { createAccount, fetchAccounts, updateBalance } from "@/features/accounts/api";

export function useAccounts(ws) {
  return useQuery({
    queryKey: ["accounts", ws],
    queryFn: () => fetchAccounts(ws),
    enabled: !!ws,
  });
}

export function useCreateAccount(ws) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (body) => createAccount(ws, body),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["accounts", ws] }),
  });
}

export function useUpdateBalance(ws) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ id, body }) => updateBalance(ws, id, body),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["accounts", ws] }),
  });
}
