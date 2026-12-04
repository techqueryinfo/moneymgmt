import { describe, it, expect } from "vitest";
import { goalSchema, contributionSchema } from "./schemas";

describe("goalSchema", () => {
  const valid = {
    goal_name: "Europe Trip",
    target_amount: "200000.00",
    target_date: "2027-12-01",
  };

  it("passes with valid data", () => {
    expect(goalSchema.safeParse(valid).success).toBe(true);
  });

  it("rejects missing goal_name", () => {
    expect(goalSchema.safeParse({ ...valid, goal_name: "" }).success).toBe(false);
  });

  it("rejects zero target_amount", () => {
    expect(goalSchema.safeParse({ ...valid, target_amount: "0" }).success).toBe(false);
  });

  it("rejects missing target_date", () => {
    expect(goalSchema.safeParse({ ...valid, target_date: "" }).success).toBe(false);
  });
});

describe("contributionSchema", () => {
  const valid = {
    contribution_date: "2026-06-01",
    amount: "10000.00",
    account_id: "some-uuid",
  };

  it("passes with valid data", () => {
    expect(contributionSchema.safeParse(valid).success).toBe(true);
  });

  it("rejects zero amount", () => {
    expect(contributionSchema.safeParse({ ...valid, amount: "0" }).success).toBe(false);
  });

  it("rejects missing account_id", () => {
    expect(contributionSchema.safeParse({ ...valid, account_id: "" }).success).toBe(false);
  });
});
