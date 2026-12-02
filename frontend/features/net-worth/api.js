import { apiFetch } from "@/lib/api-client";

export const fetchNetWorth = (ws) => apiFetch(`/api/v1/workspaces/${ws}/net-worth`);
