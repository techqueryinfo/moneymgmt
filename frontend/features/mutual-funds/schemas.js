import { z } from "zod";

export const folioSchema = z.object({
  fund_name: z.string().min(1, "Fund name is required"),
  fund_type: z.string().min(1, "Fund type is required"),
  amfi_code: z.string().optional(),
  folio_number: z.string().optional(),
  notes: z.string().optional(),
});

export const mfTransactionSchema = z.object({
  transaction_date: z.string().min(1, "Date is required"),
  transaction_type: z.string().min(1, "Type is required"),
  units: z.string().regex(/^\d+(\.\d{1,6})?$/, "Enter valid units").refine((v) => parseFloat(v) > 0, "Must be positive"),
  nav: z.string().regex(/^\d+(\.\d{1,4})?$/, "Enter valid NAV").refine((v) => parseFloat(v) > 0, "Must be positive"),
  amount: z.string().regex(/^\d+(\.\d{1,2})?$/, "Enter valid amount").refine((v) => parseFloat(v) > 0, "Must be positive"),
  account_id: z.string().optional(),
  notes: z.string().optional(),
});

export const navSchema = z.object({
  nav_date: z.string().min(1, "Date is required"),
  nav: z.string().regex(/^\d+(\.\d{1,4})?$/, "Enter valid NAV").refine((v) => parseFloat(v) > 0, "Must be positive"),
});

export const sipSchema = z.object({
  amount: z.string().regex(/^\d+(\.\d{1,2})?$/, "Enter valid amount").refine((v) => parseFloat(v) > 0, "Must be positive"),
  frequency: z.string().min(1, "Frequency is required"),
  start_date: z.string().min(1, "Start date is required"),
  sip_date: z.number().int().min(1).max(31).optional().nullable(),
  notes: z.string().optional(),
});
