export type UserStatus = "ACTIVE" | "SUSPENDED" | "PENDING_VERIFICATION";
export type AdminRole = "SUPER_ADMIN" | "ADMIN" | "MODERATOR" | "FINANCE" | "SUPPORT" | null;
export type RiskLevel = "NORMAL" | "REVIEW" | "RESTRICTED" | "HIGH_RISK";

export interface Paginated<T> {
  count: number;
  num_pages: number;
  current_page: number;
  page_size: number;
  next: string | null;
  previous: string | null;
  results: T[];
}

export interface Me {
  id: string;
  full_name: string;
  email: string;
  is_email_verified: boolean;
  status: UserStatus;
  admin_role: AdminRole;
  referral_code: string;
  date_joined: string;
}

export interface AuthTokens {
  access: string;
  refresh: string;
}

export interface LoginResponse extends AuthTokens {
  user: {
    id: string;
    full_name: string;
    email: string;
    is_email_verified: boolean;
    status: UserStatus;
  };
}

export type TaskCategory =
  | "SOCIAL_MEDIA"
  | "WEBSITE_VISIT"
  | "SURVEY"
  | "APP_PROMOTION"
  | "CONTENT_ENGAGEMENT"
  | "CPA_OFFER"
  | "OTHER";

export type TaskStatus = "DRAFT" | "ACTIVE" | "PAUSED" | "EXPIRED" | "COMPLETED" | "ARCHIVED";

export interface Task {
  id: string;
  title: string;
  description?: string;
  category: TaskCategory;
  reward_amount: string;
  instructions?: string;
  target_url?: string;
  proof_required: boolean;
  proof_instructions?: string;
  starts_at: string | null;
  ends_at: string | null;
}

export interface AdminTask extends Task {
  status: TaskStatus;
  daily_limit: number | null;
  max_completions: number | null;
  verification_method: "MANUAL_REVIEW" | "EXTERNAL_API";
  counts_toward_referral: boolean;
  created_by: string | null;
  created_at: string;
  updated_at: string;
}

export type SubmissionStatus = "STARTED" | "PENDING" | "UNDER_REVIEW" | "APPROVED" | "REJECTED";

export interface Submission {
  id: string;
  task: string;
  task_title: string;
  status: SubmissionStatus;
  proof_text: string;
  proof_url: string;
  proof_reference_id: string;
  proof_screenshot: string | null;
  started_at: string;
  submitted_at: string | null;
  reviewed_at: string | null;
  rejection_reason: string;
}

export interface AdminSubmission extends Submission {
  user: string;
  user_email: string;
  reviewed_by: string | null;
}

export type TransactionType =
  | "TASK_REWARD"
  | "REFERRAL_REWARD"
  | "WITHDRAWAL"
  | "WITHDRAWAL_REVERSAL"
  | "ADMIN_ADJUSTMENT"
  | "BONUS";

export interface WalletSummary {
  balance: string;
  total_earned: string;
  pending_rewards: string;
}

export interface WalletTransaction {
  id: string;
  transaction_type: TransactionType;
  amount: string;
  balance_after: string;
  description: string;
  created_at: string;
}

export interface ReferralSummary {
  referral_code: string;
  total_referred: number;
  total_rewarded: number;
  total_earned: string;
}

export type ReferralStatus = "PENDING" | "QUALIFIED" | "REWARDED" | "BLOCKED";

export interface Referral {
  id: string;
  referred_user_email: string;
  status: ReferralStatus;
  qualified_at: string | null;
  rewarded_at: string | null;
  created_at: string;
}

export type DestinationType = "PAYPAL" | "BANK_TRANSFER" | "MOBILE_MONEY";
export type WithdrawalStatus = "PENDING" | "APPROVED" | "PROCESSING" | "PAID" | "REJECTED" | "CANCELLED";

export interface Withdrawal {
  id: string;
  amount: string;
  destination_type: DestinationType;
  status: WithdrawalStatus;
  provider_transaction_id: string;
  rejection_reason: string;
  created_at: string;
  reviewed_at: string | null;
  paid_at: string | null;
}

export interface AdminWithdrawal extends Withdrawal {
  user: string;
  user_email: string;
  destination_details: Record<string, string>;
  reviewed_by: string | null;
}

export type NotificationType =
  | "TASK_AVAILABLE"
  | "TASK_APPROVED"
  | "TASK_REJECTED"
  | "REWARD_RECEIVED"
  | "REFERRAL_REWARD"
  | "WITHDRAWAL_REQUESTED"
  | "WITHDRAWAL_APPROVED"
  | "WITHDRAWAL_REJECTED"
  | "SECURITY_WARNING"
  | "SYSTEM_ANNOUNCEMENT";

export interface Notification {
  id: string;
  notification_type: NotificationType;
  title: string;
  message: string;
  metadata: Record<string, unknown>;
  is_read: boolean;
  read_at: string | null;
  created_at: string;
}

export interface AdminUser {
  id: string;
  full_name: string;
  email: string;
  status: UserStatus;
  is_email_verified: boolean;
  admin_role: AdminRole;
  referral_code: string;
  risk_score: number;
  risk_level: RiskLevel;
  date_joined: string;
}

export interface SecurityEvent {
  id: string;
  user: string | null;
  user_email: string | null;
  event_type: string;
  points_awarded: number;
  description: string;
  ip_address: string | null;
  resolved: boolean;
  resolved_by: string | null;
  resolved_at: string | null;
  resolution_notes: string;
  created_at: string;
}

export interface AuditLogEntry {
  id: string;
  actor: string | null;
  actor_email: string | null;
  action: string;
  target_type: string;
  target_id: string;
  metadata: Record<string, unknown>;
  ip_address: string | null;
  created_at: string;
}

export interface SystemSetting {
  id: string;
  key: string;
  value: string;
  description: string;
  updated_by: string | null;
  created_at: string;
  updated_at: string;
}

export interface DashboardSummary {
  users: { total: number; active: number; suspended: number; pending_verification: number };
  tasks: { total: number; active: number };
  submissions: { pending_review: number; approved: number };
  withdrawals: { pending_review: number; processing: number; paid: number };
  referrals: { total: number; rewarded: number };
  wallet: { total_balance_held: string };
  fraud: { unresolved_events: number };
}

export interface ApiErrorBody {
  error?: { code: string; message: string | Record<string, unknown> };
  detail?: string;
  [key: string]: unknown;
}
