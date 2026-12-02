import { apiFetch } from "@/lib/api-client";

export const fetchSummary = (ws, month, reserve) =>
  apiFetch(`/api/v1/workspaces/${ws}/dashboard/summary?month=${month}&reserve=${reserve}`);
