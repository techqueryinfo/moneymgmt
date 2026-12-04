import { describe, it, expect, vi, beforeEach } from "vitest";
import { fetchCashFlow, fetchIncomeTrend, fetchLoanSummary, fetchInvestmentPortfolio } from "./api";

vi.mock("@/lib/api-client", () => ({
  apiFetch: vi.fn((url) => url),
}));

import { apiFetch } from "@/lib/api-client";

beforeEach(() => apiFetch.mockClear());

describe("fetchCashFlow", () => {
  it("builds correct URL", () => {
    fetchCashFlow("ws-1", "2026-12-15");
    const url = apiFetch.mock.calls[0][0];
    expect(url).toContain("/ws-1/reports/cash-flow");
    expect(url).toContain("anchor=2026-12-15");
  });
});

describe("fetchIncomeTrend", () => {
  it("defaults to 6 months", () => {
    fetchIncomeTrend("ws-1");
    expect(apiFetch).toHaveBeenCalledWith(expect.stringContaining("months=6"));
  });

  it("passes custom months", () => {
    fetchIncomeTrend("ws-1", 12);
    expect(apiFetch).toHaveBeenCalledWith(expect.stringContaining("months=12"));
  });
});

describe("fetchLoanSummary", () => {
  it("calls loan-summary endpoint", () => {
    fetchLoanSummary("ws-1");
    expect(apiFetch).toHaveBeenCalledWith(expect.stringContaining("/ws-1/reports/loan-summary"));
  });
});

describe("fetchInvestmentPortfolio", () => {
  it("calls investment-portfolio endpoint", () => {
    fetchInvestmentPortfolio("ws-1");
    expect(apiFetch).toHaveBeenCalledWith(expect.stringContaining("/ws-1/reports/investment-portfolio"));
  });
});
