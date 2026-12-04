import { describe, it, expect } from "vitest";
import { folioSchema, mfTransactionSchema, navSchema, sipSchema } from "./schemas";

describe("folioSchema", () => {
  it("requires fund_name and fund_type", () => {
    expect(folioSchema.safeParse({}).success).toBe(false);
    expect(folioSchema.safeParse({ fund_name: "HDFC", fund_type: "equity" }).success).toBe(true);
  });
});

describe("mfTransactionSchema", () => {
  it("requires positive units, nav, amount", () => {
    const valid = {
      transaction_date: "2026-01-01",
      transaction_type: "purchase",
      units: "100.5",
      nav: "50.00",
      amount: "5025.00",
    };
    expect(mfTransactionSchema.safeParse(valid).success).toBe(true);
    expect(mfTransactionSchema.safeParse({ ...valid, units: "0" }).success).toBe(false);
    expect(mfTransactionSchema.safeParse({ ...valid, nav: "-1" }).success).toBe(false);
  });
});

describe("navSchema", () => {
  it("requires positive nav", () => {
    expect(navSchema.safeParse({ nav_date: "2026-01-01", nav: "75.5" }).success).toBe(true);
    expect(navSchema.safeParse({ nav_date: "2026-01-01", nav: "0" }).success).toBe(false);
  });
});

describe("sipSchema", () => {
  it("requires positive amount, frequency, start_date", () => {
    const valid = { amount: "5000", frequency: "monthly", start_date: "2026-01-01" };
    expect(sipSchema.safeParse(valid).success).toBe(true);
    expect(sipSchema.safeParse({ ...valid, amount: "0" }).success).toBe(false);
    expect(sipSchema.safeParse({ ...valid, frequency: "" }).success).toBe(false);
  });
});
