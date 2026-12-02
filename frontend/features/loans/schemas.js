import { z } from "zod";

export const loanSchema = z.object({
  lender: z.string().min(1, "Lender is required"),
  loan_name: z.string().min(1, "Loan name is required"),
  loan_type: z.string().min(1, "Loan type is required"),
  original_principal: z
    .string()
    .regex(/^\d+(\.\d{1,2})?$/, "Enter a valid amount")
    .refine((v) => parseFloat(v) > 0, "Principal must be positive"),
  current_rate: z
    .string()
    .regex(/^\d+(\.\d{1,4})?$/, "Enter a valid rate")
    .refine((v) => parseFloat(v) > 0, "Rate must be positive"),
  rate_type: z.string().min(1, "Rate type is required"),
  tenure_months: z
    .number({ invalid_type_error: "Tenure is required" })
    .int()
    .positive("Tenure must be positive"),
  start_date: z.string().min(1, "Start date is required"),
  reference_number: z.string().optional(),
  emi_due_day: z.number().int().min(1).max(31).optional().nullable(),
  notes: z.string().optional(),
});

export const paymentSchema = z.object({
  payment_date: z.string().min(1, "Date is required"),
  total_amount: z.string().regex(/^\d+(\.\d{1,2})?$/, "Enter a valid amount"),
  principal_amount: z.string().regex(/^\d+(\.\d{1,2})?$/, "Enter a valid amount"),
  interest_amount: z.string().regex(/^\d+(\.\d{1,2})?$/, "Enter a valid amount"),
  account_id: z.string().min(1, "Account is required"),
  notes: z.string().optional(),
});

export const prepaymentSchema = z.object({
  payment_date: z.string().min(1, "Date is required"),
  amount: z
    .string()
    .regex(/^\d+(\.\d{1,2})?$/, "Enter a valid amount")
    .refine((v) => parseFloat(v) > 0, "Amount must be positive"),
  account_id: z.string().min(1, "Account is required"),
  notes: z.string().optional(),
});

export const rateChangeSchema = z.object({
  old_rate: z.string().regex(/^\d+(\.\d{1,4})?$/, "Enter a valid rate"),
  new_rate: z.string().regex(/^\d+(\.\d{1,4})?$/, "Enter a valid rate"),
  effective_date: z.string().min(1, "Date is required"),
  notes: z.string().optional(),
});

export const balanceOverrideSchema = z.object({
  effective_date: z.string().min(1, "Date is required"),
  balance: z.string().regex(/^\d+(\.\d{1,2})?$/, "Enter a valid amount"),
  source: z.string().optional(),
  notes: z.string().optional(),
});
