import { describe, expect, it } from "vitest";
import { loginSchema, registerSchema } from "@/features/auth/schemas";

describe("auth schemas", () => {
  it("rejects a bad email", () => {
    const r = loginSchema.safeParse({ email: "nope", password: "secret123" });
    expect(r.success).toBe(false);
  });

  it("rejects a short password", () => {
    const r = loginSchema.safeParse({ email: "a@b.com", password: "123" });
    expect(r.success).toBe(false);
  });

  it("accepts valid login", () => {
    const r = loginSchema.safeParse({ email: "a@b.com", password: "secret123" });
    expect(r.success).toBe(true);
  });

  it("register requires full_name", () => {
    const r = registerSchema.safeParse({ email: "a@b.com", password: "secret123" });
    expect(r.success).toBe(false);
  });
});
