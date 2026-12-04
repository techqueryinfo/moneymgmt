import { z } from "zod";

export const budgetSchema = z.object({
  name: z.string().min(1, "Name is required"),
  period_type: z.enum(["month", "quarter", "year"]),
  period_start: z.string().min(1, "Start date is required"),
  overall_limit: z
    .string()
    .regex(/^\d+(\.\d{1,2})?$/, "Enter a valid amount")
    .optional()
    .or(z.literal("")),
});
