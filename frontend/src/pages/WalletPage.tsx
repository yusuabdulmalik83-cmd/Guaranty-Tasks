import { zodResolver } from "@hookform/resolvers/zod";
import { useState } from "react";
import {
  useAppKit,
  useAppKitAccount,
  useAppKitNetwork,
  useDisconnect,
} from "@reown/appkit/react";
import { bscTestnet } from "@reown/appkit/networks";
import { useForm } from "react-hook-form";

import { ApiError } from "@/lib/api";
import { Button } from "@/components/ui/Button";
import { Input } from "@/components/ui/Input";
import { Select } from "@/components/ui/FormControls";
import {
  Badge,
  Card,
  EmptyState,
  ErrorBanner,
  Spinner,
  statusTone,
} from "@/components/ui/Misc";
import { useWalletSummary, useWalletTransactions } from "@/hooks/useWallet";
import {
  useCancelWithdrawal,
  useRequestWithdrawal,
  useWithdrawals,
} from "@/hooks/useWithdrawals";
import {
  withdrawalSchema,
  type WithdrawalFormValues,
} from "@/schemas/tasks";


function WalletConnection() {
  const { open } = useAppKit();
  const { address, isConnected } = useAppKitAccount();
  const { caipNetwork, chainId, switchNetwork } = useAppKitNetwork();
  const { disconnect } = useDisconnect();

  const isBscTestnet = Number(chainId) === 97;

  return (
    <Card className="flex flex-col gap-4 border-[#00d084]/30 bg-gradient-to-br from-[#103c2b] to-[#101713]">
      <div>
        <p className="text-xs font-bold uppercase tracking-[0.2em] text-[#00d084]">
          Web3 Wallet
        </p>
        <h2 className="mt-2 text-lg font-bold text-white">
          Trust Wallet Connection
        </h2>
        <p className="mt-1 text-sm text-[#b5c9bd]">
          Connect your wallet securely. Never share your recovery phrase or private key.
        </p>
      </div>

      {isConnected && address ? (
        <>
          <div className="rounded-xl border border-white/10 bg-black/20 p-4">
            <p className="text-xs text-[#91a198]">Connected address</p>
            <p className="mt-2 break-all font-mono text-sm text-white">
              {address}
            </p>
            <p className="mt-3 text-xs text-[#91a198]">Network</p>
            <p className="mt-1 text-sm font-semibold text-white">
              {caipNetwork?.name ?? "Unknown network"}
            </p>
            <p className={`mt-2 text-xs ${isBscTestnet ? "text-[#00d084]" : "text-[#e8bd55]"}`}>
              {isBscTestnet ? "BNB Smart Chain Testnet connected" : "Please switch to BNB Smart Chain Testnet"}
            </p>
          </div>

          {!isBscTestnet && (
            <Button onClick={() => switchNetwork(bscTestnet)}>
              Switch to BNB Testnet
            </Button>
          )}

          <Button variant="ghost" onClick={() => disconnect()}>
            Disconnect Wallet
          </Button>
        </>
      ) : (
        <Button onClick={() => open()}>
          Connect Wallet
        </Button>
      )}

      <p className="text-xs text-[#91a198]">
        Test network only. Connecting a wallet does not make a deposit or withdrawal.
      </p>
    </Card>
  );
}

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

    if (values.destination_type === "PAYPAL") {
      destination_details.paypal_email = values.paypal_email || "";
    }

    if (values.destination_type === "BANK_TRANSFER") {
      destination_details.account_number = values.account_number || "";
      destination_details.bank_code = values.bank_code || "";
    }

    if (values.destination_type === "MOBILE_MONEY") {
      destination_details.phone_number = values.phone_number || "";
    }

    try {
      await requestWithdrawal.mutateAsync({
        amount: Number(values.amount),
        destination_type: values.destination_type,
        destination_details,
      });

      setSuccess(true);
      reset({ destination_type: values.destination_type });
    } catch (err) {
      setServerError(
        err instanceof ApiError
          ? err.message
          : "Couldn't submit your withdrawal request."
      );
    }
  };

  return (
    <Card className="flex flex-col gap-5">
      <div>
        <p className="text-xs font-bold uppercase tracking-[0.2em] text-[#00d084]">
          Withdraw funds
        </p>
        <h2 className="mt-2 text-lg font-bold text-white">
          Request a Withdrawal
        </h2>
        <p className="mt-1 text-sm text-[#91a198]">
          Submit your withdrawal details for administrator review.
        </p>
      </div>

      <form onSubmit={handleSubmit(onSubmit)} className="flex flex-col gap-4">
        {serverError && <ErrorBanner message={serverError} />}

        {success && (
          <p className="rounded-xl border border-emerald-500/30 bg-emerald-500/10 px-4 py-3 text-sm text-emerald-400">
            Withdrawal requested successfully — awaiting review.
          </p>
        )}

        <Input
          label="Amount (min $10)"
          inputMode="decimal"
          error={errors.amount?.message}
          {...register("amount")}
        />

        <Select label="Destination" {...register("destination_type")}>
          <option value="PAYPAL">PayPal</option>
          <option value="BANK_TRANSFER">Bank Transfer</option>
          <option value="MOBILE_MONEY">Mobile Money</option>
        </Select>

        {destinationType === "PAYPAL" && (
          <Input
            label="PayPal email"
            type="email"
            error={errors.paypal_email?.message}
            {...register("paypal_email")}
          />
        )}

        {destinationType === "BANK_TRANSFER" && (
          <>
            <Input
              label="Account number"
              error={errors.account_number?.message}
              {...register("account_number")}
            />
            <Input
              label="Bank code"
              error={errors.bank_code?.message}
              {...register("bank_code")}
            />
          </>
        )}

        {destinationType === "MOBILE_MONEY" && (
          <Input
            label="Phone number"
            error={errors.phone_number?.message}
            {...register("phone_number")}
          />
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

  if (withdrawals.length === 0) {
    return <EmptyState title="No withdrawals yet" />;
  }

  return (
    <div className="flex flex-col gap-3">
      {withdrawals.map((w) => (
        <Card
          key={w.id}
          className="flex flex-wrap items-center justify-between gap-3"
        >
          <div>
            <p className="text-lg font-bold text-white">${w.amount}</p>
            <p className="mt-1 text-xs text-[#91a198]">
              {new Date(w.created_at).toLocaleDateString()}
            </p>
          </div>

          <div className="flex items-center gap-2">
            <Badge tone={statusTone(w.status)}>{w.status}</Badge>

            {w.status === "PENDING" && (
              <Button
                variant="ghost"
                onClick={() => cancelWithdrawal.mutate(w.id)}
              >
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
  const { data: transactions, isLoading: txLoading } =
    useWalletTransactions();

  return (
    <div className="flex flex-col gap-6">
      <div>
        <p className="text-xs font-bold uppercase tracking-[0.2em] text-[#00d084]">
          Your finances
        </p>
        <h1 className="mt-2 text-2xl font-extrabold tracking-tight text-white">
          My Wallet
        </h1>
        <p className="mt-1 text-sm text-[#91a198]">
          Track your earnings, rewards and withdrawals.
        </p>
      </div>

      <WalletConnection />\n\n      {summaryLoading ? (
        <Spinner />
      ) : (
        <div className="grid gap-3 sm:grid-cols-3">
          <Card className="border-[#00d084]/30 bg-gradient-to-br from-[#103c2b] to-[#101713]">
            <p className="text-sm font-medium text-[#b5c9bd]">Available Balance</p>
            <p className="mt-3 text-2xl font-extrabold text-[#00d084]">
              ${summary?.balance ?? "0.00"}
            </p>
          </Card>

          <Card>
            <p className="text-sm font-medium text-[#91a198]">Total Earned</p>
            <p className="mt-3 text-2xl font-extrabold text-white">
              ${summary?.total_earned ?? "0.00"}
            </p>
          </Card>

          <Card>
            <p className="text-sm font-medium text-[#91a198]">Pending Rewards</p>
            <p className="mt-3 text-2xl font-extrabold text-[#e8bd55]">
              ${summary?.pending_rewards ?? "0.00"}
            </p>
          </Card>
        </div>
      )}

      <WithdrawalForm />

      <section className="flex flex-col gap-3">
        <div>
          <h2 className="text-lg font-bold text-white">
            Withdrawal History
          </h2>
          <p className="mt-1 text-xs text-[#91a198]">
            Check the status of your withdrawal requests.
          </p>
        </div>
        <WithdrawalHistory />
      </section>

      <section className="flex flex-col gap-3">
        <div>
          <h2 className="text-lg font-bold text-white">
            Recent Transactions
          </h2>
          <p className="mt-1 text-xs text-[#91a198]">
            Your latest wallet activities.
          </p>
        </div>

        {txLoading ? (
          <Spinner />
        ) : transactions && transactions.results.length > 0 ? (
          <div className="flex flex-col gap-3">
            {transactions.results.map((t) => (
              <Card
                key={t.id}
                className="flex flex-wrap items-center justify-between gap-3"
              >
                <div className="min-w-0">
                  <p className="text-sm font-semibold text-white">
                    {t.description || t.transaction_type}
                  </p>
                  <p className="mt-1 text-xs text-[#91a198]">
                    {new Date(t.created_at).toLocaleDateString()}
                  </p>
                </div>

                <p
                  className={`font-bold ${
                    Number(t.amount) >= 0
                      ? "text-[#00d084]"
                      : "text-red-400"
                  }`}
                >
                  {Number(t.amount) >= 0 ? "+" : ""}
                  {t.amount}
                </p>
              </Card>
            ))}
          </div>
        ) : (
          <EmptyState title="No transactions yet" />
        )}
      </section>
    </div>
  );
}
