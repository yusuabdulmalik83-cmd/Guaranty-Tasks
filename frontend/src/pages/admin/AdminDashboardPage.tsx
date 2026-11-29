import { Spinner } from "@/components/ui/Misc";
import { useAdminDashboard } from "@/hooks/useAdmin";

function MetricCard({
  label,
  value,
  icon,
  tone = "emerald",
  note,
}: {
  label: string;
  value: string | number;
  icon: string;
  tone?: "emerald" | "gold" | "red" | "blue";
  note?: string;
}) {
  const tones = {
    emerald: "text-emerald-400 border-emerald-400/20 bg-emerald-400/10",
    gold: "text-amber-300 border-amber-300/20 bg-amber-300/10",
    red: "text-rose-400 border-rose-400/20 bg-rose-400/10",
    blue: "text-sky-400 border-sky-400/20 bg-sky-400/10",
  };

  return (
    <div className="group relative overflow-hidden rounded-2xl border border-white/[0.07] bg-[#101713] p-4 transition duration-300 hover:-translate-y-1 hover:border-emerald-400/30 hover:bg-[#131e18] sm:p-5">
      <div className="absolute -right-8 -top-8 h-24 w-24 rounded-full bg-emerald-400/[0.035] blur-2xl transition group-hover:bg-emerald-400/[0.09]" />
      <div className="relative flex items-start justify-between gap-3">
        <div className={`flex h-11 w-11 items-center justify-center rounded-xl border text-xl ${tones[tone]}`}>
          {icon}
        </div>
        <span className="mt-2 h-1.5 w-1.5 rounded-full bg-emerald-400 shadow-[0_0_10px_#34d399]" />
      </div>
      <p className="relative mt-5 text-xs font-medium tracking-wide text-[#91a198] sm:text-sm">
        {label}
      </p>
      <p className="relative mt-1 break-words text-2xl font-extrabold tracking-tight text-white sm:text-3xl">
        {value}
      </p>
      {note && <p className="relative mt-2 text-[11px] text-[#718078]">{note}</p>}
    </div>
  );
}

function SectionHeading({
  number,
  title,
  description,
}: {
  number: string;
  title: string;
  description: string;
}) {
  return (
    <div className="mb-4 flex items-center gap-3">
      <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl border border-emerald-400/20 bg-emerald-400/10 text-xs font-bold text-emerald-300">
        {number}
      </div>
      <div>
        <h2 className="text-sm font-bold tracking-wide text-white sm:text-base">{title}</h2>
        <p className="mt-0.5 text-[11px] text-[#78877e] sm:text-xs">{description}</p>
      </div>
    </div>
  );
}

