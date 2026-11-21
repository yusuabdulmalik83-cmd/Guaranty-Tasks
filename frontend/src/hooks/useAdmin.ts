import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { api } from "@/lib/api";
import type {
  AdminSubmission,
  AdminTask,
  AdminUser,
  AdminWithdrawal,
  AuditLogEntry,
  DashboardSummary,
  Paginated,
  Referral,
  SecurityEvent,
  SystemSetting,
  WalletTransaction,
} from "@/types";

// ---------------------------------------------------------------------------
// Dashboard
// ---------------------------------------------------------------------------

export function useAdminDashboard() {
  return useQuery({
    queryKey: ["admin", "dashboard"],
    queryFn: () => api.get<DashboardSummary>("/admin/dashboard/"),
  });
}

// ---------------------------------------------------------------------------
// Users (list/detail: SUPPORT+; suspend/reactivate: ADMIN+; role: SUPER_ADMIN)
// ---------------------------------------------------------------------------

export function useAdminUsers(search: string) {
  return useQuery({
    queryKey: ["admin", "users", search],
    queryFn: () => api.get<Paginated<AdminUser>>(`/admin/users/${search ? `?search=${encodeURIComponent(search)}` : ""}`),
  });
}

export function useSuspendUser() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ userId, reason }: { userId: string; reason: string }) =>
      api.post<AdminUser>(`/admin/users/${userId}/suspend/`, { reason }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["admin", "users"] }),
  });
}

export function useReactivateUser() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (userId: string) => api.post<AdminUser>(`/admin/users/${userId}/reactivate/`),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["admin", "users"] }),
  });
}

export function useAssignRole() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ userId, adminRole }: { userId: string; adminRole: string | null }) =>
      api.post<AdminUser>(`/admin/users/${userId}/assign-role/`, { admin_role: adminRole }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["admin", "users"] }),
  });
}

// ---------------------------------------------------------------------------
// Tasks (ADMIN+)
// ---------------------------------------------------------------------------

export function useAdminTasks() {
  return useQuery({
    queryKey: ["admin", "tasks"],
    queryFn: () => api.get<Paginated<AdminTask>>("/admin/tasks/"),
  });
}

export function useCreateTask() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (payload: Record<string, unknown>) => api.post<AdminTask>("/admin/tasks/", payload),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["admin", "tasks"] }),
  });
}

export function useUpdateTask() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ taskId, payload }: { taskId: string; payload: Record<string, unknown> }) =>
      api.patch<AdminTask>(`/admin/tasks/${taskId}/`, payload),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["admin", "tasks"] }),
  });
}

// ---------------------------------------------------------------------------
// Submissions (MODERATOR+)
// ---------------------------------------------------------------------------

export function useAdminSubmissions(status: string) {
  return useQuery({
    queryKey: ["admin", "submissions", status],
    queryFn: () => api.get<Paginated<AdminSubmission>>(`/admin/submissions/${status ? `?status=${status}` : ""}`),
  });
}

export function useApproveSubmission() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (submissionId: string) => api.post<AdminSubmission>(`/admin/submissions/${submissionId}/approve/`),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["admin", "submissions"] }),
  });
}

export function useRejectSubmission() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ submissionId, reason }: { submissionId: string; reason: string }) =>
      api.post<AdminSubmission>(`/admin/submissions/${submissionId}/reject/`, { reason }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["admin", "submissions"] }),
  });
}

// ---------------------------------------------------------------------------
// Wallet (FINANCE+)
// ---------------------------------------------------------------------------

export function useAdminWalletTransactions() {
  return useQuery({
    queryKey: ["admin", "wallet-transactions"],
    queryFn: () => api.get<Paginated<WalletTransaction>>("/admin/wallet/transactions/"),
  });
}

export function useAdjustBalance() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (payload: { user_id: string; amount: string; reason: string }) =>
      api.post("/admin/wallet/adjust/", payload),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["admin", "wallet-transactions"] }),
  });
}

// ---------------------------------------------------------------------------
// Withdrawals (FINANCE+)
// ---------------------------------------------------------------------------

export function useAdminWithdrawals(status: string) {
  return useQuery({
    queryKey: ["admin", "withdrawals", status],
    queryFn: () => api.get<Paginated<AdminWithdrawal>>(`/admin/withdrawals/${status ? `?status=${status}` : ""}`),
  });
}

export function useApproveWithdrawal() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (withdrawalId: string) => api.post<AdminWithdrawal>(`/admin/withdrawals/${withdrawalId}/approve/`),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["admin", "withdrawals"] }),
  });
}

export function useRejectWithdrawal() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ withdrawalId, reason }: { withdrawalId: string; reason: string }) =>
      api.post<AdminWithdrawal>(`/admin/withdrawals/${withdrawalId}/reject/`, { reason }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["admin", "withdrawals"] }),
  });
}

export function useProcessWithdrawal() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (withdrawalId: string) => api.post<AdminWithdrawal>(`/admin/withdrawals/${withdrawalId}/process/`),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["admin", "withdrawals"] }),
  });
}

// ---------------------------------------------------------------------------
// Referrals (MODERATOR+)
// ---------------------------------------------------------------------------

export function useAdminReferrals() {
  return useQuery({
    queryKey: ["admin", "referrals"],
    queryFn: () => api.get<Paginated<Referral>>("/admin/referrals/"),
  });
}

export function useBlockReferral() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ referralId, reason }: { referralId: string; reason: string }) =>
      api.post(`/admin/referrals/${referralId}/block/`, { reason }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["admin", "referrals"] }),
  });
}

// ---------------------------------------------------------------------------
// Fraud (MODERATOR+)
// ---------------------------------------------------------------------------

export function useAdminSecurityEvents(resolved: string) {
  return useQuery({
    queryKey: ["admin", "security-events", resolved],
    queryFn: () => api.get<Paginated<SecurityEvent>>(`/admin/fraud/events/${resolved ? `?resolved=${resolved}` : ""}`),
  });
}

export function useResolveSecurityEvent() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ eventId, notes }: { eventId: string; notes: string }) =>
      api.post<SecurityEvent>(`/admin/fraud/events/${eventId}/resolve/`, { notes }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["admin", "security-events"] }),
  });
}

// ---------------------------------------------------------------------------
// Audit logs (ADMIN+)
// ---------------------------------------------------------------------------

export function useAdminAuditLogs() {
  return useQuery({
    queryKey: ["admin", "audit-logs"],
    queryFn: () => api.get<Paginated<AuditLogEntry>>("/admin/audit-logs/"),
  });
}

// ---------------------------------------------------------------------------
// System settings (SUPER_ADMIN only)
// ---------------------------------------------------------------------------

export function useSystemSettings() {
  return useQuery({
    queryKey: ["admin", "settings"],
    queryFn: () => api.get<Paginated<SystemSetting>>("/admin/settings/"),
  });
}

export function useCreateSystemSetting() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (payload: { key: string; value: string; description?: string }) =>
      api.post<SystemSetting>("/admin/settings/", payload),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["admin", "settings"] }),
  });
}

export function useUpdateSystemSetting() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ key, value }: { key: string; value: string }) =>
      api.patch<SystemSetting>(`/admin/settings/${key}/`, { value }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["admin", "settings"] }),
  });
}

// ---------------------------------------------------------------------------
// Announcements (ADMIN+)
// ---------------------------------------------------------------------------

export function useSendAnnouncement() {
  return useMutation({
    mutationFn: (payload: { title: string; message: string }) =>
      api.post<{ recipients_notified: number }>("/admin/notifications/announce/", payload),
  });
}
