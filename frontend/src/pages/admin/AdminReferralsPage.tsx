import { Badge, Card, EmptyState, Spinner, statusTone } from "@/components/ui/Misc";
import { Button } from "@/components/ui/Button";
import { useAdminReferrals, useBlockReferral } from "@/hooks/useAdmin";

export function AdminReferralsPage() {
  const { data, isLoading } = useAdminReferrals();
  const blockReferral = useBlockReferral();

  const onBlock = (referralId: string) => {
    const reason = window.prompt("Reason for blocking this referral:");
    if (reason) blockReferral.mutate({ referralId, reason });
  };

  return (
    <div className="flex flex-col gap-4">
      <h1 className="text-xl font-semibold text-ink-900">Referrals</h1>

      {isLoading ? (
        <Spinner />
      ) : data && data.results.length > 0 ? (
        <div className="flex flex-col gap-2">
          {data.results.map((r) => (
            <Card key={r.id} className="flex items-center justify-between">
              <div>
                <p className="text-sm font-medium text-ink-900">{r.referred_user_email}</p>
                <Badge tone={statusTone(r.status)}>{r.status}</Badge>
              </div>
              {r.status !== "REWARDED" && r.status !== "BLOCKED" && (
                <Button variant="danger" onClick={() => onBlock(r.id)}>
                  Block
                </Button>
              )}
            </Card>
          ))}
        </div>
      ) : (
        <EmptyState title="No referrals yet" />
      )}
    </div>
  );
}
