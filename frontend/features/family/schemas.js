import { z } from "zod";

export const RELATIONS = ["spouse", "child", "parent", "other"];

export const familyMemberSchema = z.object({
  name: z.string().min(1, "Name is required").max(255),
  relation: z.enum(["spouse", "child", "parent", "other"]),
});
