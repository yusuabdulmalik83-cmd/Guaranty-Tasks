import {
  Badge,
  Card,
  EmptyState,
  Spinner,
  statusTone,
} from "@/components/ui/Misc";
import { Button } from "@/components/ui/Button";
import {
  useAdminReferrals,
  useBlockReferral,
} from "@/hooks/useAdmin";

function formatDate(value: string | null) {
  if (!value) return "Not yet";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "Unavailable";
  return date.toLocaleString();
}

function ReferralMetric({
  label,
  value,
  description,
  accent,
}: {
  label: string;
  value: number;
  description: string;
  accent: string;
}) {
  return (
    <Card className="!overflow-hidden !border-[#263d31] !bg-[#101b15] !p-4 sm:!p-5">
      <div className={`mb-4 h-1 w-12 rounded-full ${accent}`} />
      <p className="text-xs font-medium uppercase tracking-wider text-[#91a198]">
        {label}
      </p>
      <p className="mt-2 text-3xl font-bold tracking-tight text-white">
        {value.toLocaleString()}
      </p>
      <p className="mt-1 text-xs text-[#718078]">{description}</p>
    </Card>
  );
}

export function AdminReferralsPage() {
  const { data, isLoading, isError } = useAdminReferrals();
  const blockReferral = useBlockReferral();

  const referrals = data?.results ?? [];

  const rewardedCount = referrals.filter(
    (r) => r.status === "REWARDED"
  ).length;

  const blockedCount = referrals.filter(
    (r) => r.status === "BLOCKED"
  ).length;

  const qualifiedCount = referrals.filter(
    (r) => r.status === "QUALIFIED"
  ).length;

  const pendingCount = referrals.filter(
    (r) => r.status === "PENDING"
  ).length;

  const onBlock = (referralId: string) => {
    const reason = window.prompt("Reason for blocking this referral:");
    if (reason?.trim()) {
      blockReferral.mutate({ referralId, reason: reason.trim() });
    }
  };

  return (
    <div className="flex flex-col gap-6">
      <section className="relative overflow-hidden rounded-2xl border border-[#176b49] bg-gradient-to-br from-[#102b20] via-[#101c16] to-[#171b13] p-5 sm:p-7">
        <div className="pointer-events-none absolute -right-12 -top-16 h-56 w-56 rounded-full bg-[#00d084]/10 blur-3xl" />
        <div className="relative">
          <p className="text-xs font-bold uppercase tracking-[0.22em] text-[#e8bd55]">
            Growth Management
          </p>
          <div className="mt-3 flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
            <div>
              <h1 className="text-2xl font-bold tracking-tight text-white sm:text-3xl">
                Referral Command Center
              </h1>
              <p className="mt-2 max-w-xl text-sm leading-6 text-[#a5b5aa]">
                Monitor referral growth, review qualification progress and
                protect the rewards system from suspicious activity.
              </p>
            </div>
            <div className="w-fit rounded-xl border border-[#b28b36]/40 bg-[#b28b36]/10 px-4 py-3">
              <p className="text-[10px] font-semibold uppercase tracking-wider text-[#c9a95d]">
                Current records
              </p>
              <p className="mt-1 text-2xl font-bold text-white">
                {referrals.length.toLocaleString()}
              </p>
            </div>
          </div>
        </div>
      </section>

      <section className="grid grid-cols-1 gap-3 sm:grid-cols-2 xl:grid-cols-4">
        <ReferralMetric
          label="Total referrals"
          value={referrals.length}
          description="Records in current result"
          accent="bg-[#e8bd55]"
        />
        <ReferralMetric
          label="Rewarded"
          value={rewardedCount}
          description="Successfully rewarded referrals"
          accent="bg-[#00d084]"
        />
        <ReferralMetric
          label="Qualified"
          value={qualifiedCount}
          description="Qualified and awaiting reward"
          accent="bg-sky-400"
        />
        <ReferralMetric
          label="Blocked"
          value={blockedCount}
          description="Blocked referral records"
          accent="bg-red-400"
        />
      </section>

      <section className="rounded-2xl border border-[#263d31] bg-[#101813] p-4 sm:p-5">
        <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <p className="text-xs font-semibold uppercase tracking-[0.16em] text-[#e8bd55]">
              Referral oversight
            </p>
            <h2 className="mt-1 text-lg font-bold text-white">
              Referral records
            </h2>
            <p className="mt-1 text-xs text-[#829188]">
              {pendingCount} pending · {qualifiedCount} qualified ·{" "}
              {rewardedCount} rewarded · {blockedCount} blocked
            </p>
          </div>
          <div className="flex items-center gap-2 text-xs text-[#91a198]">
            <span className="h-2 w-2 rounded-full bg-[#00d084]" />
            Referral monitoring
          </div>
        </div>

        <div className="my-5 h-px bg-[#263d31]" />

        {isLoading ? (
          <div className="flex justify-center py-16">
            <Spinner />
          </div>
        ) : isError ? (
          <div className="rounded-xl border border-red-500/30 bg-red-500/5 p-5 text-sm text-red-300">
            Unable to load referral records. Please try again.
          </div>
        ) : referrals.length > 0 ? (
          <div className="flex flex-col gap-3">
            {referrals.map((r) => (
              <article
                key={r.id}
                className="rounded-xl border border-[#263d31] bg-[#0b130e] p-4 transition-colors hover:border-[#28724e] sm:p-5"
              >
                <div className="flex flex-col gap-4">
                  <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
                    <div className="flex min-w-0 items-center gap-3">
                      <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl border border-[#08794f] bg-[#00d084]/10 text-lg font-bold text-[#00d084]">
                        R
                      </div>
                      <div className="min-w-0">
                        <p className="text-[10px] font-semibold uppercase tracking-wider text-[#718078]">
                          Referred user
                        </p>
                        <p className="mt-1 break-all text-sm font-semibold text-white">
                          {r.referred_user_email}
                        </p>
                        <p className="mt-1 break-all text-[10px] text-[#718078]">
                          Reference ID: {r.id}
                        </p>
                      </div>
                    </div>

                    <div className="flex items-center justify-between gap-3 sm:justify-end">
                      <Badge tone={statusTone(r.status)}>{r.status}</Badge>
                      {r.status !== "REWARDED" &&
                        r.status !== "BLOCKED" && (
                          <Button
                            variant="danger"
                            onClick={() => onBlock(r.id)}
                            disabled={blockReferral.isPending}
                            isLoading={blockReferral.isPending}
                          >
                            Block referral
                          </Button>
                        )}
                    </div>
                  </div>

                  <div className="grid grid-cols-1 gap-3 rounded-lg border border-[#203329] bg-[#101b15] p-3 sm:grid-cols-3">
                    <div>
                      <p className="text-[10px] font-semibold uppercase tracking-wider text-[#718078]">
                        Created
                      </p>
                      <p className="mt-1 text-xs text-[#c5d1c8]">
                        {formatDate(r.created_at)}
                      </p>
                    </div>
                    <div>
                      <p className="text-[10px] font-semibold uppercase tracking-wider text-[#718078]">
                        Qualified
                      </p>
                      <p className="mt-1 text-xs text-[#c5d1c8]">
                        {formatDate(r.qualified_at)}
                      </p>
                    </div>
                    <div>
                      <p className="text-[10px] font-semibold uppercase tracking-wider text-[#718078]">
                        Rewarded
                      </p>
                      <p className="mt-1 text-xs text-[#c5d1c8]">
                        {formatDate(r.rewarded_at)}
                      </p>
                    </div>
                  </div>
                </div>
              </article>
            ))}
          </div>
        ) : (
          <EmptyState
            title="No referrals yet"
            description="Referral records will appear here when users invite others."
          />
        )}
      </section>

      <div className="flex items-start gap-3 rounded-xl border border-[#80652d]/30 bg-[#80652d]/10 p-4">
        <span className="text-lg text-[#e8bd55]">◆</span>
        <p className="text-xs leading-5 text-[#b9ad8b]">
          Blocking a referral requires a reason. Review suspicious activity
          carefully before taking action. Referral records and reward decisions
          remain managed by the existing backend.
        </p>
      </div>
    </div>
  );
}
