import { describe, it, expect } from "vitest";
import { loanSchema, paymentSchema } from "./schemas";

describe("loanSchema", () => {
  it("rejects principal = 0", () => {
    const result = loanSchema.safeParse({
      lender: "HDFC",
      loan_name: "Home",
      loan_type: "home",
      original_principal: "0",
      current_rate: "8.5",
      rate_type: "fixed",
      tenure_months: 240,
      start_date: "2026-01-01",
    });
    expect(result.success).toBe(false);
    const messages = result.error.issues.map((i) => i.message);
    expect(messages.some((m) => m.includes("positive"))).toBe(true);
  });

  it("rejects rate = 0", () => {
    const result = loanSchema.safeParse({
      lender: "HDFC",
      loan_name: "Home",
      loan_type: "home",
      original_principal: "100000",
      current_rate: "0",
      rate_type: "fixed",
      tenure_months: 240,
      start_date: "2026-01-01",
    });
    expect(result.success).toBe(false);
  });

  it("rejects negative tenure", () => {
    const result = loanSchema.safeParse({
      lender: "HDFC",
      loan_name: "Home",
      loan_type: "home",
      original_principal: "100000",
      current_rate: "8.5",
      rate_type: "fixed",
      tenure_months: -1,
      start_date: "2026-01-01",
    });
    expect(result.success).toBe(false);
  });

  it("accepts valid loan", () => {
    const result = loanSchema.safeParse({
      lender: "SBI",
      loan_name: "Car Loan",
      loan_type: "car",
      original_principal: "500000",
      current_rate: "9.5",
      rate_type: "fixed",
      tenure_months: 60,
      start_date: "2026-01-01",
    });
    expect(result.success).toBe(true);
  });
});
