import { describe, it, expect } from "vitest";
import { policySchema } from "./schemas";

describe("policySchema", () => {
  const valid = {
    provider: "LIC",
    policy_name: "Jeevan Anand",
    policy_type: "lic",
    premium_amount: "12000",
    premium_frequency: "yearly",
    start_date: "2026-01-01",
  };

  it("accepts valid policy", () => {
    expect(policySchema.safeParse(valid).success).toBe(true);
  });

  it("rejects missing provider", () => {
    const result = policySchema.safeParse({ ...valid, provider: "" });
    expect(result.success).toBe(false);
  });

  it("rejects missing policy_name", () => {
    const result = policySchema.safeParse({ ...valid, policy_name: "" });
    expect(result.success).toBe(false);
  });

  it("rejects missing start_date", () => {
    const result = policySchema.safeParse({ ...valid, start_date: "" });
    expect(result.success).toBe(false);
  });

  it("rejects premium_amount = 0", () => {
    const result = policySchema.safeParse({ ...valid, premium_amount: "0" });
    expect(result.success).toBe(false);
  });

  it("rejects missing premium_frequency", () => {
    const result = policySchema.safeParse({ ...valid, premium_frequency: "" });
    expect(result.success).toBe(false);
  });
});
