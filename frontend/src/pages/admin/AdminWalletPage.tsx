import { zodResolver } from "@hookform/resolvers/zod";
import { useState } from "react";
import { useForm } from "react-hook-form";

import { ApiError } from "@/lib/api";
import { Button } from "@/components/ui/Button";
import { Input } from "@/components/ui/Input";
import {
  EmptyState,
  ErrorBanner,
  Spinner,
} from "@/components/ui/Misc";
import {
  useAdjustBalance,
  useAdminWalletTransactions,
} from "@/hooks/useAdmin";
import {
  adjustBalanceSchema,
  type AdjustBalanceFormValues,
} from "@/schemas/admin";

function formatDate(value: string) {
  const date = new Date(value);
  return Number.isNaN(date.getTime())
    ? "Date unavailable"
    : date.toLocaleString();
}

function Metric({
  label,
  value,
  note,
  tone,
}: {
  label: string;
  value: number;
  note: string;
  tone: "gold" | "green" | "red";
}) {
  const styles = {
    gold: "border-amber-400/20 bg-amber-400/10 text-amber-300",
    green: "border-emerald-400/20 bg-emerald-400/10 text-emerald-300",
    red: "border-rose-400/20 bg-rose-400/10 text-rose-300",
  };

  return (
    <div className="rounded-2xl border border-white/[0.07] bg-[#101713] p-5">
      <div className="flex items-center justify-between gap-2">
        <p className="text-sm text-slate-400">{label}</p>
        <span className={`rounded-lg border px-2.5 py-1 text-[11px] font-semibold ${styles[tone]}`}>
          {note}
        </span>
      </div>
      <p className="mt-4 text-3xl font-bold tracking-tight text-white">
        {value.toLocaleString()}
      </p>
    </div>
  );
}

function AdjustBalanceForm() {
  const adjustBalance = useAdjustBalance();
  const [serverError, setServerError] = useState<string | null>(null);
  const [success, setSuccess] = useState(false);

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors, isSubmitting },
  } = useForm<AdjustBalanceFormValues>({
    resolver: zodResolver(adjustBalanceSchema),
  });

  const onSubmit = async (values: AdjustBalanceFormValues) => {
    setServerError(null);
    setSuccess(false);

    try {
      await adjustBalance.mutateAsync(values);
      setSuccess(true);
      reset();
    } catch (err) {
      setServerError(
        err instanceof ApiError
          ? err.message
          : "Couldn't adjust this balance."
      );
    }
  };

  return (
    <section className="overflow-hidden rounded-2xl border border-white/[0.07] bg-[#101713]">
      <div className="border-b border-white/[0.07] p-5 md:p-6">
        <div className="flex items-start gap-3">
          <div className="flex h-12 w-12 shrink-0 items-center justify-center rounded-2xl border border-emerald-400/20 bg-emerald-400/10 text-2xl font-bold text-emerald-400">
            +
          </div>
          <div>
            <p className="text-xs font-semibold uppercase tracking-[0.18em] text-emerald-400">
              Finance Control
            </p>
            <h2 className="mt-1 text-lg font-bold text-white">
              Manual Balance Adjustment
            </h2>
            <p className="mt-1 text-sm text-slate-400">
              Credit or debit a user's wallet through a recorded ledger transaction.
            </p>
          </div>
        </div>
      </div>

      <div className="p-5 md:p-6">
        <div className="mb-5 rounded-xl border border-amber-400/20 bg-amber-400/[0.06] p-4">
          <p className="text-sm font-semibold text-amber-300">
            Security notice
          </p>
          <p className="mt-1 text-xs leading-5 text-amber-100/70">
            Every adjustment creates an ADMIN_ADJUSTMENT ledger transaction.
            Never edit wallet balances directly. Use a negative amount to debit
            a user's wallet. Confirm the user ID, amount and reason before applying.
          </p>
        </div>

        <form
          onSubmit={handleSubmit(onSubmit)}
          className="grid gap-4 md:grid-cols-2"
        >
          {serverError && (
            <div className="md:col-span-2">
              <ErrorBanner message={serverError} />
            </div>
          )}

          {success && (
            <div className="rounded-xl border border-emerald-400/20 bg-emerald-400/10 px-4 py-3 text-sm text-emerald-300 md:col-span-2">
              Balance adjustment applied successfully. Transaction history has been refreshed.
            </div>
          )}

          <Input
            label="User ID"
            error={errors.user_id?.message}
            {...register("user_id")}
          />

          <Input
            label="Amount (+ credit / − debit)"
            error={errors.amount?.message}
            {...register("amount")}
          />

          <div className="md:col-span-2">
            <Input
              label="Reason for adjustment"
              error={errors.reason?.message}
              {...register("reason")}
            />
          </div>

          <div className="md:col-span-2">
            <Button
              type="submit"
              isLoading={isSubmitting}
              className="w-full sm:w-auto"
            >
              Apply balance adjustment
            </Button>
          </div>
        </form>
      </div>
    </section>
  );
}

