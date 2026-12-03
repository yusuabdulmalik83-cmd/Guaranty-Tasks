import { NavLink, Outlet, useLocation } from "react-router-dom";

import { useAuth } from "@/hooks/useAuth";
import { requireRole } from "@/components/layout/RouteGuards";
import type { AdminRole } from "@/types";


const USER_APP_URL = import.meta.env.VITE_USER_APP_URL || "https://guaranty-tasks-frontend.onrender.com";
interface AdminNavItem {
  to: string;
  label: string;
  icon: string;
  group: string;
  roles: Exclude<AdminRole, null>[];
}

const NAV_ITEMS: AdminNavItem[] = [
  { to: "/admin/dashboard", label: "Dashboard", icon: "⌂", group: "Overview", roles: ["ADMIN", "MODERATOR", "FINANCE", "SUPPORT"] },
  { to: "/admin/users", label: "Users", icon: "♙", group: "Management", roles: ["ADMIN", "SUPPORT"] },
  { to: "/admin/tasks", label: "Tasks", icon: "▤", group: "Management", roles: ["ADMIN"] },
  { to: "/admin/submissions", label: "Submissions", icon: "✓", group: "Management", roles: ["MODERATOR"] },
  { to: "/admin/referrals", label: "Referrals", icon: "⇄", group: "Management", roles: ["MODERATOR"] },
  { to: "/admin/wallet", label: "Wallet", icon: "◈", group: "Finance", roles: ["FINANCE"] },
  { to: "/admin/withdrawals", label: "Withdrawals", icon: "↗", group: "Finance", roles: ["FINANCE"] },
  { to: "/admin/treasury", label: "Treasury", icon: "◆", group: "Finance", roles: ["FINANCE"] },
  { to: "/admin/fraud", label: "Fraud & Security", icon: "⬡", group: "Security", roles: ["MODERATOR"] },
  { to: "/admin/audit-logs", label: "Audit Logs", icon: "≡", group: "Security", roles: ["ADMIN"] },
  { to: "/admin/settings", label: "Settings", icon: "⚙", group: "System", roles: [] },
  { to: "/admin/announce", label: "Announcements", icon: "✉", group: "System", roles: ["ADMIN"] },
];

const GROUPS = ["Overview", "Management", "Finance", "Security", "System"];

function AdminNavLink({ item, mobile = false }: { item: AdminNavItem; mobile?: boolean }) {
  return (
    <NavLink
      to={item.to}
      end
      className={({ isActive }) =>
        mobile
          ? `relative flex min-w-[76px] shrink-0 flex-col items-center justify-center gap-1.5 rounded-2xl px-3 py-2.5 text-[10px] font-bold transition-all ${
              isActive
                ? "bg-[#00d084]/10 text-[#00d084]"
                : "text-[#82948a] hover:bg-white/5 hover:text-white"
            }`
          : `group relative flex items-center gap-3 overflow-hidden rounded-xl px-3 py-3 text-[13px] font-semibold transition-all duration-200 ${
              isActive
                ? "border border-[#00d084]/20 bg-gradient-to-r from-[#00d084]/15 via-[#00d084]/[0.06] to-transparent text-[#00e99a] shadow-[inset_3px_0_0_#00d084]"
                : "border border-transparent text-[#8b9b91] hover:border-white/[0.06] hover:bg-white/[0.045] hover:text-white"
            }`
      }
    >
      <span className={`flex shrink-0 items-center justify-center rounded-xl transition-all ${
        mobile
          ? "text-xl"
          : "h-9 w-9 bg-white/[0.045] text-lg group-hover:bg-[#00d084]/10 group-hover:text-[#00d084]"
      }`}>
        {item.icon}
      </span>
      <span className={mobile ? "whitespace-nowrap" : "flex-1 truncate"}>{item.label}</span>
      {!mobile && (
        <span className="text-[10px] text-[#00d084] opacity-0 transition group-hover:opacity-100">
          →
        </span>
      )}
    </NavLink>
  );
}

