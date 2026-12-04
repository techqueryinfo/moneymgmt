"use client";

import { useQuery } from "@tanstack/react-query";
import {
  fetchBudgetVsActual,
  fetchCashFlow,
  fetchIncomeTrend,
  fetchInvestmentPortfolio,
  fetchLoanSummary,
  fetchNetWorthTrend,
} from "@/features/reports/api";

export function useCashFlow(ws, anchor) {
  return useQuery({
    queryKey: ["cash-flow", ws, anchor],
    queryFn: () => fetchCashFlow(ws, anchor),
    enabled: !!ws && !!anchor,
  });
}

export function useIncomeTrend(ws, months = 6) {
  return useQuery({
    queryKey: ["income-trend", ws, months],
    queryFn: () => fetchIncomeTrend(ws, months),
    enabled: !!ws,
  });
}

export function useLoanSummary(ws) {
  return useQuery({
    queryKey: ["loan-summary", ws],
    queryFn: () => fetchLoanSummary(ws),
    enabled: !!ws,
  });
}

export function useInvestmentPortfolio(ws) {
  return useQuery({
    queryKey: ["investment-portfolio", ws],
    queryFn: () => fetchInvestmentPortfolio(ws),
    enabled: !!ws,
  });
}

export function useBudgetVsActual(ws) {
  return useQuery({
    queryKey: ["budget-vs-actual", ws],
    queryFn: () => fetchBudgetVsActual(ws),
    enabled: !!ws,
  });
}

export function useNetWorthTrend(ws, months = 6) {
  return useQuery({
    queryKey: ["net-worth-trend", ws, months],
    queryFn: () => fetchNetWorthTrend(ws, months),
    enabled: !!ws,
  });
}
