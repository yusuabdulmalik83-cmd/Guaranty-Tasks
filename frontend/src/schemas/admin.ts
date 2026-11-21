import { z } from "zod";

export const adminTaskSchema = z.object({
  title: z.string().min(1, "Title is required.").max(200),
  description: z.string().min(1, "Description is required."),
  category: z.enum([
    "SOCIAL_MEDIA",
    "WEBSITE_VISIT",
    "SURVEY",
    "APP_PROMOTION",
    "CONTENT_ENGAGEMENT",
    "CPA_OFFER",
    "OTHER",
  ]),
  reward_amount: z.string().refine((v) => Number(v) > 0, "Reward must be greater than 0."),
  instructions: z.string().optional().or(z.literal("")),
  target_url: z.string().url().optional().or(z.literal("")),
  proof_required: z.boolean(),
  proof_instructions: z.string().optional().or(z.literal("")),
  daily_limit: z.string().optional().or(z.literal("")),
  max_completions: z.string().optional().or(z.literal("")),
  status: z.enum(["DRAFT", "ACTIVE", "PAUSED", "EXPIRED", "COMPLETED", "ARCHIVED"]),
});
export type AdminTaskFormValues = z.infer<typeof adminTaskSchema>;

export const reasonSchema = z.object({
  reason: z.string().min(1, "A reason is required.").max(500),
});
export type ReasonFormValues = z.infer<typeof reasonSchema>;

export const adjustBalanceSchema = z.object({
  user_id: z.string().uuid("Enter a valid user ID."),
  amount: z.string().refine((v) => Number(v) !== 0, "Amount cannot be zero."),
  reason: z.string().min(1, "A reason is required.").max(255),
});
export type AdjustBalanceFormValues = z.infer<typeof adjustBalanceSchema>;

export const announcementSchema = z.object({
  title: z.string().min(1, "Title is required.").max(200),
  message: z.string().min(1, "Message is required."),
});
export type AnnouncementFormValues = z.infer<typeof announcementSchema>;

export const systemSettingSchema = z.object({
  key: z.string().min(1, "Key is required.").max(100),
  value: z.string().optional().or(z.literal("")),
  description: z.string().optional().or(z.literal("")),
});
export type SystemSettingFormValues = z.infer<typeof systemSettingSchema>;
