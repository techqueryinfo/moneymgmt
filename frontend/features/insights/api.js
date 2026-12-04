import { apiFetch } from "@/lib/api-client";
export const fetchSpendingInsights = (ws) => apiFetch(`/api/v1/workspaces/${ws}/insights/spending`);
