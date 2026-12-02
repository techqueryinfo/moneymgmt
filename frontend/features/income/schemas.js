import { z } from "zod";

export const INCOME_TYPES = ["salary", "bonus", "business", "freelance", "rental", "interest", "other"];

export const incomeSchema = z.object({
  name: z.string().min(1, "Name is required"),
  income_type: z.enum(INCOME_TYPES),
  amount: z.string().regex(/^\d+(\.\d{1,2})?$/, "Enter a valid amount"),
});
