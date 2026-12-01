import { describe, expect, it } from "vitest";
import { familyMemberSchema } from "@/features/family/schemas";

describe("familyMemberSchema", () => {
  it("rejects a 'self' relation (reserved)", () => {
    expect(familyMemberSchema.safeParse({ name: "X", relation: "self" }).success).toBe(false);
  });
  it("accepts spouse", () => {
    expect(familyMemberSchema.safeParse({ name: "Partner", relation: "spouse" }).success).toBe(true);
  });
});