export function AdminShell() {
  const { user, logout } = useAuth();
  const location = useLocation();
  const role = user?.admin_role ?? null;

  const visibleItems = NAV_ITEMS.filter((item) =>
    requireRole(role, item.roles)
  );

  const currentPage = visibleItems.find(
    (item) => item.to === location.pathname
  );

  const initials = (user?.full_name || user?.email || "Admin")
    .trim()
    .charAt(0)
    .toUpperCase();

  return (
    <div className="min-h-screen bg-[#070b09] text-[#f5f7f5] selection:bg-[#00d084]/25">
      <div className="flex min-h-screen">

        {/* PREMIUM DESKTOP SIDEBAR */}
        <aside className="sticky top-0 hidden h-screen w-[280px] shrink-0 flex-col border-r border-white/[0.07] bg-[#0a100d] px-5 py-6 lg:flex">

          <NavLink to="/admin/dashboard" className="mb-8 flex items-center gap-3 px-1">
            <div className="relative flex h-12 w-12 items-center justify-center rounded-2xl border border-[#00d084]/30 bg-gradient-to-br from-[#00e99a] via-[#00a96d] to-[#075d40] text-2xl font-black text-[#04110b] shadow-[0_0_25px_rgba(0,208,132,0.15)]">
              G
              <span className="absolute -bottom-1 -right-1 h-3.5 w-3.5 rounded-full border-[3px] border-[#0a100d] bg-[#e8bd55]" />
            </div>
            <div>
              <p className="text-[17px] font-black tracking-[0.13em] text-white">GUARANTY</p>
              <p className="mt-1 text-[9px] font-extrabold tracking-[0.3em] text-[#e8bd55]">ADMIN CONTROL</p>
            </div>
          </NavLink>

          {/* ADMIN IDENTITY CARD */}
          <div className="relative mb-8 overflow-hidden rounded-2xl border border-[#e8bd55]/20 bg-gradient-to-br from-[#e8bd55]/[0.10] via-[#e8bd55]/[0.025] to-transparent p-4">
            <div className="absolute -right-8 -top-10 h-28 w-28 rounded-full bg-[#e8bd55]/[0.06] blur-2xl" />
            <div className="relative flex items-center gap-3">
              <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl border border-[#e8bd55]/30 bg-[#e8bd55]/10 text-lg font-black text-[#e8bd55]">
                {initials}
              </div>
              <div className="min-w-0">
                <p className="truncate text-sm font-extrabold text-white">
                  {user?.full_name || "Administrator"}
                </p>
                <p className="mt-1 truncate text-[10px] text-[#91a198]">
                  {user?.email || "Admin account"}
                </p>
              </div>
            </div>
            <div className="relative mt-4 flex items-center justify-between border-t border-white/[0.08] pt-3">
              <span className="text-[9px] font-bold uppercase tracking-[0.16em] text-[#819087]">
                Access level
              </span>
              <span className="rounded-lg border border-[#e8bd55]/25 bg-[#e8bd55]/10 px-2.5 py-1 text-[9px] font-black tracking-wider text-[#e8bd55]">
                {role ?? "NO ROLE"}
              </span>
            </div>
          </div>

          {/* NAVIGATION */}
          <div className="mb-3 flex items-center justify-between px-3">
            <p className="text-[9px] font-black uppercase tracking-[0.24em] text-[#627269]">
              WORKSPACE MENU
            </p>
            <span className="text-[9px] font-bold text-[#506158]">
              {visibleItems.length} MODULES
            </span>
          </div>

          <nav className="flex-1 space-y-6 overflow-y-auto pr-1">
            {GROUPS.map((group) => {
              const items = visibleItems.filter((item) => item.group === group);
              if (!items.length) return null;

              return (
                <div key={group}>
                  <p className="mb-2 px-3 text-[9px] font-extrabold uppercase tracking-[0.2em] text-[#596b60]">
                    {group}
                  </p>
                  <div className="space-y-1">
                    {items.map((item) => (
                      <AdminNavLink key={item.to} item={item} />
                    ))}
                  </div>
                </div>
              );
            })}
          </nav>

          {/* SIDEBAR FOOTER */}
          <div className="mt-5 space-y-2 border-t border-white/[0.07] pt-4">
            <a
              href={`${USER_APP_URL}/dashboard`}
              className="flex items-center gap-3 rounded-xl px-3 py-3 text-[12px] font-semibold text-[#91a198] transition hover:bg-white/[0.05] hover:text-white"
            >
              <span className="text-lg">↖</span>
              Back to application
            </a>
            <button
              onClick={() => logout()}
              className="flex w-full items-center gap-3 rounded-xl px-3 py-3 text-left text-[12px] font-bold text-red-400 transition hover:bg-red-500/10"
            >
              <span className="text-lg">⇥</span>
              Sign out
            </button>
            <div className="flex items-center justify-between px-3 pt-3">
              <p className="text-[9px] font-semibold tracking-wider text-[#526158]">
                GUARANTY TASKS
              </p>
              <span className="text-[9px] font-bold text-[#e8bd55]">PREMIUM</span>
            </div>
          </div>
        </aside>

        {/* MAIN WORKSPACE */}
        <div className="flex min-w-0 flex-1 flex-col">

          {/* TOP HEADER */}
          <header className="sticky top-0 z-30 border-b border-white/[0.07] bg-[#090f0c]/95 px-4 py-4 backdrop-blur-2xl sm:px-6 lg:px-9">
            <div className="flex items-center justify-between gap-3">
              <div className="flex min-w-0 items-center gap-3">
                <NavLink
                  to="/admin/dashboard"
                  className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl border border-[#00d084]/25 bg-[#00d084]/10 text-lg font-black text-[#00d084] lg:hidden"
                >
                  G
                </NavLink>
                <div className="min-w-0">
                  <div className="flex items-center gap-2">
                    <span className="hidden text-[9px] font-extrabold uppercase tracking-[0.2em] text-[#00d084] sm:inline">
                      ADMIN WORKSPACE
                    </span>
                    <span className="hidden h-1 w-1 rounded-full bg-[#e8bd55] sm:block" />
                    <span className="hidden text-[9px] font-semibold text-[#66776d] sm:inline">
                      GUARANTY TASKS
                    </span>
                  </div>
                  <h1 className="mt-1 truncate text-[15px] font-black tracking-tight text-white sm:text-lg">
                    {currentPage?.label || "Admin Control Center"}
                  </h1>
                </div>
              </div>

              <div className="flex shrink-0 items-center gap-3">
                <div className="hidden items-center gap-2 rounded-full border border-[#00d084]/15 bg-[#00d084]/[0.06] px-3 py-2 sm:flex">
                  <span className="relative flex h-2 w-2">
                    <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-[#00d084] opacity-40" />
                    <span className="relative inline-flex h-2 w-2 rounded-full bg-[#00d084]" />
                  </span>
                  <span className="text-[9px] font-bold uppercase tracking-wider text-[#00d084]">
                    Admin session
                  </span>
                </div>

                <div className="hidden text-right sm:block">
                  <p className="max-w-[150px] truncate text-xs font-bold text-white">
                    {user?.full_name || "Administrator"}
                  </p>
                  <p className="mt-1 text-[9px] font-semibold text-[#819087]">
                    {role ?? "NO ROLE"}
                  </p>
                </div>

                <div className="flex h-10 w-10 items-center justify-center rounded-xl border border-[#e8bd55]/30 bg-gradient-to-br from-[#e8bd55]/15 to-[#e8bd55]/[0.04] text-sm font-black text-[#e8bd55] shadow-lg shadow-black/20">
                  {initials}
                </div>
              </div>
            </div>
          </header>

          {/* PAGE CONTENT */}
          <main className="min-w-0 flex-1 px-4 py-6 pb-28 sm:px-6 sm:py-7 lg:px-9 lg:py-9 lg:pb-10">
            <div className="mx-auto w-full max-w-[1600px]">
              <Outlet />
            </div>
          </main>

          {/* FOOTER */}
          <footer className="hidden items-center justify-between border-t border-white/[0.06] px-9 py-5 lg:flex">
            <p className="text-[10px] font-medium text-[#56645b]">
              © {new Date().getFullYear()} GUARANTY TASKS. All rights reserved.
            </p>
            <p className="text-[9px] font-bold uppercase tracking-[0.18em] text-[#718076]">
              Administration Control Center
            </p>
          </footer>
        </div>
      </div>

      {/* MOBILE BOTTOM NAVIGATION */}
      <nav
        aria-label="Admin navigation"
        className="fixed bottom-0 left-0 right-0 z-40 border-t border-white/[0.09] bg-[#090f0c]/[0.98] px-2 pb-[env(safe-area-inset-bottom)] pt-2 backdrop-blur-2xl lg:hidden"
      >
        <div className="flex gap-1 overflow-x-auto">
          {visibleItems.map((item) => (
            <AdminNavLink key={item.to} item={item} mobile />
          ))}
          <a
            href={`${USER_APP_URL}/dashboard`}
            className="flex min-w-[76px] shrink-0 flex-col items-center justify-center gap-1.5 rounded-2xl px-3 py-2.5 text-[10px] font-bold text-[#82948a] transition hover:bg-white/5"
          >
            <span className="text-xl">↖</span>
            <span>Back</span>
          </a>
          <button
            onClick={() => logout()}
            className="flex min-w-[76px] shrink-0 flex-col items-center justify-center gap-1.5 rounded-2xl px-3 py-2.5 text-[10px] font-bold text-red-400 transition hover:bg-red-500/10"
          >
            <span className="text-xl">⇥</span>
            <span>Sign out</span>
          </button>
        </div>
      </nav>
    </div>
  );
}
