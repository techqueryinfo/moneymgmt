import { z } from "zod";

export const goalSchema = z.object({
  goal_name: z.string().min(1, "Goal name is required"),
  target_amount: z.string().regex(/^\d+(\.\d{1,2})?$/, "Enter valid amount").refine((v) => parseFloat(v) > 0, "Must be positive"),
  target_date: z.string().min(1, "Target date is required"),
  description: z.string().optional(),
  notes: z.string().optional(),
});

export const contributionSchema = z.object({
  contribution_date: z.string().min(1, "Date is required"),
  amount: z.string().regex(/^\d+(\.\d{1,2})?$/, "Enter valid amount").refine((v) => parseFloat(v) > 0, "Must be positive"),
  account_id: z.string().min(1, "Account is required"),
  notes: z.string().optional(),
});
