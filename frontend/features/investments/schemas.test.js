import { describe, it, expect } from "vitest";
import { investmentSchema } from "./schemas";

describe("investmentSchema", () => {
  const valid = {
    investment_name: "HDFC FD",
    investment_type: "fd",
    invested_amount: "100000.00",
    purchase_date: "2026-01-01",
  };

  it("passes with valid data", () => {
    expect(investmentSchema.safeParse(valid).success).toBe(true);
  });

  it("rejects missing investment_name", () => {
    expect(investmentSchema.safeParse({ ...valid, investment_name: "" }).success).toBe(false);
  });

  it("rejects zero or negative invested_amount", () => {
    expect(investmentSchema.safeParse({ ...valid, invested_amount: "0" }).success).toBe(false);
    expect(investmentSchema.safeParse({ ...valid, invested_amount: "-100" }).success).toBe(false);
  });

  it("rejects missing purchase_date", () => {
    expect(investmentSchema.safeParse({ ...valid, purchase_date: "" }).success).toBe(false);
  });
});
