import { apiFetch } from "@/lib/api-client";

export const fetchEvents = (ws, { months = 3, eventType } = {}) => {
  const params = new URLSearchParams({ months });
  if (eventType) params.set("event_type", eventType);
  return apiFetch(`/api/v1/workspaces/${ws}/calendar/events?${params}`);
};
