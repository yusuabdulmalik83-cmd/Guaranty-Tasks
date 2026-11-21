import { NavLink, Outlet } from "react-router-dom";

import { useAuth } from "@/hooks/useAuth";
import { requireRole } from "@/components/layout/RouteGuards";
import type { AdminRole } from "@/types";

interface AdminNavItem {
  to: string;
  label: string;
  roles: Exclude<AdminRole, null>[];
}

// Mirrors apps/core/permissions.py's require_admin_roles mapping exactly —
// items are hidden from roles that couldn't use them anyway (the API
// itself is what actually enforces this; this list just keeps the nav
// from advertising pages a given role will get a 403 from).
const NAV_ITEMS: AdminNavItem[] = [
  { to: "/admin/dashboard", label: "Dashboard", roles: ["ADMIN", "MODERATOR", "FINANCE", "SUPPORT"] },
  { to: "/admin/users", label: "Users", roles: ["ADMIN", "SUPPORT"] },
  { to: "/admin/tasks", label: "Tasks", roles: ["ADMIN"] },
  { to: "/admin/submissions", label: "Submissions", roles: ["MODERATOR"] },
  { to: "/admin/wallet", label: "Wallet", roles: ["FINANCE"] },
  { to: "/admin/withdrawals", label: "Withdrawals", roles: ["FINANCE"] },
  { to: "/admin/referrals", label: "Referrals", roles: ["MODERATOR"] },
  { to: "/admin/fraud", label: "Fraud & Security", roles: ["MODERATOR"] },
  { to: "/admin/audit-logs", label: "Audit Logs", roles: ["ADMIN"] },
  { to: "/admin/settings", label: "Settings", roles: [] },
  { to: "/admin/announce", label: "Announcements", roles: ["ADMIN"] },
];

export function AdminShell() {
  const { user, logout } = useAuth();
  const role = user?.admin_role ?? null;
  const visibleItems = NAV_ITEMS.filter((item) => requireRole(role, item.roles));

  return (
    <div className="flex min-h-screen bg-ink-50">
      <aside className="flex w-60 shrink-0 flex-col border-r border-ink-100 bg-ink-900 p-4 text-ink-100">
        <div className="mb-1 text-lg font-bold text-white">Guaranty Tasks</div>
        <div className="mb-6 text-xs text-ink-400">Admin · {role ?? "—"}</div>
        <nav className="flex flex-1 flex-col gap-0.5">
          {visibleItems.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              className={({ isActive }) =>
                `rounded-lg px-3 py-2 text-sm font-medium ${
                  isActive ? "bg-brand-600 text-white" : "text-ink-200 hover:bg-ink-800"
                }`
              }
            >
              {item.label}
            </NavLink>
          ))}
        </nav>
        <div className="flex flex-col gap-1 border-t border-ink-800 pt-3">
          <NavLink to="/dashboard" className="rounded-lg px-3 py-2 text-sm text-ink-300 hover:bg-ink-800">
            ← Back to app
          </NavLink>
          <button
            onClick={() => logout()}
            className="rounded-lg px-3 py-2 text-left text-sm text-ink-300 hover:bg-ink-800"
          >
            Log out
          </button>
        </div>
      </aside>
      <main className="flex-1 overflow-y-auto p-6">
        <Outlet />
      </main>
    </div>
  );
}
