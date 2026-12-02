"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  closeInvestment, createInvestment, fetchInvestment,
  fetchInvestments, fetchSummary, updateInvestment,
} from "@/features/investments/api";

export function useInvestments(ws, params) {
  return useQuery({
    queryKey: ["investments", ws, params],
    queryFn: () => fetchInvestments(ws, params),
    enabled: !!ws,
  });
}

export function useInvestment(ws, id) {
  return useQuery({
    queryKey: ["investments", ws, id],
    queryFn: () => fetchInvestment(ws, id),
    enabled: !!ws && !!id,
  });
}

export function useInvestmentSummary(ws) {
  return useQuery({
    queryKey: ["investments", ws, "summary"],
    queryFn: () => fetchSummary(ws),
    enabled: !!ws,
  });
}

function useInvalidatingInvestments(ws, fn) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: fn,
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["investments", ws] });
      qc.invalidateQueries({ queryKey: ["net-worth", ws] });
    },
  });
}

export function useCreateInvestment(ws) {
  return useInvalidatingInvestments(ws, (body) => createInvestment(ws, body));
}
export function useUpdateInvestment(ws, id) {
  return useInvalidatingInvestments(ws, (body) => updateInvestment(ws, id, body));
}
export function useCloseInvestment(ws, id) {
  return useInvalidatingInvestments(ws, () => closeInvestment(ws, id));
}
