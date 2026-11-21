import { useState } from "react";

import { Badge, Card, EmptyState, Spinner, statusTone } from "@/components/ui/Misc";
import { Button } from "@/components/ui/Button";
import { Select } from "@/components/ui/FormControls";
import { useAdminSubmissions, useApproveSubmission, useRejectSubmission } from "@/hooks/useAdmin";

export function AdminSubmissionsPage() {
  const [status, setStatus] = useState("PENDING");
  const { data, isLoading } = useAdminSubmissions(status);
  const approve = useApproveSubmission();
  const reject = useRejectSubmission();

  const onReject = (submissionId: string) => {
    const reason = window.prompt("Reason for rejection:");
    if (reason) reject.mutate({ submissionId, reason });
  };

  return (
    <div className="flex flex-col gap-4">
      <div className="flex items-center justify-between">
        <h1 className="text-xl font-semibold text-ink-900">Submissions</h1>
        <Select value={status} onChange={(e) => setStatus(e.target.value)} className="w-48">
          <option value="">All</option>
          <option value="PENDING">Pending</option>
          <option value="UNDER_REVIEW">Under review</option>
          <option value="APPROVED">Approved</option>
          <option value="REJECTED">Rejected</option>
        </Select>
      </div>

      {isLoading ? (
        <Spinner />
      ) : data && data.results.length > 0 ? (
        <div className="flex flex-col gap-2">
          {data.results.map((s) => (
            <Card key={s.id}>
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div>
                  <p className="font-medium text-ink-900">{s.task_title}</p>
                  <p className="text-sm text-ink-500">{s.user_email}</p>
                  <div className="mt-1 flex flex-wrap gap-2">
                    <Badge tone={statusTone(s.status)}>{s.status}</Badge>
                    {s.proof_url && (
                      <a href={s.proof_url} target="_blank" rel="noreferrer" className="text-xs text-brand-700 hover:underline">
                        View proof URL
                      </a>
                    )}
                  </div>
                  {s.proof_text && <p className="mt-1 text-sm text-ink-600">{s.proof_text}</p>}
                </div>
                {(s.status === "PENDING" || s.status === "UNDER_REVIEW") && (
                  <div className="flex gap-2">
                    <Button onClick={() => approve.mutate(s.id)}>Approve</Button>
                    <Button variant="danger" onClick={() => onReject(s.id)}>
                      Reject
                    </Button>
                  </div>
                )}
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
