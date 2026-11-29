import { useState } from "react";

import { Badge, Card, EmptyState, Spinner, statusTone } from "@/components/ui/Misc";
import { Button } from "@/components/ui/Button";
import { Select } from "@/components/ui/FormControls";
import {
  useAdminSubmissions,
  useApproveSubmission,
  useRejectSubmission,
} from "@/hooks/useAdmin";

function ReviewStat({
  label,
  value,
  note,
  color,
}: {
  label: string;
  value: number;
  note: string;
  color: string;
}) {
  return (
    <Card className="relative overflow-hidden !border-[#243b2d] !bg-[#101713] !p-5">
      <div className={`absolute left-0 top-0 h-full w-1 ${color}`} />
      <p className="text-xs font-semibold uppercase tracking-wider text-[#91a198]">
        {label}
      </p>
      <p className="mt-3 text-3xl font-bold tracking-tight text-white">
        {value}
      </p>
      <p className="mt-2 text-xs text-[#718078]">{note}</p>
    </Card>
  );
}

export function AdminSubmissionsPage() {
  const [status, setStatus] = useState("PENDING");

  const { data, isLoading } = useAdminSubmissions(status);
  const approve = useApproveSubmission();
  const reject = useRejectSubmission();

  const submissions = data?.results ?? [];

  const pendingCount = submissions.filter(
    (s) => s.status === "PENDING" || s.status === "UNDER_REVIEW"
  ).length;

  const approvedCount = submissions.filter(
    (s) => s.status === "APPROVED"
  ).length;

  const rejectedCount = submissions.filter(
    (s) => s.status === "REJECTED"
  ).length;

  const onReject = (submissionId: string) => {
    const reason = window.prompt("Reason for rejection:");
    if (reason?.trim()) {
      reject.mutate({ submissionId, reason: reason.trim() });
    }
  };

  return (
    <div className="flex flex-col gap-7 pb-8">
      <section className="relative overflow-hidden rounded-2xl border border-[#294735] bg-gradient-to-br from-[#14251b] via-[#101713] to-[#17170f] p-5 sm:p-7">
        <div className="pointer-events-none absolute -right-12 -top-20 h-64 w-64 rounded-full bg-[#00d084]/10 blur-3xl" />
        <div className="relative flex flex-col gap-5 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <p className="text-xs font-bold uppercase tracking-[0.22em] text-[#e8bd55]">
              Administration / Quality Control
            </p>
            <h1 className="mt-3 text-2xl font-bold tracking-tight text-white sm:text-3xl">
              Submission Reviews
            </h1>
            <p className="mt-2 max-w-xl text-sm leading-6 text-[#a1b0a6]">
              Inspect task evidence, verify completed work and manage
              submission approvals.
            </p>
          </div>

          <div className="flex items-center gap-3 rounded-xl border border-[#31533c] bg-[#0a100c]/70 px-4 py-3">
            <span className="h-2.5 w-2.5 rounded-full bg-[#00d084] shadow-[0_0_12px_#00d084]" />
            <div>
              <p className="text-xs font-semibold text-white">Review system</p>
              <p className="mt-0.5 text-[11px] text-[#91a198]">Records connected</p>
            </div>
          </div>
        </div>
      </section>

      <section className="grid grid-cols-1 gap-3 sm:grid-cols-3">
        <ReviewStat
          label="Awaiting review"
          value={pendingCount}
          note="Pending or under review"
          color="bg-[#e8bd55]"
        />
        <ReviewStat
          label="Approved"
          value={approvedCount}
          note="Approved in this view"
          color="bg-[#00d084]"
        />
        <ReviewStat
          label="Rejected"
          value={rejectedCount}
          note="Rejected in this view"
          color="bg-red-500"
        />
      </section>

      <section className="flex flex-col gap-4 rounded-2xl border border-[#243b2d] bg-[#101713] p-4 sm:flex-row sm:items-center sm:justify-between sm:p-5">
        <div>
          <h2 className="font-semibold text-white">Review workspace</h2>
          <p className="mt-1 text-xs text-[#91a198]">
            {submissions.length} submission(s) in the selected status
          </p>
        </div>

        <div className="w-full sm:w-56">
          <Select
            value={status}
            onChange={(e) => setStatus(e.target.value)}
            className="w-full"
          >
            <option value="">All submissions</option>
            <option value="PENDING">Pending</option>
            <option value="UNDER_REVIEW">Under review</option>
            <option value="APPROVED">Approved</option>
            <option value="REJECTED">Rejected</option>
          </Select>
        </div>
      </section>

      {isLoading ? (
        <div className="flex justify-center rounded-2xl border border-[#243b2d] bg-[#101713] py-20">
          <Spinner />
        </div>
      ) : submissions.length > 0 ? (
        <div className="flex flex-col gap-4">
          {submissions.map((s) => (
            <Card
              key={s.id}
              className="!overflow-hidden !border-[#294735] !bg-[#101713] !p-0"
            >
              <div className="flex flex-col gap-5 p-4 sm:p-5">
                <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
                  <div className="min-w-0">
                    <p className="text-[10px] font-bold uppercase tracking-[0.2em] text-[#e8bd55]">
                      Task submission
                    </p>
                    <h3 className="mt-2 break-words text-lg font-bold text-white">
                      {s.task_title}
                    </h3>
                    <p className="mt-1 break-all text-sm text-[#91a198]">
                      {s.user_email}
                    </p>
                    <p className="mt-2 break-all text-[10px] text-[#718078]">
                      Submission ID: {s.id}
                    </p>
                  </div>

                  <Badge tone={statusTone(s.status)}>{s.status}</Badge>
                </div>

                {s.proof_text && (
                  <div className="rounded-xl border border-[#294735] bg-[#090f0b] p-4">
                    <div className="mb-3 flex items-center justify-between gap-2">
                      <p className="text-[10px] font-bold uppercase tracking-[0.16em] text-[#e8bd55]">
                        Proof description
                      </p>
                      <span className="text-[10px] text-[#718078]">User evidence</span>
                    </div>
                    <p className="whitespace-pre-wrap break-words text-sm leading-7 text-[#d5dfd8]">
                      {s.proof_text}
                    </p>
                  </div>
                )}

                {s.proof_url && (
                  <div className="flex flex-col gap-3 rounded-xl border border-[#294735] bg-[#090f0b] p-4 sm:flex-row sm:items-center sm:justify-between">
                    <div className="min-w-0">
                      <p className="text-[10px] font-bold uppercase tracking-wider text-[#e8bd55]">
                        Proof attachment
                      </p>
                      <p className="mt-2 break-all text-xs leading-5 text-[#aab8af]">
                        {s.proof_url}
                      </p>
                    </div>
                    <a
                      href={s.proof_url}
                      target="_blank"
                      rel="noreferrer"
                      className="inline-flex shrink-0 items-center justify-center rounded-lg border border-[#08794f] px-4 py-2.5 text-xs font-bold text-[#00d084] transition hover:bg-[#00d084]/10"
                    >
                      View proof ↗
                    </a>
                  </div>
                )}

                {(s.status === "PENDING" || s.status === "UNDER_REVIEW") && (
                  <div className="flex flex-col gap-3 border-t border-[#294735] pt-4 sm:flex-row sm:items-center sm:justify-between">
                    <p className="text-xs text-[#91a198]">
                      Verify the evidence before making a decision.
                    </p>
                    <div className="flex flex-col gap-2 sm:flex-row">
                      <Button
                        onClick={() => approve.mutate(s.id)}
                        disabled={approve.isPending || reject.isPending}
                      >
                        {approve.isPending ? "Processing..." : "Approve submission"}
                      </Button>
                      <Button
                        variant="danger"
                        onClick={() => onReject(s.id)}
                        disabled={approve.isPending || reject.isPending}
                      >
                        {reject.isPending ? "Processing..." : "Reject submission"}
                      </Button>
                    </div>
                  </div>
                )}
              </div>
            </Card>
          ))}
        </div>
      ) : (
        <EmptyState
          title="No submissions found"
          description="There are no submissions matching this status."
        />
      )}

      <div className="border-t border-[#243b2d] pt-4">
        <p className="text-center text-[10px] uppercase tracking-[0.16em] text-[#718078]">
          Guaranty Tasks · Submission Review Center
        </p>
      </div>
    </div>
  );
}
