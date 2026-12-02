import { describe, expect, it } from "vitest";
import { transferSchema } from "@/features/transfers/schemas";

describe("transferSchema", () => {
  it("rejects same from/to account", () => {
    const r = transferSchema.safeParse({
      from_account_id: "a", to_account_id: "a", amount: "100.00", transfer_date: "2026-12-02",
    });
    expect(r.success).toBe(false);
  });
  it("accepts a valid transfer", () => {
    const r = transferSchema.safeParse({
      from_account_id: "a", to_account_id: "b", amount: "100.00", transfer_date: "2026-12-02",
    });
    expect(r.success).toBe(true);
  });
});
