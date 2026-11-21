import { useState } from "react";

import { Badge, Card, EmptyState, Spinner, statusTone } from "@/components/ui/Misc";
import { Button } from "@/components/ui/Button";
import { Select } from "@/components/ui/FormControls";
import {
  useAdminWithdrawals,
  useApproveWithdrawal,
  useProcessWithdrawal,
  useRejectWithdrawal,
} from "@/hooks/useAdmin";

export function AdminWithdrawalsPage() {
  const [status, setStatus] = useState("PENDING");
  const { data, isLoading } = useAdminWithdrawals(status);
  const approve = useApproveWithdrawal();
  const reject = useRejectWithdrawal();
  const process = useProcessWithdrawal();

  const onReject = (withdrawalId: string) => {
    const reason = window.prompt("Reason for rejection:");
    if (reason) reject.mutate({ withdrawalId, reason });
  };

  return (
    <div className="flex flex-col gap-4">
      <div className="flex items-center justify-between">
        <h1 className="text-xl font-semibold text-ink-900">Withdrawals</h1>
        <Select value={status} onChange={(e) => setStatus(e.target.value)} className="w-48">
          <option value="">All</option>
          <option value="PENDING">Pending</option>
          <option value="APPROVED">Approved</option>
          <option value="PROCESSING">Processing</option>
          <option value="PAID">Paid</option>
          <option value="REJECTED">Rejected</option>
        </Select>
      </div>

      {isLoading ? (
        <Spinner />
      ) : data && data.results.length > 0 ? (
        <div className="flex flex-col gap-2">
          {data.results.map((w) => (
            <Card key={w.id}>
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div>
                  <p className="font-medium text-ink-900">${w.amount}</p>
                  <p className="text-sm text-ink-500">
                    {w.user_email} · {w.destination_type}
                  </p>
                  <Badge tone={statusTone(w.status)}>{w.status}</Badge>
                </div>
                <div className="flex gap-2">
                  {w.status === "PENDING" && (
                    <>
                      <Button onClick={() => approve.mutate(w.id)}>Approve</Button>
                      <Button variant="danger" onClick={() => onReject(w.id)}>
                        Reject
                      </Button>
                    </>
                  )}
                  {w.status === "APPROVED" && <Button onClick={() => process.mutate(w.id)}>Process payment</Button>}
                </div>
              </div>
            </Card>
          ))}
        </div>
      ) : (
        <EmptyState title="Nothing here" />
      )}
    </div>
  );
}
