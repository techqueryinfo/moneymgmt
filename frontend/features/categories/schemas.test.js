import { describe, expect, it } from "vitest";
import { categorySchema } from "@/features/categories/schemas";

describe("categorySchema", () => {
  it("rejects empty name", () => {
    expect(categorySchema.safeParse({ name: "" }).success).toBe(false);
  });
  it("accepts a valid name", () => {
    expect(categorySchema.safeParse({ name: "Travel" }).success).toBe(true);
  });
});
