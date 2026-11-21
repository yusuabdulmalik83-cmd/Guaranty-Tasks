import { z } from "zod";

export const withdrawalSchema = z.object({
  amount: z
    .string()
    .min(1, "Enter an amount.")
    .refine((v) => !Number.isNaN(Number(v)) && Number(v) >= 10, "Minimum withdrawal is $10."),
  destination_type: z.enum(["PAYPAL", "BANK_TRANSFER", "MOBILE_MONEY"]),
  paypal_email: z.string().email().optional().or(z.literal("")),
  account_number: z.string().optional().or(z.literal("")),
  bank_code: z.string().optional().or(z.literal("")),
  phone_number: z.string().optional().or(z.literal("")),
});
export type WithdrawalFormValues = z.infer<typeof withdrawalSchema>;

export const submitProofSchema = z.object({
  proof_text: z.string().optional().or(z.literal("")),
  proof_url: z.string().url("Enter a valid URL.").optional().or(z.literal("")),
  proof_reference_id: z.string().max(100).optional().or(z.literal("")),
});
export type SubmitProofFormValues = z.infer<typeof submitProofSchema>;
