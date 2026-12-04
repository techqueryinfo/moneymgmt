import { describe, it, expect, vi, beforeEach } from "vitest";
import { fetchEvents } from "./api";

vi.mock("@/lib/api-client", () => ({
  apiFetch: vi.fn((url) => url),
}));

import { apiFetch } from "@/lib/api-client";

beforeEach(() => apiFetch.mockClear());

describe("fetchEvents", () => {
  it("builds URL with default months=3", () => {
    fetchEvents("ws-123");
    expect(apiFetch).toHaveBeenCalledWith(
      expect.stringContaining("months=3")
    );
    expect(apiFetch).toHaveBeenCalledWith(
      expect.stringContaining("/ws-123/calendar/events")
    );
  });

  it("includes event_type when provided", () => {
    fetchEvents("ws-123", { months: 2, eventType: "emi_due" });
    const url = apiFetch.mock.calls[0][0];
    expect(url).toContain("months=2");
    expect(url).toContain("event_type=emi_due");
  });

  it("omits event_type when not provided", () => {
    fetchEvents("ws-123", { months: 1 });
    const url = apiFetch.mock.calls[0][0];
    expect(url).not.toContain("event_type");
  });
});
