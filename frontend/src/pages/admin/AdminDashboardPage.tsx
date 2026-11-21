import { Card, Spinner } from "@/components/ui/Misc";
import { useAdminDashboard } from "@/hooks/useAdmin";

function Stat({ label, value }: { label: string; value: string | number }) {
  return (
    <Card>
      <p className="text-sm text-ink-500">{label}</p>
      <p className="mt-1 text-2xl font-semibold text-ink-900">{value}</p>
    </Card>
  );
}

export function AdminDashboardPage() {
  const { data, isLoading } = useAdminDashboard();

  if (isLoading || !data) return <Spinner />;

  return (
    <div className="flex flex-col gap-6">
      <h1 className="text-xl font-semibold text-ink-900">Dashboard</h1>

      <section>
        <h2 className="mb-2 text-sm font-semibold uppercase text-ink-400">Users</h2>
        <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
          <Stat label="Total" value={data.users.total} />
          <Stat label="Active" value={data.users.active} />
          <Stat label="Suspended" value={data.users.suspended} />
          <Stat label="Pending verification" value={data.users.pending_verification} />
        </div>
      </section>

      <section>
        <h2 className="mb-2 text-sm font-semibold uppercase text-ink-400">Tasks & submissions</h2>
        <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
          <Stat label="Total tasks" value={data.tasks.total} />
          <Stat label="Active tasks" value={data.tasks.active} />
          <Stat label="Pending review" value={data.submissions.pending_review} />
          <Stat label="Approved" value={data.submissions.approved} />
        </div>
      </section>

      <section>
        <h2 className="mb-2 text-sm font-semibold uppercase text-ink-400">Withdrawals & wallet</h2>
        <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
          <Stat label="Pending review" value={data.withdrawals.pending_review} />
          <Stat label="Processing" value={data.withdrawals.processing} />
          <Stat label="Paid" value={data.withdrawals.paid} />
          <Stat label="Total balance held" value={`$${data.wallet.total_balance_held}`} />
        </div>
      </section>

      <section>
        <h2 className="mb-2 text-sm font-semibold uppercase text-ink-400">Referrals & fraud</h2>
        <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
          <Stat label="Total referrals" value={data.referrals.total} />
          <Stat label="Rewarded" value={data.referrals.rewarded} />
          <Stat label="Unresolved security events" value={data.fraud.unresolved_events} />
        </div>
      </section>
    </div>
  );
}
