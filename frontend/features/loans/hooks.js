"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  closeLoan,
  createLoan,
  fetchBalanceOverrides,
  fetchLoan,
  fetchLoans,
  fetchPayments,
  fetchPrepayments,
  fetchRateChanges,
  fetchSchedule,
  recordBalanceOverride,
  recordPayment,
  recordPrepayment,
  recordRateChange,
  reversePayment,
  reversePrepayment,
  updateLoan,
} from "@/features/loans/api";

export function useLoans(ws, status) {
  return useQuery({
    queryKey: ["loans", ws, status],
    queryFn: () => fetchLoans(ws, status),
    enabled: !!ws,
  });
}

export function useLoan(ws, id) {
  return useQuery({
    queryKey: ["loans", ws, id],
    queryFn: () => fetchLoan(ws, id),
    enabled: !!ws && !!id,
  });
}

function useInvalidatingLoan(ws, id, fn) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: fn,
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["loans", ws] });
      qc.invalidateQueries({ queryKey: ["accounts", ws] });
    },
  });
}

export function useCreateLoan(ws) {
  return useInvalidatingLoan(ws, null, (body) => createLoan(ws, body));
}

export function useUpdateLoan(ws, id) {
  return useInvalidatingLoan(ws, id, (body) => updateLoan(ws, id, body));
}

export function useCloseLoan(ws, id) {
  return useInvalidatingLoan(ws, id, () => closeLoan(ws, id));
}

export function useLoanSchedule(ws, id) {
  return useQuery({
    queryKey: ["loans", ws, id, "schedule"],
    queryFn: () => fetchSchedule(ws, id),
    enabled: !!ws && !!id,
  });
}

export function useLoanPayments(ws, id) {
  return useQuery({
    queryKey: ["loans", ws, id, "payments"],
    queryFn: () => fetchPayments(ws, id),
    enabled: !!ws && !!id,
  });
}

export function useRecordPayment(ws, id) {
  return useInvalidatingLoan(ws, id, (body) => recordPayment(ws, id, body));
}

export function useReversePayment(ws, id) {
  return useInvalidatingLoan(ws, id, (pid) => reversePayment(ws, id, pid));
}

export function useLoanPrepayments(ws, id) {
  return useQuery({
    queryKey: ["loans", ws, id, "prepayments"],
    queryFn: () => fetchPrepayments(ws, id),
    enabled: !!ws && !!id,
  });
}

export function useRecordPrepayment(ws, id) {
  return useInvalidatingLoan(ws, id, (body) => recordPrepayment(ws, id, body));
}

export function useReversePrepayment(ws, id) {
  return useInvalidatingLoan(ws, id, (pid) => reversePrepayment(ws, id, pid));
}

export function useRateChanges(ws, id) {
  return useQuery({
    queryKey: ["loans", ws, id, "rate-changes"],
    queryFn: () => fetchRateChanges(ws, id),
    enabled: !!ws && !!id,
  });
}

export function useRecordRateChange(ws, id) {
  return useInvalidatingLoan(ws, id, (body) => recordRateChange(ws, id, body));
}

export function useBalanceOverrides(ws, id) {
  return useQuery({
    queryKey: ["loans", ws, id, "balance-overrides"],
    queryFn: () => fetchBalanceOverrides(ws, id),
    enabled: !!ws && !!id,
  });
}

export function useRecordBalanceOverride(ws, id) {
  return useInvalidatingLoan(ws, id, (body) => recordBalanceOverride(ws, id, body));
}
