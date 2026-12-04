"use client";
import { useQuery } from "@tanstack/react-query";
import { fetchSpendingInsights } from "./api";

export function useSpendingInsights(ws) {
  return useQuery({
    queryKey: ["insights-spending", ws],
    queryFn: () => fetchSpendingInsights(ws),
    enabled: !!ws,
  });
}
