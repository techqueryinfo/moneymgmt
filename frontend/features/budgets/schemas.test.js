import { describe, expect, it } from "vitest";
import { budgetSchema } from "@/features/budgets/schemas";

describe("budgetSchema", () => {
  it("requires name and period", () => {
    expect(budgetSchema.safeParse({ name: "", period_type: "month", period_start: "2026-12-01" }).success).toBe(false);
  });
  it("accepts a valid budget", () => {
    expect(budgetSchema.safeParse({ name: "Dec", period_type: "month", period_start: "2026-12-01" }).success).toBe(true);
  });
});
