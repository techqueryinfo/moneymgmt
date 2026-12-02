import { z } from "zod";

export const expenseSchema = z.object({
  category_id: z.string().min(1, "Category is required"),
  amount: z.string().regex(/^\d+(\.\d{1,2})?$/, "Enter a valid amount"),
  expense_date: z.string().min(1, "Date is required"),
  merchant: z.string().optional(),
});

export const allocationRowSchema = z.object({
  member_id: z.string().min(1),
  amount: z.string().regex(/^\d+(\.\d{1,2})?$/),
});
