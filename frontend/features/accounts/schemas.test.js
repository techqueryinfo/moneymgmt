import { describe, expect, it } from "vitest";
import { accountSchema, balanceSchema } from "@/features/accounts/schemas";

describe("accountSchema", () => {
  it("requires a name and a valid type", () => {
    expect(accountSchema.safeParse({ name: "", account_type: "savings" }).success).toBe(false);
    expect(accountSchema.safeParse({ name: "A", account_type: "nope" }).success).toBe(false);
  });
  it("accepts a valid account", () => {
    expect(
      accountSchema.safeParse({ name: "Main", account_type: "savings", opening_balance: "100.00" })
        .success
    ).toBe(true);
  });
});

describe("balanceSchema", () => {
  it("rejects a non-numeric balance", () => {
    expect(balanceSchema.safeParse({ balance: "abc", effective_date: "2026-12-01" }).success).toBe(
      false
    );
  });
});
