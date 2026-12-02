import { z } from "zod";

export const investmentSchema = z.object({
  investment_name: z.string().min(1, "Name is required"),
  investment_type: z.string().min(1, "Type is required"),
  invested_amount: z.string().regex(/^\d+(\.\d{1,2})?$/, "Enter valid amount").refine((v) => parseFloat(v) > 0, "Must be positive"),
  purchase_date: z.string().min(1, "Purchase date is required"),
  institution: z.string().optional(),
  reference_number: z.string().optional(),
  interest_rate: z.string().optional(),
  notes: z.string().optional(),
});

export const updateInvestmentSchema = z.object({
  current_value: z.string().regex(/^\d+(\.\d{1,2})?$/, "Enter valid amount").optional(),
  institution: z.string().optional(),
  notes: z.string().optional(),
});
