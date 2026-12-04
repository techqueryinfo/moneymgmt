import { apiFetch } from "@/lib/api-client";

export const fetchCashFlow = (ws, anchor) =>
  apiFetch(`/api/v1/workspaces/${ws}/reports/cash-flow?period_type=month&anchor=${anchor}`);

export const fetchIncomeTrend = (ws, months = 6) =>
  apiFetch(`/api/v1/workspaces/${ws}/reports/income-expense-trend?months=${months}`);

export const fetchLoanSummary = (ws) =>
  apiFetch(`/api/v1/workspaces/${ws}/reports/loan-summary`);

export const fetchInvestmentPortfolio = (ws) =>
  apiFetch(`/api/v1/workspaces/${ws}/reports/investment-portfolio`);

export const fetchBudgetVsActual = (ws) =>
  apiFetch(`/api/v1/workspaces/${ws}/reports/budget-vs-actual`);

export const fetchNetWorthTrend = (ws, months = 6) =>
  apiFetch(`/api/v1/workspaces/${ws}/reports/net-worth-trend?months=${months}`);
