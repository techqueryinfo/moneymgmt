import { z } from "zod";

export const transferSchema = z
  .object({
    from_account_id: z.string().min(1, "From account is required"),
    to_account_id: z.string().min(1, "To account is required"),
    amount: z.string().regex(/^\d+(\.\d{1,2})?$/, "Enter a valid amount"),
    transfer_date: z.string().min(1, "Date is required"),
  })
  .refine((d) => d.from_account_id !== d.to_account_id, {
    message: "From and To accounts must differ",
    path: ["to_account_id"],
  });
