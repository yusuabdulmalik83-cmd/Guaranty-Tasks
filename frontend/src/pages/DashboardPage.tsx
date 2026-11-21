import { Link } from "react-router-dom";

import { Card, Spinner } from "@/components/ui/Misc";
import { useAuth } from "@/hooks/useAuth";
import { useReferralSummary } from "@/hooks/useReferrals";
import { useWalletSummary } from "@/hooks/useWallet";

function StatCard({ label, value }: { label: string; value: string }) {
  return (
    <Card>
      <p className="text-sm text-ink-500">{label}</p>
      <p className="mt-1 text-2xl font-semibold text-ink-900">{value}</p>
    </Card>
  );
}

export function DashboardPage() {
  const { user } = useAuth();
  const { data: wallet, isLoading: walletLoading } = useWalletSummary();
  const { data: referrals, isLoading: referralsLoading } = useReferralSummary();

  return (
    <div className="flex flex-col gap-6">
      <div>
        <h1 className="text-xl font-semibold text-ink-900">Hi, {user?.full_name.split(" ")[0]} 👋</h1>
        <p className="text-sm text-ink-500">Here's how things are looking.</p>
      </div>

      {walletLoading ? (
        <Spinner />
      ) : (
        <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
          <StatCard label="Balance" value={`$${wallet?.balance ?? "0.00"}`} />
          <StatCard label="Total earned" value={`$${wallet?.total_earned ?? "0.00"}`} />
          <StatCard label="Pending rewards" value={`$${wallet?.pending_rewards ?? "0.00"}`} />
          <StatCard
            label="Referral earnings"
            value={referralsLoading ? "…" : `$${referrals?.total_earned ?? "0.00"}`}
          />
        </div>
      )}

      <div className="grid gap-3 md:grid-cols-3">
        <Link to="/tasks" className="block">
          <Card className="transition-shadow hover:shadow-md">
            <p className="text-base font-medium text-ink-900">Browse tasks</p>
            <p className="text-sm text-ink-500">Find something new to complete.</p>
          </Card>
        </Link>
        <Link to="/wallet" className="block">
          <Card className="transition-shadow hover:shadow-md">
            <p className="text-base font-medium text-ink-900">Request a withdrawal</p>
            <p className="text-sm text-ink-500">Minimum $10, paid to your account.</p>
          </Card>
        </Link>
        <Link to="/referrals" className="block">
          <Card className="transition-shadow hover:shadow-md">
            <p className="text-base font-medium text-ink-900">Invite friends</p>
            <p className="text-sm text-ink-500">
              Your code: <span className="font-mono font-semibold">{user?.referral_code}</span>
            </p>
          </Card>
        </Link>
      </div>
    </div>
  );
}
