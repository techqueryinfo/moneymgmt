import { apiFetch } from "@/lib/api-client";

export const fetchCashFlow = (ws, anchor) =>
  apiFetch(`/api/v1/workspaces/${ws}/reports/cash-flow?period_type=month&anchor=${anchor}`);
