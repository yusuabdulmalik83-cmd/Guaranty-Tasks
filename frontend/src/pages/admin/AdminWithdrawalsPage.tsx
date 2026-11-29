import { useState } from "react";
import {
  Badge,
  Card,
  EmptyState,
  ErrorBanner,
  Spinner,
  statusTone,
} from "@/components/ui/Misc";
import { Button } from "@/components/ui/Button";
import {
  useAdminWithdrawals,
  useApproveWithdrawal,
  useProcessWithdrawal,
  useRejectWithdrawal,
} from "@/hooks/useAdmin";

const filters = [
  { label: "All", value: "" },
  { label: "Pending", value: "PENDING" },
  { label: "Approved", value: "APPROVED" },
  { label: "Processing", value: "PROCESSING" },
  { label: "Paid", value: "PAID" },
  { label: "Rejected", value: "REJECTED" },
];

function formatDate(value: string | null | undefined) {
  if (!value) return "—";
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? "—" : date.toLocaleString();
}

function formatLabel(value: string) {
  return value.replace(/_/g, " ").toLowerCase().replace(/\b\w/g, (letter) => letter.toUpperCase());
}

function StatCard({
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
    <Card className="relative overflow-hidden border border-[#263c30] bg-[#101914] p-5">
      <div className={`absolute left-0 top-0 h-full w-1 ${accent}`} />
      <p className="text-xs font-semibold uppercase tracking-[0.16em] text-[#82968a]">
        {label}
      </p>
      <p className="mt-3 text-3xl font-bold tracking-tight text-[#edf7f0]">
        {value}
      </p>
      <p className="mt-2 text-xs text-[#718579]">{description}</p>
    </Card>
  );
}

