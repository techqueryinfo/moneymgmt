"use client";

import { useQuery } from "@tanstack/react-query";
import { fetchCashFlow } from "@/features/reports/api";

export function useCashFlow(ws, anchor) {
  return useQuery({
    queryKey: ["cash-flow", ws, anchor],
    queryFn: () => fetchCashFlow(ws, anchor),
    enabled: !!ws && !!anchor,
  });
}
