import { describe, expect, it } from "vitest";
import { incomeSchema } from "@/features/income/schemas";

describe("incomeSchema", () => {
  it("rejects zero/blank amount and bad type", () => {
    expect(incomeSchema.safeParse({ name: "S", income_type: "salary", amount: "" }).success).toBe(false);
    expect(incomeSchema.safeParse({ name: "S", income_type: "nope", amount: "10" }).success).toBe(false);
  });
  it("accepts a valid income", () => {
    expect(incomeSchema.safeParse({ name: "Salary", income_type: "salary", amount: "5000.00" }).success).toBe(true);
  });
});
