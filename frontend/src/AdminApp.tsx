import { Navigate, Route, Routes } from "react-router-dom";
import { AdminShell } from "@/components/layout/AdminShell";
import { AdminRoute } from "@/components/layout/RouteGuards";
import { AdminLoginPage } from "@/pages/auth/AdminLoginPage";
import { AdminDashboardPage } from "@/pages/admin/AdminDashboardPage";
import { AdminUsersPage } from "@/pages/admin/AdminUsersPage";
import { AdminTasksPage } from "@/pages/admin/AdminTasksPage";
import { AdminSubmissionsPage } from "@/pages/admin/AdminSubmissionsPage";
import { AdminWalletPage } from "@/pages/admin/AdminWalletPage";
import { AdminWithdrawalsPage } from "@/pages/admin/AdminWithdrawalsPage";
import { AdminTreasuryPage } from "@/pages/admin/AdminTreasuryPage";
import { AdminReferralsPage } from "@/pages/admin/AdminReferralsPage";
import { AdminFraudPage } from "@/pages/admin/AdminFraudPage";
import { AdminAuditLogPage } from "@/pages/admin/AdminAuditLogPage";
import { AdminSettingsPage } from "@/pages/admin/AdminSettingsPage";
import { AdminAnnouncementPage } from "@/pages/admin/AdminAnnouncementPage";

export function AdminApp() {
  return (
    <Routes>
      <Route path="/login" element={<AdminLoginPage />} />
      <Route element={<AdminRoute loginPath="/login" unauthorizedTo="/login"><AdminShell /></AdminRoute>}>
        <Route path="/admin/dashboard" element={<AdminDashboardPage />} />
        <Route path="/admin/users" element={<AdminUsersPage />} />
        <Route path="/admin/tasks" element={<AdminTasksPage />} />
        <Route path="/admin/submissions" element={<AdminSubmissionsPage />} />
        <Route path="/admin/wallet" element={<AdminWalletPage />} />
        <Route path="/admin/withdrawals" element={<AdminWithdrawalsPage />} />
        <Route path="/admin/treasury" element={<AdminTreasuryPage />} />
        <Route path="/admin/referrals" element={<AdminReferralsPage />} />
        <Route path="/admin/fraud" element={<AdminFraudPage />} />
        <Route path="/admin/audit-logs" element={<AdminAuditLogPage />} />
        <Route path="/admin/settings" element={<AdminSettingsPage />} />
        <Route path="/admin/announce" element={<AdminAnnouncementPage />} />
      </Route>
      <Route path="/" element={<Navigate to="/admin/dashboard" replace />} />
      <Route path="*" element={<Navigate to="/admin/dashboard" replace />} />
    </Routes>
  );
}
