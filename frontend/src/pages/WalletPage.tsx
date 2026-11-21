import { zodResolver } from "@hookform/resolvers/zod";
import { useState } from "react";
import { useForm } from "react-hook-form";

import { ApiError } from "@/lib/api";
import { Button } from "@/components/ui/Button";
import { Input } from "@/components/ui/Input";
import { Select } from "@/components/ui/FormControls";
import { Badge, Card, EmptyState, ErrorBanner, Spinner, statusTone } from "@/components/ui/Misc";
import { useWalletSummary, useWalletTransactions } from "@/hooks/useWallet";
import { useCancelWithdrawal, useRequestWithdrawal, useWithdrawals } from "@/hooks/useWithdrawals";
import { withdrawalSchema, type WithdrawalFormValues } from "@/schemas/tasks";

function WithdrawalForm() {
  const requestWithdrawal = useRequestWithdrawal();
  const [serverError, setServerError] = useState<string | null>(null);
  const [success, setSuccess] = useState(false);

  const {
    register,
    handleSubmit,
    watch,
    reset,
    formState: { errors, isSubmitting },
  } = useForm<WithdrawalFormValues>({
    resolver: zodResolver(withdrawalSchema),
    defaultValues: { destination_type: "PAYPAL" },
  });
  const destinationType = watch("destination_type");

  const onSubmit = async (values: WithdrawalFormValues) => {
    setServerError(null);
    setSuccess(false);
    const destination_details: Record<string, string> = {};
    if (values.destination_type === "PAYPAL") destination_details.paypal_email = values.paypal_email || "";
    if (values.destination_type === "BANK_TRANSFER") {
      destination_details.account_number = values.account_number || "";
      destination_details.bank_code = values.bank_code || "";
    }
    if (values.destination_type === "MOBILE_MONEY") destination_details.phone_number = values.phone_number || "";

    try {
      await requestWithdrawal.mutateAsync({
        amount: Number(values.amount),
        destination_type: values.destination_type,
        destination_details,
      });
      setSuccess(true);
      reset({ destination_type: values.destination_type });
    } catch (err) {
      setServerError(err instanceof ApiError ? err.message : "Couldn't submit your withdrawal request.");
    }
  };

  return (
    <Card>
      <p className="mb-3 font-medium text-ink-900">Request a withdrawal</p>
      <form onSubmit={handleSubmit(onSubmit)} className="flex flex-col gap-3">
        {serverError && <ErrorBanner message={serverError} />}
        {success && <p className="text-sm text-brand-700">Withdrawal requested — awaiting review.</p>}
        <Input label="Amount (min $10)" inputMode="decimal" error={errors.amount?.message} {...register("amount")} />
        <Select label="Destination" {...register("destination_type")}>
          <option value="PAYPAL">PayPal</option>
          <option value="BANK_TRANSFER">Bank Transfer</option>
          <option value="MOBILE_MONEY">Mobile Money</option>
        </Select>
        {destinationType === "PAYPAL" && (
          <Input label="PayPal email" type="email" error={errors.paypal_email?.message} {...register("paypal_email")} />
        )}
        {destinationType === "BANK_TRANSFER" && (
          <>
            <Input label="Account number" error={errors.account_number?.message} {...register("account_number")} />
            <Input label="Bank code" error={errors.bank_code?.message} {...register("bank_code")} />
          </>
        )}
        {destinationType === "MOBILE_MONEY" && (
          <Input label="Phone number" error={errors.phone_number?.message} {...register("phone_number")} />
        )}
        <Button type="submit" isLoading={isSubmitting}>
          Request withdrawal
        </Button>
      </form>
    </Card>
  );
}

function WithdrawalHistory() {
  const { data, isLoading } = useWithdrawals();
  const cancelWithdrawal = useCancelWithdrawal();

  if (isLoading) return <Spinner />;
  const withdrawals = data?.results ?? [];
  if (withdrawals.length === 0) return <EmptyState title="No withdrawals yet" />;

  return (
    <div className="flex flex-col gap-2">
      {withdrawals.map((w) => (
        <Card key={w.id} className="flex items-center justify-between">
          <div>
            <p className="font-medium text-ink-900">${w.amount}</p>
            <p className="text-xs text-ink-400">{new Date(w.created_at).toLocaleDateString()}</p>
          </div>
          <div className="flex items-center gap-2">
            <Badge tone={statusTone(w.status)}>{w.status}</Badge>
            {w.status === "PENDING" && (
              <Button variant="ghost" onClick={() => cancelWithdrawal.mutate(w.id)}>
                Cancel
              </Button>
            )}
          </div>
        </Card>
      ))}
    </div>
  );
}

export function WalletPage() {
  const { data: summary, isLoading: summaryLoading } = useWalletSummary();
  const { data: transactions, isLoading: txLoading } = useWalletTransactions();

  return (
    <div className="flex flex-col gap-6">
      <h1 className="text-xl font-semibold text-ink-900">Wallet</h1>

      {summaryLoading ? (
        <Spinner />
      ) : (
        <div className="grid grid-cols-3 gap-3">
          <Card>
            <p className="text-sm text-ink-500">Balance</p>
            <p className="mt-1 text-xl font-semibold text-ink-900">${summary?.balance}</p>
          </Card>
          <Card>
            <p className="text-sm text-ink-500">Total earned</p>
            <p className="mt-1 text-xl font-semibold text-ink-900">${summary?.total_earned}</p>
          </Card>
          <Card>
            <p className="text-sm text-ink-500">Pending</p>
            <p className="mt-1 text-xl font-semibold text-ink-900">${summary?.pending_rewards}</p>
          </Card>
        </div>
      )}

      <WithdrawalForm />

      <div>
        <h2 className="mb-2 text-sm font-semibold uppercase text-ink-400">Withdrawal history</h2>
        <WithdrawalHistory />
      </div>

      <div>
        <h2 className="mb-2 text-sm font-semibold uppercase text-ink-400">Recent transactions</h2>
        {txLoading ? (
          <Spinner />
        ) : transactions && transactions.results.length > 0 ? (
          <div className="flex flex-col gap-2">
            {transactions.results.map((t) => (
              <Card key={t.id} className="flex items-center justify-between">
                <div>
                  <p className="text-sm font-medium text-ink-900">{t.description || t.transaction_type}</p>
                  <p className="text-xs text-ink-400">{new Date(t.created_at).toLocaleDateString()}</p>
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
