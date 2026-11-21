import { zodResolver } from "@hookform/resolvers/zod";
import { useState } from "react";
import { useForm } from "react-hook-form";

import { ApiError } from "@/lib/api";
import { Button } from "@/components/ui/Button";
import { Input } from "@/components/ui/Input";
import { Card, EmptyState, ErrorBanner, Spinner } from "@/components/ui/Misc";
import { useAdjustBalance, useAdminWalletTransactions } from "@/hooks/useAdmin";
import { adjustBalanceSchema, type AdjustBalanceFormValues } from "@/schemas/admin";

function AdjustBalanceForm() {
  const adjustBalance = useAdjustBalance();
  const [serverError, setServerError] = useState<string | null>(null);
  const [success, setSuccess] = useState(false);

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors, isSubmitting },
  } = useForm<AdjustBalanceFormValues>({ resolver: zodResolver(adjustBalanceSchema) });

  const onSubmit = async (values: AdjustBalanceFormValues) => {
    setServerError(null);
    setSuccess(false);
    try {
      await adjustBalance.mutateAsync(values);
      setSuccess(true);
      reset();
    } catch (err) {
      setServerError(err instanceof ApiError ? err.message : "Couldn't adjust this balance.");
    }
  };

  return (
    <Card>
      <p className="mb-3 font-medium text-ink-900">Manual balance adjustment</p>
      <p className="mb-3 text-xs text-ink-500">
        Always creates a ledgered ADMIN_ADJUSTMENT transaction — never a raw balance edit. Use a negative amount to debit.
      </p>
      <form onSubmit={handleSubmit(onSubmit)} className="grid gap-3 md:grid-cols-3">
        {serverError && <ErrorBanner message={serverError} />}
        {success && <p className="col-span-full text-sm text-brand-700">Adjustment applied.</p>}
        <Input label="User ID" error={errors.user_id?.message} {...register("user_id")} />
        <Input label="Amount (+/-)" error={errors.amount?.message} {...register("amount")} />
        <Input label="Reason" error={errors.reason?.message} {...register("reason")} />
        <Button type="submit" isLoading={isSubmitting} className="md:col-span-3">
          Apply adjustment
        </Button>
      </form>
    </Card>
  );
}

export function AdminWalletPage() {
  const { data, isLoading } = useAdminWalletTransactions();

  return (
    <div className="flex flex-col gap-6">
      <h1 className="text-xl font-semibold text-ink-900">Wallet</h1>

      <AdjustBalanceForm />

      <div>
        <h2 className="mb-2 text-sm font-semibold uppercase text-ink-400">All transactions</h2>
        {isLoading ? (
          <Spinner />
        ) : data && data.results.length > 0 ? (
          <div className="flex flex-col gap-2">
            {data.results.map((t) => (
              <Card key={t.id} className="flex items-center justify-between">
                <div>
                  <p className="text-sm font-medium text-ink-900">{t.transaction_type}</p>
                  <p className="text-xs text-ink-400">{t.description}</p>
                </div>
                <p className={`font-semibold ${Number(t.amount) >= 0 ? "text-brand-700" : "text-red-600"}`}>
                  {Number(t.amount) >= 0 ? "+" : ""}
                  {t.amount}
                </p>
              </Card>
            ))}
          </div>
        ) : (
          <EmptyState title="No transactions yet" />
        )}
      </div>
    </div>
  );
}