export function AdminWalletPage() {
  const { data, isLoading, isError } = useAdminWalletTransactions();
  const transactions = data?.results ?? [];

  const creditCount = transactions.filter(
    (t) => Number(t.amount) >= 0
  ).length;

  const debitCount = transactions.filter(
    (t) => Number(t.amount) < 0
  ).length;

  return (
    <div className="min-h-screen space-y-7 bg-[#080d0a] pb-10 text-white">
      <section className="relative overflow-hidden rounded-3xl border border-emerald-400/20 bg-gradient-to-br from-[#123525] via-[#10251b] to-[#111711] p-6 md:p-8">
        <div className="pointer-events-none absolute -right-16 -top-20 h-64 w-64 rounded-full bg-emerald-400/10 blur-3xl" />
        <div className="relative">
          <span className="inline-flex rounded-full border border-amber-300/20 bg-black/20 px-3 py-1.5 text-xs font-semibold uppercase tracking-[0.18em] text-amber-300">
            Finance Management
          </span>
          <h1 className="mt-4 text-2xl font-bold tracking-tight md:text-3xl">
            Wallet Management
          </h1>
          <p className="mt-2 max-w-2xl text-sm leading-6 text-slate-300">
            Manage user wallet balance adjustments and monitor ledger transaction
            records with a clear financial audit trail.
          </p>
          <div className="mt-6 flex flex-wrap gap-3 text-xs text-slate-300">
            <span className="rounded-lg border border-white/10 bg-black/20 px-3 py-2">
              Ledger-based adjustments
            </span>
            <span className="rounded-lg border border-white/10 bg-black/20 px-3 py-2">
              Transaction monitoring
            </span>
          </div>
        </div>
      </section>

      <section className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        <Metric
          label="Total transactions"
          value={transactions.length}
          note="Current result"
          tone="gold"
        />
        <Metric
          label="Credits"
          value={creditCount}
          note="Positive amounts"
          tone="green"
        />
        <Metric
          label="Debits"
          value={debitCount}
          note="Negative amounts"
          tone="red"
        />
      </section>

      <AdjustBalanceForm />

      <section className="overflow-hidden rounded-2xl border border-white/[0.07] bg-[#101713]">
        <div className="border-b border-white/[0.07] p-5 md:p-6">
          <p className="text-xs font-semibold uppercase tracking-[0.18em] text-emerald-400">
            Financial Records
          </p>
          <h2 className="mt-1 text-lg font-bold text-white">
            Transaction History
          </h2>
          <p className="mt-1 text-sm text-slate-400">
            Review recorded wallet credits, debits and resulting balances.
          </p>
        </div>

        <div className="space-y-3 p-4 md:p-5">
          {isLoading && (
            <div className="flex justify-center py-14">
              <Spinner />
            </div>
          )}

          {isError && !isLoading && (
            <div className="rounded-xl border border-rose-400/20 bg-rose-400/5 p-5 text-sm text-rose-300">
              Unable to load wallet transactions. Please refresh and try again.
            </div>
          )}

          {!isLoading && !isError && transactions.length > 0 &&
            transactions.map((t) => {
              const isCredit = Number(t.amount) >= 0;

              return (
                <article
                  key={t.id}
                  className="rounded-2xl border border-white/[0.07] bg-[#0b120e] p-4 transition-colors hover:border-emerald-400/20 md:p-5"
                >
                  <div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
                    <div className="flex min-w-0 items-start gap-3">
                      <div
                        className={`flex h-11 w-11 shrink-0 items-center justify-center rounded-xl border text-xl font-bold ${
                          isCredit
                            ? "border-emerald-400/20 bg-emerald-400/10 text-emerald-400"
                            : "border-rose-400/20 bg-rose-400/10 text-rose-400"
                        }`}
                      >
                        {isCredit ? "+" : "−"}
                      </div>

                      <div className="min-w-0">
                        <div className="flex flex-wrap items-center gap-2">
                          <h3 className="break-all text-sm font-bold text-white">
                            {t.transaction_type}
                          </h3>
                          <span
                            className={`rounded-md px-2 py-1 text-[10px] font-bold uppercase tracking-wider ${
                              isCredit
                                ? "bg-emerald-400/10 text-emerald-300"
                                : "bg-rose-400/10 text-rose-300"
                            }`}
                          >
                            {isCredit ? "Credit" : "Debit"}
                          </span>
                        </div>
                        <p className="mt-2 break-words text-sm leading-5 text-slate-400">
                          {t.description}
                        </p>
                        <p className="mt-2 text-xs text-slate-500">
                          {formatDate(t.created_at)}
                        </p>
                      </div>
                    </div>

                    <div className="sm:text-right">
                      <p
                        className={`text-xl font-bold tabular-nums ${
                          isCredit ? "text-emerald-400" : "text-rose-400"
                        }`}
                      >
                        {isCredit ? "+" : ""}
                        {t.amount}
                      </p>
                      <p className="mt-1 text-[11px] uppercase tracking-wider text-slate-500">
                        Transaction amount
                      </p>
                    </div>
                  </div>

                  <div className="mt-4 flex flex-wrap items-center justify-between gap-2 rounded-xl border border-white/[0.06] bg-white/[0.02] px-4 py-3">
                    <span className="text-xs text-slate-400">
                      Balance after transaction
                    </span>
                    <span className="text-sm font-semibold tabular-nums text-white">
                      {t.balance_after}
                    </span>
                  </div>

                  <p className="mt-3 break-all text-[10px] text-slate-600">
                    Transaction ID: {t.id}
                  </p>
                </article>
              );
            })}

          {!isLoading && !isError && transactions.length === 0 && (
            <EmptyState
              title="No transactions yet"
              description="Wallet transactions will appear here after wallet activity is recorded."
            />
          )}
        </div>
      </section>

      <p className="text-center text-xs text-slate-500">
        Guaranty Tasks · Finance & Wallet Administration
      </p>
    </div>
  );
}
