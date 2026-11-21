import { NavLink, Outlet } from "react-router-dom";

import { useNotifications } from "@/hooks/useNotifications";

const NAV_ITEMS = [
  { to: "/dashboard", label: "Home", icon: "🏠" },
  { to: "/tasks", label: "Tasks", icon: "📋" },
  { to: "/wallet", label: "Wallet", icon: "💰" },
  { to: "/referrals", label: "Referrals", icon: "🔗" },
  { to: "/profile", label: "Profile", icon: "👤" },
];

function NavItem({ to, label, icon }: { to: string; label: string; icon: string }) {
  return (
    <NavLink
      to={to}
      className={({ isActive }) =>
        `flex flex-1 flex-col items-center gap-1 py-2 text-xs font-medium md:flex-row md:justify-start md:gap-3 md:rounded-lg md:px-3 md:py-2.5 md:text-sm ${
          isActive ? "text-brand-700 md:bg-brand-50" : "text-ink-500 hover:text-ink-800"
        }`
      }
    >
      <span className="text-lg md:text-base">{icon}</span>
      <span>{label}</span>
    </NavLink>
  );
}

export function AppShell() {
  const { data: notifications } = useNotifications();
  const unreadCount = notifications?.results.filter((n) => !n.is_read).length ?? 0;

  return (
    <div className="flex min-h-screen flex-col bg-ink-50 md:flex-row">
      {/* Desktop side nav */}
      <aside className="hidden w-56 shrink-0 border-r border-ink-100 bg-white p-4 md:flex md:flex-col md:gap-1">
        <div className="mb-4 px-3 text-lg font-bold text-brand-700">Guaranty Tasks</div>
        {NAV_ITEMS.map((item) => (
          <NavItem key={item.to} {...item} />
        ))}
      </aside>

      <div className="flex flex-1 flex-col">
        {/* Top bar */}
        <header className="flex items-center justify-between border-b border-ink-100 bg-white px-4 py-3 md:px-6">
          <div className="text-base font-semibold text-ink-900 md:hidden">Guaranty Tasks</div>
          <div className="hidden md:block" />
          <NavLink to="/notifications" className="relative rounded-full p-2 hover:bg-ink-100" aria-label="Notifications">
            <span className="text-lg">🔔</span>
            {unreadCount > 0 && (
              <span className="absolute -right-0.5 -top-0.5 flex h-4 w-4 items-center justify-center rounded-full bg-red-500 text-[10px] font-semibold text-white">
                {unreadCount > 9 ? "9+" : unreadCount}
              </span>
            )}
          </NavLink>
        </header>

        <main className="flex-1 px-4 py-5 pb-20 md:px-6 md:pb-6">
          <Outlet />
        </main>
      </div>

      {/* Mobile bottom nav */}
      <nav className="fixed bottom-0 left-0 right-0 flex border-t border-ink-100 bg-white md:hidden">
        {NAV_ITEMS.map((item) => (
          <NavItem key={item.to} {...item} />
        ))}
      </nav>
    </div>
  );
}
