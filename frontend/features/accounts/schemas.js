import { z } from "zod";

export const ACCOUNT_TYPES = [
  "savings",
  "salary",
  "current",
  "cash_wallet",
  "fd_reference",
  "credit_card",
  "other",
];

export const accountSchema = z.object({
  name: z.string().min(1, "Name is required").max(255),
  account_type: z.enum(ACCOUNT_TYPES),
  opening_balance: z
    .string()
    .regex(/^\d+(\.\d{1,2})?$/, "Enter a valid amount")
    .optional()
    .or(z.literal("")),
});

export const balanceSchema = z.object({
  balance: z.string().regex(/^\d+(\.\d{1,2})?$/, "Enter a valid amount"),
  effective_date: z.string().min(1, "Date is required"),
  note: z.string().optional(),
});
