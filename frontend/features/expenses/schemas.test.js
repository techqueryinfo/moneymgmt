import { describe, expect, it } from "vitest";
import { expenseSchema } from "@/features/expenses/schemas";

describe("expenseSchema", () => {
  it("requires category and valid amount", () => {
    expect(expenseSchema.safeParse({ category_id: "", amount: "10", expense_date: "2026-12-02" }).success).toBe(false);
    expect(expenseSchema.safeParse({ category_id: "c", amount: "x", expense_date: "2026-12-02" }).success).toBe(false);
  });
  it("accepts a valid expense", () => {
    expect(expenseSchema.safeParse({ category_id: "c", amount: "300.00", expense_date: "2026-12-02" }).success).toBe(true);
  });
});
