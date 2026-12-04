"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  archivePolicy,
  createPolicy,
  fetchCoverageSummary,
  fetchPolicies,
  fetchPolicy,
  fetchPolicyPayments,
  recordPremium,
  reversePremium,
  updatePolicy,
} from "@/features/insurance/api";

export function usePolicies(ws, status) {
  return useQuery({
    queryKey: ["insurance", ws, status],
    queryFn: () => fetchPolicies(ws, status),
    enabled: !!ws,
  });
}

export function usePolicy(ws, id) {
  return useQuery({
    queryKey: ["insurance", ws, id],
    queryFn: () => fetchPolicy(ws, id),
    enabled: !!ws && !!id,
  });
}

export function useCoverageSummary(ws) {
  return useQuery({
    queryKey: ["insurance", ws, "summary"],
    queryFn: () => fetchCoverageSummary(ws),
    enabled: !!ws,
  });
}

function useInvalidatingInsurance(ws, fn) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: fn,
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["insurance", ws] });
      qc.invalidateQueries({ queryKey: ["accounts", ws] });
    },
  });
}

export function useCreatePolicy(ws) {
  return useInvalidatingInsurance(ws, (body) => createPolicy(ws, body));
}

export function useUpdatePolicy(ws, id) {
  return useInvalidatingInsurance(ws, (body) => updatePolicy(ws, id, body));
}

export function useArchivePolicy(ws, id) {
  return useInvalidatingInsurance(ws, () => archivePolicy(ws, id));
}

export function usePolicyPayments(ws, id) {
  return useQuery({
    queryKey: ["insurance", ws, id, "payments"],
    queryFn: () => fetchPolicyPayments(ws, id),
    enabled: !!ws && !!id,
  });
}

export function useRecordPremium(ws, id) {
  return useInvalidatingInsurance(ws, (body) => recordPremium(ws, id, body));
}

export function useReversePremium(ws, id) {
  return useInvalidatingInsurance(ws, (pid) => reversePremium(ws, id, pid));
}
