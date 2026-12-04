"use client";

import { useQuery } from "@tanstack/react-query";
import { fetchSummary } from "@/features/dashboard/api";

export function useDashboard(ws, month, reserve) {
  return useQuery({
    queryKey: ["dashboard", ws, month, reserve],
    queryFn: () => fetchSummary(ws, month, reserve),
    enabled: !!ws && !!month,
  });
}
