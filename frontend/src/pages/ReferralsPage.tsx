import { useState } from "react";

import {
  Badge,
  Card,
  EmptyState,
  Spinner,
  statusTone,
} from "@/components/ui/Misc";
import { Button } from "@/components/ui/Button";
import {
  useReferralList,
  useReferralSummary,
} from "@/hooks/useReferrals";

export function ReferralsPage() {
  const { data: summary, isLoading: summaryLoading } = useReferralSummary();
  const { data: referrals, isLoading: listLoading } = useReferralList();
  const [copied, setCopied] = useState(false);

  const referralLink = summary
    ? `${window.location.origin}/register?ref=${summary.referral_code}`
    : "";

  const onCopy = async () => {
    if (!referralLink) return;

    try {
      await navigator.clipboard.writeText(referralLink);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch {
      setCopied(false);
    }
  };

  return (
    <div className="flex flex-col gap-6">
      <div>
        <p className="text-xs font-semibold uppercase tracking-[0.2em] text-[#00d084]">
          Grow your network
        </p>
        <h1 className="mt-1 text-2xl font-bold tracking-tight text-white">
          Referral Center
        </h1>
        <p className="mt-1 text-sm text-[#91a198]">
          Invite friends and earn rewards when they qualify.
        </p>
      </div>

      {summaryLoading ? (
        <div className="flex justify-center py-10">
          <Spinner />
        </div>
      ) : (
        <>
          <Card className="relative overflow-hidden border-[#08794f]/50 bg-gradient-to-br from-[#123d2b] via-[#10271c] to-[#101713]">
            <div className="pointer-events-none absolute -right-10 -top-10 h-40 w-40 rounded-full bg-[#00d084]/10 blur-3xl" />

            <div className="relative">
              <p className="text-sm font-medium text-[#b8d8c6]">
                Your referral code
              </p>

              <p className="mt-2 break-all font-mono text-3xl font-bold tracking-wider text-[#00d084]">
                {summary?.referral_code || "—"}
              </p>

              <p className="mt-3 text-xs text-[#91b5a0]">
                Share your invite link with friends and start earning.
              </p>

              <div className="mt-4 rounded-xl border border-white/10 bg-black/20 p-3">
                <p className="break-all text-xs text-[#c3d5ca]">
                  {referralLink || "Your referral link will appear here"}
                </p>
              </div>

              <Button
                variant="secondary"
                className="mt-4 w-full border border-[#00d084]/30 bg-[#00d084] font-bold text-[#04110b] hover:bg-[#00b875]"
                onClick={onCopy}
              >
                {copied ? "Copied successfully!" : "Copy invite link"}
              </Button>
            </div>
          </Card>

          <div>
            <div className="mb-3 flex items-center justify-between">
              <h2 className="text-sm font-bold text-white">
                Referral overview
              </h2>
              <span className="text-xs text-[#91a198]">Your performance</span>
            </div>

            <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
              <Card className="p-4">
                <p className="text-xs font-medium text-[#91a198]">
                  Total referred
                </p>
                <p className="mt-2 text-2xl font-bold text-white">
                  {summary?.total_referred ?? 0}
                </p>
                <p className="mt-1 text-xs text-[#00d084]">
                  People invited
                </p>
              </Card>

              <Card className="p-4">
                <p className="text-xs font-medium text-[#91a198]">
                  Total rewarded
                </p>
                <p className="mt-2 text-2xl font-bold text-[#00d084]">
                  {summary?.total_rewarded ?? 0}
                </p>
                <p className="mt-1 text-xs text-[#91a198]">
                  Qualified referrals
                </p>
              </Card>

              <Card className="p-4">
                <p className="text-xs font-medium text-[#91a198]">
                  Total earned
                </p>
                <p className="mt-2 text-2xl font-bold text-[#e8bd55]">
                  ${summary?.total_earned ?? "0.00"}
                </p>
                <p className="mt-1 text-xs text-[#91a198]">
                  Referral rewards
                </p>
              </Card>
            </div>
          </div>
        </>
      )}

      <div>
        <div className="mb-3 flex items-center justify-between">
          <div>
            <h2 className="text-base font-bold text-white">
              Your referrals
            </h2>
            <p className="mt-1 text-xs text-[#91a198]">
              Track the people who joined through your link.
            </p>
          </div>

          {referrals && (
            <span className="rounded-full border border-[#294534] bg-[#101713] px-3 py-1 text-xs font-semibold text-[#00d084]">
              {referrals.results.length} records
            </span>
          )}
        </div>

        {listLoading ? (
          <div className="flex justify-center py-10">
            <Spinner />
          </div>
        ) : referrals && referrals.results.length > 0 ? (
          <div className="flex flex-col gap-3">
            {referrals.results.map((r) => (
              <Card
                key={r.id}
                className="flex flex-col gap-3 p-4 sm:flex-row sm:items-center sm:justify-between"
              >
                <div className="min-w-0">
                  <p className="text-xs text-[#91a198]">Referred user</p>
                  <p className="mt-1 break-all text-sm font-medium text-white">
                    {r.referred_user_email}
                  </p>
                </div>

                <Badge tone={statusTone(r.status)}>{r.status}</Badge>
              </Card>
            ))}
          </div>
        ) : (
          <EmptyState
            title="No referrals yet"
            description="Share your code to start earning $0.50 per qualifying referral."
          />
        )}
      </div>
    </div>
  );
}