export function AdminWithdrawalsPage() {
  const [status, setStatus] = useState("PENDING");

  const { data, isLoading, isError } = useAdminWithdrawals(status);
  const approve = useApproveWithdrawal();
  const reject = useRejectWithdrawal();
  const process = useProcessWithdrawal();

  const withdrawals = data?.results ?? [];

  const pendingCount = withdrawals.filter((w) => w.status === "PENDING").length;
  const approvedCount = withdrawals.filter((w) => w.status === "APPROVED").length;
  const processingCount = withdrawals.filter((w) => w.status === "PROCESSING").length;

  const mutationPending =
    approve.isPending || reject.isPending || process.isPending;

  const onReject = (withdrawalId: string) => {
    const reason = window.prompt("Reason for rejection:");
    if (reason && reason.trim()) {
      reject.mutate({ withdrawalId, reason: reason.trim() });
    }
  };

  return (
    <div className="space-y-7 pb-10">
      <section className="relative overflow-hidden rounded-3xl border border-[#31513c] bg-gradient-to-br from-[#14271b] via-[#101b15] to-[#17180f] p-6 sm:p-8">
        <div className="pointer-events-none absolute -right-16 -top-20 h-64 w-64 rounded-full bg-emerald-500/10 blur-3xl" />
        <div className="pointer-events-none absolute -bottom-24 right-1/4 h-48 w-48 rounded-full bg-amber-400/10 blur-3xl" />

        <div className="relative flex flex-col gap-5 lg:flex-row lg:items-center lg:justify-between">
          <div className="max-w-2xl">
            <div className="mb-4 inline-flex items-center gap-2 rounded-full border border-emerald-400/20 bg-emerald-400/10 px-3 py-1.5 text-xs font-semibold uppercase tracking-[0.16em] text-emerald-300">
              <span className="h-2 w-2 rounded-full bg-emerald-400" />
              Finance control center
            </div>
            <h1 className="text-2xl font-bold tracking-tight text-white sm:text-3xl">
              Withdrawal Management
            </h1>
            <p className="mt-3 max-w-xl text-sm leading-6 text-[#a5b8aa]">
              Review withdrawal requests, approve eligible payments, monitor
              processing and inspect transaction references.
            </p>
          </div>

          <div className="rounded-2xl border border-amber-400/20 bg-black/20 px-5 py-4">
            <p className="text-xs font-semibold uppercase tracking-wider text-amber-300">
              Finance operations
            </p>
            <p className="mt-2 text-sm font-medium text-[#e5eee7]">
              Review every payout carefully
            </p>
            <p className="mt-1 text-xs text-[#82968a]">
              Verify destination details before approval
            </p>
          </div>
        </div>
      </section>

      <section className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        <StatCard
          label="Pending review"
          value={pendingCount}
          description="Awaiting admin decision"
          accent="bg-amber-400"
        />
        <StatCard
          label="Approved"
          value={approvedCount}
          description="Ready for payment processing"
          accent="bg-emerald-400"
        />
        <StatCard
          label="Processing"
          value={processingCount}
          description="Payment result not yet final"
          accent="bg-sky-400"
        />
      </section>

      <Card className="overflow-hidden border border-[#263c30] bg-[#101713] p-0">
        <div className="flex flex-col gap-4 border-b border-[#263c30] p-5 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <p className="text-xs font-semibold uppercase tracking-[0.16em] text-emerald-400">
              Payout workspace
            </p>
            <h2 className="mt-1 text-lg font-bold text-[#edf7f0]">
              Withdrawal requests
            </h2>
            <p className="mt-1 text-xs text-[#82968a]">
              Filter and manage user withdrawal requests
            </p>
          </div>

          <div className="flex flex-wrap gap-2">
            {filters.map((filter) => (
              <button
                key={filter.value || "ALL"}
                type="button"
                onClick={() => setStatus(filter.value)}
                className={`rounded-xl border px-3 py-2 text-xs font-semibold transition ${
                  status === filter.value
                    ? "border-emerald-400/40 bg-emerald-400/15 text-emerald-300"
                    : "border-[#2a4033] bg-[#151f19] text-[#91a398] hover:border-emerald-500/30 hover:text-white"
                }`}
              >
                {filter.label}
              </button>
            ))}
          </div>
        </div>

        {isLoading ? (
          <div className="flex justify-center py-16">
            <Spinner className="h-8 w-8" />
          </div>
        ) : isError ? (
          <div className="p-5">
            <ErrorBanner message="Unable to load withdrawals. Please refresh and try again." />
          </div>
        ) : withdrawals.length === 0 ? (
          <div className="p-5">
            <EmptyState
              title="No withdrawal requests found"
              description="There are no requests matching this status filter."
            />
          </div>
        ) : (
          <div className="divide-y divide-[#24372b]">
            {withdrawals.map((withdrawal) => {
              const isSimulation =
                withdrawal.provider_transaction_id?.startsWith("DEV-");

              return (
                <article
                  key={withdrawal.id}
                  className="p-5 transition-colors hover:bg-[#142019]/70 sm:p-6"
                >
                  <div className="flex flex-col gap-5">
                    <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
                      <div>
                        <div className="flex flex-wrap items-center gap-2">
                          <h3 className="text-2xl font-bold tracking-tight text-white">
                            ${Number(withdrawal.amount || 0).toFixed(2)}
                          </h3>
                          <Badge tone={statusTone(withdrawal.status)}>
                            {formatLabel(withdrawal.status)}
                          </Badge>
                          {isSimulation && (
                            <Badge tone="warning">Development simulation</Badge>
                          )}
                        </div>
                        <p className="mt-2 break-all text-sm font-medium text-[#c3d2c8]">
                          {withdrawal.user_email}
                        </p>
                        <p className="mt-1 text-xs text-[#718579]">
                          Request ID: {withdrawal.id}
                        </p>
                      </div>

                      <div className="rounded-xl border border-[#2a4033] bg-[#151f19] px-4 py-3 sm:min-w-40">
                        <p className="text-[10px] font-semibold uppercase tracking-wider text-[#718579]">
                          Destination type
                        </p>
                        <p className="mt-1 text-sm font-semibold text-emerald-300">
                          {formatLabel(withdrawal.destination_type)}
                        </p>
                      </div>
                    </div>

                    <div className="grid grid-cols-1 gap-3 md:grid-cols-2 xl:grid-cols-3">
                      <div className="rounded-xl border border-[#263c30] bg-[#0c130f] p-4">
                        <p className="text-[10px] font-semibold uppercase tracking-wider text-[#718579]">
                          Destination details
                        </p>
                        <div className="mt-3 space-y-2">
                          {Object.entries(withdrawal.destination_details ?? {}).length > 0 ? (
                            Object.entries(withdrawal.destination_details ?? {}).map(
                              ([key, value]) => (
                                <div
                                  key={key}
                                  className="flex flex-col gap-1 border-b border-[#1e3025] pb-2 last:border-0 last:pb-0"
                                >
                                  <span className="text-[10px] uppercase tracking-wider text-[#718579]">
                                    {formatLabel(key)}
                                  </span>
                                  <span className="break-all text-xs font-medium text-[#d5e2d9]">
                                    {value || "—"}
                                  </span>
                                </div>
                              ),
                            )
                          ) : (
                            <p className="text-xs text-[#82968a]">
                              No destination details available
                            </p>
                          )}
                        </div>
                      </div>

                      <div className="rounded-xl border border-[#263c30] bg-[#0c130f] p-4">
                        <p className="text-[10px] font-semibold uppercase tracking-wider text-[#718579]">
                          Request timeline
                        </p>
                        <div className="mt-3 space-y-3 text-xs">
                          <div>
                            <p className="text-[#718579]">Created</p>
                            <p className="mt-1 text-[#d5e2d9]">
                              {formatDate(withdrawal.created_at)}
                            </p>
                          </div>
                          <div>
                            <p className="text-[#718579]">Reviewed</p>
                            <p className="mt-1 text-[#d5e2d9]">
                              {formatDate(withdrawal.reviewed_at)}
                            </p>
                          </div>
                          <div>
                            <p className="text-[#718579]">Paid</p>
                            <p className="mt-1 text-[#d5e2d9]">
                              {formatDate(withdrawal.paid_at)}
                            </p>
                          </div>
                        </div>
                      </div>

                      <div className="rounded-xl border border-[#263c30] bg-[#0c130f] p-4">
                        <p className="text-[10px] font-semibold uppercase tracking-wider text-[#718579]">
                          Payment reference
                        </p>
                        <p className="mt-3 break-all text-xs font-medium text-[#d5e2d9]">
                          {withdrawal.provider_transaction_id || "Not available"}
                        </p>
                        {withdrawal.rejection_reason && (
                          <div className="mt-4 border-t border-[#263c30] pt-3">
                            <p className="text-[10px] font-semibold uppercase tracking-wider text-red-400">
                              Rejection reason
                            </p>
                            <p className="mt-1 break-words text-xs text-[#d5e2d9]">
                              {withdrawal.rejection_reason}
                            </p>
                          </div>
                        )}
                      </div>
                    </div>

                    {isSimulation && (
                      <div className="rounded-xl border border-amber-400/20 bg-amber-400/5 px-4 py-3 text-xs leading-5 text-amber-200">
                        This is a development payment simulation. The DEV
                        reference does not confirm that real money was
                        transferred.
                      </div>
                    )}

                    {(withdrawal.status === "PENDING" ||
                      withdrawal.status === "APPROVED") && (
                      <div className="flex flex-wrap items-center justify-between gap-3 border-t border-[#263c30] pt-4">
                        <p className="text-xs text-[#82968a]">
                          {withdrawal.status === "PENDING"
                            ? "Review this request before making a decision."
                            : "This request is approved and can be sent for payment processing."}
                        </p>

                        <div className="flex flex-wrap gap-2">
                          {withdrawal.status === "PENDING" && (
                            <>
                              <Button
                                variant="danger"
                                disabled={mutationPending}
                                isLoading={reject.isPending}
                                onClick={() => onReject(withdrawal.id)}
                                className="!bg-red-500/10 !text-red-300 hover:!bg-red-500/20"
                              >
                                Reject
                              </Button>
                              <Button
                                disabled={mutationPending}
                                isLoading={approve.isPending}
                                onClick={() => approve.mutate(withdrawal.id)}
                                className="!bg-emerald-500 !text-[#06130b] hover:!bg-emerald-400"
                              >
                                Approve request
                              </Button>
                            </>
                          )}

                          {withdrawal.status === "APPROVED" && (
                            <Button
                              disabled={mutationPending}
                              isLoading={process.isPending}
                              onClick={() => process.mutate(withdrawal.id)}
                              className="!bg-emerald-500 !text-[#06130b] hover:!bg-emerald-400"
                            >
                              Process payment
                            </Button>
                          )}
                        </div>
                      </div>
                    )}
                  </div>
                </article>
              );
            })}
          </div>
        )}
      </Card>

      <p className="text-xs leading-5 text-[#718579]">
        Payment processing follows the configured payment adapter. This page
        does not represent an admin Trust Wallet connection or blockchain
        signing interface.
      </p>
    </div>
  );
}
