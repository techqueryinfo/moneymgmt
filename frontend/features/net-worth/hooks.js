"use client";

import { useQuery } from "@tanstack/react-query";
import { fetchNetWorth } from "@/features/net-worth/api";

export function useNetWorth(ws) {
  return useQuery({
    queryKey: ["net-worth", ws],
    queryFn: () => fetchNetWorth(ws),
    enabled: !!ws,
  });
}