export function AdminDashboardPage() {
  const { data, isLoading } = useAdminDashboard();

  if (isLoading || !data) {
    return (
      <div className="flex min-h-72 items-center justify-center">
        <Spinner />
      </div>
    );
  }

  return (
    <div className="mx-auto flex w-full max-w-[1500px] flex-col gap-7 pb-8">
      <header className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2">
            <span className="h-1.5 w-1.5 rounded-full bg-emerald-400 shadow-[0_0_8px_#34d399]" />
            <p className="text-[10px] font-bold uppercase tracking-[0.24em] text-emerald-400">
              Guaranty Tasks / Administration
            </p>
          </div>
          <h1 className="mt-2 text-2xl font-black tracking-tight text-white sm:text-3xl">
            Command Center<span className="text-emerald-400">.</span>
          </h1>
          <p className="mt-1 text-xs text-[#849188] sm:text-sm">
            Your platform overview, operations and performance.
          </p>
        </div>
        <div className="flex items-center gap-2 rounded-xl border border-amber-300/20 bg-amber-300/[0.07] px-3 py-2.5">
          <span className="text-amber-300">✦</span>
          <span className="text-[10px] font-extrabold tracking-[0.16em] text-amber-200">
            ADMIN CONTROL
          </span>
        </div>
      </header>

      <section className="relative overflow-hidden rounded-3xl border border-emerald-400/20 bg-[#0d2118] p-5 sm:p-7 lg:p-8">
        <div className="absolute -right-16 -top-24 h-72 w-72 rounded-full border-[35px] border-emerald-400/[0.045]" />
        <div className="absolute -bottom-24 right-1/4 h-56 w-56 rounded-full bg-emerald-500/[0.07] blur-3xl" />
        <div className="relative grid gap-7 md:grid-cols-[1.4fr_1fr] md:items-center">
          <div>
            <p className="text-[10px] font-bold uppercase tracking-[0.22em] text-emerald-300/70">
              Platform overview
            </p>
            <h2 className="mt-3 max-w-xl text-2xl font-black leading-tight text-white sm:text-4xl">
              Manage your platform.
              <span className="block text-emerald-400">Stay in control.</span>
            </h2>
            <p className="mt-3 max-w-md text-xs leading-6 text-emerald-100/50 sm:text-sm">
              Monitor users, task activity, financial operations and platform security from one central dashboard.
            </p>
          </div>
          <div className="rounded-2xl border border-white/10 bg-black/20 p-5 backdrop-blur-sm">
            <div className="flex items-center justify-between">
              <p className="text-xs font-semibold text-emerald-100/60">TOTAL REGISTERED USERS</p>
              <span className="text-lg">◈</span>
            </div>
            <p className="mt-3 text-4xl font-black tracking-tight text-white sm:text-5xl">
              {data.users.total}
            </p>
            <div className="mt-4 flex items-center gap-2 border-t border-white/10 pt-3">
              <span className="h-2 w-2 rounded-full bg-emerald-400" />
              <span className="text-[11px] text-emerald-100/60">Platform account overview</span>
            </div>
          </div>
        </div>
      </section>

      <section>
        <SectionHeading number="01" title="User Management" description="Account activity and verification status" />
        <div className="grid grid-cols-2 gap-3 xl:grid-cols-4">
          <MetricCard label="Total users" value={data.users.total} icon="♙" />
          <MetricCard label="Active users" value={data.users.active} icon="✓" />
          <MetricCard label="Suspended users" value={data.users.suspended} icon="⊘" tone="red" />
          <MetricCard label="Pending verification" value={data.users.pending_verification} icon="◷" tone="gold" />
        </div>
      </section>

      <section>
        <SectionHeading number="02" title="Tasks & Submissions" description="Task performance and submission reviews" />
        <div className="grid grid-cols-2 gap-3 xl:grid-cols-4">
          <MetricCard label="Total tasks" value={data.tasks.total} icon="▤" />
          <MetricCard label="Active tasks" value={data.tasks.active} icon="◎" />
          <MetricCard label="Pending review" value={data.submissions.pending_review} icon="◷" tone="gold" />
          <MetricCard label="Approved submissions" value={data.submissions.approved} icon="✓" />
        </div>
      </section>

      <section>
        <SectionHeading number="03" title="Finance & Wallet" description="Withdrawal processing and platform wallet position" />
        <div className="grid grid-cols-2 gap-3 xl:grid-cols-4">
          <MetricCard label="Pending withdrawals" value={data.withdrawals.pending_review} icon="◷" tone="gold" />
          <MetricCard label="Processing withdrawals" value={data.withdrawals.processing} icon="↻" tone="blue" />
          <MetricCard label="Paid withdrawals" value={data.withdrawals.paid} icon="↗" />
          <MetricCard label="Total balance held" value={`$${data.wallet.total_balance_held}`} icon="$" tone="gold" note="Platform wallet balance" />
        </div>
      </section>

      <section>
        <SectionHeading number="04" title="Growth & Security" description="Referral performance and platform protection" />
        <div className="grid grid-cols-2 gap-3 xl:grid-cols-3">
          <MetricCard label="Total referrals" value={data.referrals.total} icon="♧" />
          <MetricCard label="Rewarded referrals" value={data.referrals.rewarded} icon="★" tone="gold" />
          <MetricCard label="Unresolved security events" value={data.fraud.unresolved_events} icon="⚠" tone="red" />
        </div>
      </section>

      <footer className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-amber-300/15 bg-[#111711] px-5 py-4">
        <div>
          <p className="text-xs font-bold text-white">GUARANTY TASKS <span className="text-amber-300">✦</span></p>
          <p className="mt-1 text-[10px] text-[#78877e]">Platform administration and operations overview</p>
        </div>
        <span className="rounded-lg border border-emerald-400/20 bg-emerald-400/[0.07] px-3 py-2 text-[9px] font-bold tracking-[0.15em] text-emerald-300">
          CONTROL CENTER
        </span>
      </footer>
    </div>
  );
}
