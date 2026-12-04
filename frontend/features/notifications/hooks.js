"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { dismissAlert, fetchAlerts } from "./api";

export function useAlerts(ws) {
  return useQuery({
    queryKey: ["notifications", ws],
    queryFn: () => fetchAlerts(ws),
    enabled: !!ws,
    refetchInterval: 60_000, // refresh every minute
  });
}

export function useDismissAlert(ws) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (alertKey) => dismissAlert(ws, alertKey),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["notifications", ws] }),
  });
}
