import { useState } from "react";

import { Badge, Card, EmptyState, Spinner, statusTone } from "@/components/ui/Misc";
import { Button } from "@/components/ui/Button";
import { useReferralList, useReferralSummary } from "@/hooks/useReferrals";

export function ReferralsPage() {
  const { data: summary, isLoading: summaryLoading } = useReferralSummary();
  const { data: referrals, isLoading: listLoading } = useReferralList();
  const [copied, setCopied] = useState(false);

  const referralLink = summary
    ? `${window.location.origin}/register?ref=${summary.referral_code}`
    : "";

  const onCopy = async () => {
    if (!referralLink) return;
    await navigator.clipboard.writeText(referralLink);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <div className="flex flex-col gap-6">
      <h1 className="text-xl font-semibold text-ink-900">Referrals</h1>

      {summaryLoading ? (
        <Spinner />
      ) : (
        <>
          <Card>
            <p className="text-sm text-ink-500">Your referral code</p>
            <p className="mt-1 font-mono text-2xl font-semibold text-brand-700">{summary?.referral_code}</p>
            <Button variant="secondary" className="mt-3" onClick={onCopy}>
              {copied ? "Copied!" : "Copy invite link"}
            </Button>
          </Card>

          <div className="grid grid-cols-3 gap-3">
            <Card>
              <p className="text-sm text-ink-500">Referred</p>
              <p className="mt-1 text-xl font-semibold text-ink-900">{summary?.total_referred}</p>
            </Card>
            <Card>
              <p className="text-sm text-ink-500">Rewarded</p>
              <p className="mt-1 text-xl font-semibold text-ink-900">{summary?.total_rewarded}</p>
            </Card>
            <Card>
              <p className="text-sm text-ink-500">Earned</p>
              <p className="mt-1 text-xl font-semibold text-ink-900">${summary?.total_earned}</p>
            </Card>
          </div>
        </>
      )}

      <div>
        <h2 className="mb-2 text-sm font-semibold uppercase text-ink-400">Your referrals</h2>
        {listLoading ? (
          <Spinner />
        ) : referrals && referrals.results.length > 0 ? (
          <div className="flex flex-col gap-2">
            {referrals.results.map((r) => (
              <Card key={r.id} className="flex items-center justify-between">
                <p className="text-sm text-ink-900">{r.referred_user_email}</p>
                <Badge tone={statusTone(r.status)}>{r.status}</Badge>
              </Card>
            ))}
          </div>
        ) : (
          <EmptyState title="No referrals yet" description="Share your code to start earning $0.50 per qualifying referral." />
        )}
      </div>
    </div>
  );
}
