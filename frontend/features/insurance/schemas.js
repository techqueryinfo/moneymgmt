import { z } from "zod";

export const policySchema = z.object({
  provider: z.string().min(1, "Provider is required"),
  policy_name: z.string().min(1, "Policy name is required"),
  policy_type: z.string().min(1, "Policy type is required"),
  premium_amount: z
    .string()
    .regex(/^\d+(\.\d{1,2})?$/, "Enter a valid amount")
    .refine((v) => parseFloat(v) > 0, "Premium must be positive"),
  premium_frequency: z.string().min(1, "Frequency is required"),
  start_date: z.string().min(1, "Start date is required"),
  reference_number: z.string().optional(),
  sum_assured: z.string().optional(),
  coverage_amount: z.string().optional(),
  nominee_name: z.string().optional(),
  nominee_relationship: z.string().optional(),
  notes: z.string().optional(),
});

export const premiumSchema = z.object({
  payment_date: z.string().min(1, "Date is required"),
  amount: z
    .string()
    .regex(/^\d+(\.\d{1,2})?$/, "Enter a valid amount")
    .refine((v) => parseFloat(v) > 0, "Amount must be positive"),
  account_id: z.string().min(1, "Account is required"),
  period_from: z.string().optional(),
  period_to: z.string().optional(),
  notes: z.string().optional(),
});
