import { NavLink, Outlet } from "react-router-dom";

import { useNotifications } from "@/hooks/useNotifications";

const NAV_ITEMS = [
  { to: "/dashboard", label: "Home", icon: "🏠" },
  { to: "/tasks", label: "Tasks", icon: "🎯" },
  { to: "/wallet", label: "Wallet", icon: "💰" },
  { to: "/referrals", label: "Referrals", icon: "🤝" },
  { to: "/profile", label: "Profile", icon: "👤" },
];

function NavItem({
  to,
  label,
  icon,
}: {
  to: string;
  label: string;
  icon: string;
}) {
  return (
    <NavLink
      to={to}
      className={({ isActive }) =>
        `flex flex-1 flex-col items-center gap-1 rounded-xl px-2 py-2 text-[11px] font-medium transition-all md:flex-row md:justify-start md:gap-3 md:px-3 md:py-3 md:text-sm ${
          isActive
            ? "bg-[#00d084]/10 text-[#00d084] md:border md:border-[#00d084]/20"
            : "text-[#91a198] hover:bg-[#17231b] hover:text-white"
        }`
      }
    >
      <span className="text-xl md:text-lg">{icon}</span>
      <span>{label}</span>
    </NavLink>
  );
}

export function AppShell() {
  const { data: notifications } = useNotifications();
  const unreadCount =
    notifications?.results.filter((n) => !n.is_read).length ?? 0;

  return (
    <div className="flex min-h-screen bg-[#070b09] text-[#f5f7f5] md:flex-row">
      {/* Desktop sidebar */}
      <aside className="hidden w-64 shrink-0 flex-col border-r border-[#233b2c] bg-[#0b110d] p-5 md:flex">
        <NavLink to="/dashboard" className="mb-8 flex items-center gap-3 px-2">
          <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-gradient-to-br from-[#00d084] to-[#08794f] text-xl font-black text-[#04110b] shadow-lg shadow-emerald-500/10">
            G
          </div>
          <div>
            <p className="text-base font-extrabold tracking-wide text-white">
              GUARANTY
            </p>
            <p className="text-[10px] font-semibold tracking-[0.25em] text-[#00d084]">
              TASKS
            </p>
          </div>
        </NavLink>

        <p className="mb-3 px-3 text-[10px] font-bold uppercase tracking-[0.2em] text-[#617268]">
          Main menu
        </p>

        <nav className="flex flex-col gap-2">
          {NAV_ITEMS.map((item) => (
            <NavItem key={item.to} {...item} />
          ))}
        </nav>

        <div className="mt-auto rounded-2xl border border-[#e8bd55]/20 bg-[#e8bd55]/5 p-4">
          <p className="text-xs font-bold text-[#e8bd55]">
            ✦ KEEP EARNING
          </p>
          <p className="mt-2 text-xs leading-5 text-[#91a198]">
            Complete tasks, earn rewards and grow your balance.
          </p>
        </div>
      </aside>

      {/* Main content */}
      <div className="flex min-w-0 flex-1 flex-col">
        {/* Top bar */}
        <header className="sticky top-0 z-30 flex items-center justify-between border-b border-[#233b2c] bg-[#0b110d]/95 px-4 py-3 backdrop-blur-xl md:px-7">
          <div className="flex items-center gap-3 md:hidden">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-[#00d084] to-[#08794f] font-black text-[#04110b]">
              G
            </div>
            <div>
              <p className="text-sm font-extrabold tracking-wide text-white">
                GUARANTY TASKS
              </p>
              <p className="text-[9px] font-semibold tracking-widest text-[#00d084]">
                EARN · COMPLETE · GROW
              </p>
            </div>
          </div>

          <div className="hidden md:block">
            <p className="text-sm font-semibold text-white">
              User Workspace
            </p>
            <p className="text-xs text-[#91a198]">
              Welcome to your dashboard
            </p>
          </div>

          <NavLink
            to="/notifications"
            className="relative rounded-xl border border-[#233b2c] bg-[#101713] p-2.5 transition hover:border-[#00d084]/50"
            aria-label="Notifications"
          >
            <span className="text-lg">🔔</span>
            {unreadCount > 0 && (
              <span className="absolute -right-1 -top-1 flex h-5 min-w-5 items-center justify-center rounded-full border-2 border-[#0b110d] bg-[#00d084] px-1 text-[9px] font-bold text-[#04110b]">
                {unreadCount > 9 ? "9+" : unreadCount}
              </span>
            )}
          </NavLink>
        </header>

        <main className="flex-1 px-4 py-6 pb-24 md:px-7 md:py-8 md:pb-8">
          <Outlet />
        </main>
      </div>

      {/* Mobile bottom navigation */}
      <nav className="fixed bottom-0 left-0 right-0 z-40 flex border-t border-[#233b2c] bg-[#0b110d]/95 px-1 pb-[env(safe-area-inset-bottom)] pt-2 backdrop-blur-xl md:hidden">
        {NAV_ITEMS.map((item) => (
          <NavItem key={item.to} {...item} />
        ))}
      </nav>
    </div>
  );
}
