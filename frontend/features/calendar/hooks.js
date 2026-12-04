"use client";

import { useQuery } from "@tanstack/react-query";
import { fetchEvents } from "@/features/calendar/api";

export function useCalendarEvents(ws, params = {}) {
  return useQuery({
    queryKey: ["calendar", ws, params],
    queryFn: () => fetchEvents(ws, params),
    enabled: !!ws,
  });
}
