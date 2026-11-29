import { Link } from "react-router-dom";

import { Card, Spinner } from "@/components/ui/Misc";
import { useAuth } from "@/hooks/useAuth";
import { useReferralSummary } from "@/hooks/useReferrals";
import { useWalletSummary } from "@/hooks/useWallet";

function StatCard({
  label,
  value,
  icon,
  accent = "text-[#00d084]",
}: {
  label: string;
  value: string;
  icon: string;
  accent?: string;
}) {
  return (
    <Card className="relative overflow-hidden">
      <div className="flex items-center justify-between">
        <span className="text-2xl">{icon}</span>
        <span className="h-2 w-2 rounded-full bg-[#00d084]/70" />
      </div>
      <p className="mt-4 text-xs font-medium text-[#91a198]">{label}</p>
      <p className={`mt-1 text-xl font-bold ${accent}`}>{value}</p>
    </Card>
  );
}

function QuickAction({
  to,
  icon,
  title,
  description,
}: {
  to: string;
  icon: string;
  title: string;
  description: string;
}) {
  return (
    <Link to={to} className="block">
      <Card className="group h-full transition-all duration-200 hover:-translate-y-1 hover:border-[#00d084]/60">
        <div className="flex items-center gap-4">
          <div className="flex h-12 w-12 shrink-0 items-center justify-center rounded-2xl border border-[#00d084]/20 bg-[#00d084]/10 text-2xl">
            {icon}
          </div>
          <div className="min-w-0 flex-1">
            <p className="font-semibold text-[#f5f7f5] group-hover:text-[#00d084]">
              {title}
            </p>
            <p className="mt-1 text-xs text-[#91a198]">{description}</p>
          </div>
          <span className="text-lg text-[#91a198] group-hover:text-[#e8bd55]">
            →
          </span>
        </div>
      </Card>
    </Link>
  );
}

export function DashboardPage() {
  const { user } = useAuth();
  const { data: wallet, isLoading: walletLoading } = useWalletSummary();
  const { data: referrals, isLoading: referralsLoading } = useReferralSummary();

  const firstName = user?.full_name?.split(" ")[0] || "User";

  return (
    <div className="mx-auto flex w-full max-w-7xl flex-col gap-7">
      {/* Welcome */}
      <section className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <p className="text-xs font-semibold uppercase tracking-[0.2em] text-[#00d084]">
            User overview
          </p>
          <h1 className="mt-2 text-2xl font-bold tracking-tight text-[#f5f7f5] md:text-3xl">
            Welcome back, {firstName} 👋
          </h1>
          <p className="mt-1 text-sm text-[#91a198]">
            Here's how your account is performing.
          </p>
        </div>

        <div className="rounded-full border border-[#294534] bg-[#101713] px-4 py-2 text-xs font-medium text-[#e8bd55]">
          ✦ GUARANTY TASKS
        </div>
      </section>

      {/* Wallet balance */}
      {walletLoading ? (
        <div className="flex min-h-40 items-center justify-center rounded-2xl border border-[#294534] bg-[#101713]">
          <Spinner />
        </div>
      ) : (
        <section className="relative overflow-hidden rounded-3xl border border-[#00d084]/30 bg-gradient-to-br from-[#075b3d] via-[#073b2b] to-[#101713] p-6 shadow-[0_15px_50px_rgba(0,208,132,0.12)] md:p-8">
          <div className="pointer-events-none absolute -right-12 -top-20 h-64 w-64 rounded-full border-[35px] border-[#00d084]/10" />
          <div className="pointer-events-none absolute -bottom-24 right-20 h-48 w-48 rounded-full bg-[#e8bd55]/10 blur-3xl" />

          <div className="relative">
            <div className="flex items-center justify-between gap-3">
              <p className="text-sm font-medium text-emerald-100/80">
                Available wallet balance
              </p>
              <span className="rounded-full border border-[#e8bd55]/40 bg-[#e8bd55]/10 px-3 py-1 text-[10px] font-bold tracking-wider text-[#f4d783]">
                MY WALLET
              </span>
            </div>

            <p className="mt-4 text-4xl font-extrabold tracking-tight text-white md:text-5xl">
              ${wallet?.balance ?? "0.00"}
            </p>

            <div className="mt-7 flex flex-wrap items-center justify-between gap-4">
              <div>
                <p className="text-xs text-emerald-100/60">Your rewards, your progress.</p>
                <p className="mt-1 text-sm font-semibold text-[#e8bd55]">
                  Earn more. Achieve more.
                </p>
              </div>

              <Link
                to="/wallet"
                className="rounded-xl bg-[#e8bd55] px-5 py-3 text-sm font-bold text-[#171208] shadow-lg transition hover:brightness-110"
              >
                Open wallet →
              </Link>
            </div>
          </div>
        </section>
      )}

      {/* Earnings statistics */}
      <section>
        <div className="mb-3 flex items-center justify-between">
          <h2 className="text-base font-bold text-[#f5f7f5]">
            Earnings overview
          </h2>
          <span className="text-xs text-[#91a198]">Your account stats</span>
        </div>

        {walletLoading ? (
          <div className="flex justify-center py-8">
            <Spinner />
          </div>
        ) : (
          <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
            <StatCard
              label="Total earned"
              value={`$${wallet?.total_earned ?? "0.00"}`}
              icon="💰"
            />
            <StatCard
              label="Pending rewards"
              value={`$${wallet?.pending_rewards ?? "0.00"}`}
              icon="⏳"
              accent="text-[#e8bd55]"
            />
            <StatCard
              label="Referral earnings"
              value={
                referralsLoading
                  ? "..."
                  : `$${referrals?.total_earned ?? "0.00"}`
              }
              icon="🤝"
              accent="text-[#e8bd55]"
            />
            <StatCard
              label="Available balance"
              value={`$${wallet?.balance ?? "0.00"}`}
              icon="📈"
            />
          </div>
        )}
      </section>

      {/* Quick actions */}
      <section>
        <div className="mb-3">
          <h2 className="text-base font-bold text-[#f5f7f5]">
            Quick actions
          </h2>
          <p className="mt-1 text-xs text-[#91a198]">
            Choose what you want to do next.
          </p>
        </div>

        <div className="grid gap-3 md:grid-cols-3">
          <QuickAction
            to="/tasks"
            icon="🎯"
            title="Browse tasks"
            description="Discover tasks and earn rewards."
          />
          <QuickAction
            to="/wallet"
            icon="💳"
            title="Withdraw money"
            description="Manage your wallet and withdrawals."
          />
          <QuickAction
            to="/referrals"
            icon="👥"
            title="Invite friends"
            description="Share your referral code and earn."
          />
        </div>
      </section>

      {/* Referral code */}
      <Card className="border-[#e8bd55]/20">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <p className="text-xs font-semibold uppercase tracking-wider text-[#e8bd55]">
              Your referral code
            </p>
            <p className="mt-2 font-mono text-xl font-bold tracking-wider text-[#f5f7f5]">
              {user?.referral_code || "Not available"}
            </p>
            <p className="mt-1 text-xs text-[#91a198]">
              Invite friends using your referral code.
            </p>
          </div>

          <Link
            to="/referrals"
            className="rounded-xl border border-[#e8bd55]/40 px-4 py-2.5 text-sm font-semibold text-[#e8bd55] transition hover:bg-[#e8bd55]/10"
          >
            View referrals →
          </Link>
        </div>
      </Card>
    </div>
  );
}
