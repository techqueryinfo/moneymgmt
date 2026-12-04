"use client";
import { useQuery } from "@tanstack/react-query";
import { fetchAuditLog } from "./api";

export function useAuditLog(ws, params) {
  return useQuery({
    queryKey: ["audit-log", ws, params],
    queryFn: () => fetchAuditLog(ws, params),
    enabled: !!ws,
  });
}
