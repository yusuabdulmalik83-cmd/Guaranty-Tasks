import { useAppKit, useAppKitAccount, useAppKitNetwork, useDisconnect } from "@reown/appkit/react";
import { bscTestnet } from "@reown/appkit/networks";
import { useBalance } from "wagmi";
import { useAdminWithdrawals } from "@/hooks/useAdmin";
import { Card, Spinner, ErrorBanner } from "@/components/ui/Misc";

function shortenAddress(value: string) {
  return `${value.slice(0, 8)}...${value.slice(-6)}`;
}

function StatCard({ label, value, detail }: { label: string; value: string | number; detail: string }) {
  return (
    <Card className="border border-[#263c30] bg-[#101914] p-5">
      <p className="text-xs font-semibold uppercase tracking-[0.15em] text-[#82968a]">{label}</p>
      <p className="mt-3 break-words text-2xl font-bold text-[#edf7f0]">{value}</p>
      <p className="mt-2 text-xs text-[#718579]">{detail}</p>
    </Card>
  );
}

export function AdminTreasuryPage() {
  const { open } = useAppKit();
  const { address, isConnected } = useAppKitAccount();
  const { caipNetwork, chainId, switchNetwork } = useAppKitNetwork();
  const { disconnect } = useDisconnect();

  const balance = useBalance({
    address: address as `0x${string}` | undefined,
    query: { enabled: Boolean(address) },
  });

  const approvedQuery = useAdminWithdrawals("APPROVED");
  const processingQuery = useAdminWithdrawals("PROCESSING");

  const approved = approvedQuery.data?.results ?? [];
  const processing = processingQuery.data?.results ?? [];
  const isTestnet = Number(chainId) === 97;

  return (
    <div className="space-y-7 pb-10">
      <section className="relative overflow-hidden rounded-3xl border border-[#31513c] bg-gradient-to-br from-[#14271b] via-[#101b15] to-[#17180f] p-6 sm:p-8">
        <div className="pointer-events-none absolute -right-16 -top-20 h-64 w-64 rounded-full bg-emerald-500/10 blur-3xl" />
        <div className="pointer-events-none absolute -bottom-24 right-1/4 h-48 w-48 rounded-full bg-amber-400/10 blur-3xl" />
        <div className="relative">
          <p className="text-xs font-bold uppercase tracking-[0.2em] text-emerald-400">Finance · Web3 treasury</p>
          <h1 className="mt-3 text-2xl font-bold text-white sm:text-3xl">Admin Treasury Wallet</h1>
          <p className="mt-3 max-w-2xl text-sm leading-6 text-[#a5b8aa]">
            Connect an authorized treasury wallet, inspect its network and native balance,
            and monitor approved platform withdrawals.
          </p>
          <div className="mt-5 inline-flex items-center gap-2 rounded-full border border-amber-400/20 bg-amber-400/10 px-3 py-2 text-xs font-semibold text-amber-300">
            <span className="h-2 w-2 rounded-full bg-amber-400" />
            Treasury address not yet verified
          </div>
        </div>
      </section>

      <section className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard label="Wallet connection" value={isConnected ? "Connected" : "Disconnected"} detail="Admin wallet session" />
        <StatCard label="Native balance" value={isConnected ? (balance.isLoading ? "Loading..." : `${Number(balance.data?.formatted ?? 0).toFixed(5)} ${balance.data?.symbol ?? "BNB"}`) : "—"} detail="Live connected-wallet balance" />
        <StatCard label="Approved withdrawals" value={approved.length} detail="Awaiting payout execution" />
        <StatCard label="Processing" value={processing.length} detail="Payment status under review" />
      </section>

      <Card className="border border-[#263c30] bg-[#101713] p-5 sm:p-6">
        <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <p className="text-xs font-bold uppercase tracking-[0.16em] text-emerald-400">Wallet connection</p>
            <h2 className="mt-2 text-lg font-bold text-white">Trust Wallet / WalletConnect</h2>
            <p className="mt-1 text-sm text-[#82968a]">Connect using the existing secure wallet provider.</p>
          </div>
          {isConnected ? (
            <button onClick={() => disconnect()} className="rounded-xl border border-red-400/30 px-4 py-2.5 text-sm font-semibold text-red-300 hover:bg-red-400/10">
              Disconnect
            </button>
          ) : (
            <button onClick={() => open()} className="rounded-xl bg-emerald-500 px-5 py-3 text-sm font-bold text-[#07130c] hover:bg-emerald-400">
              Connect Treasury Wallet
            </button>
          )}
        </div>

        {isConnected && address && (
          <div className="mt-5 grid gap-4 rounded-2xl border border-[#263c30] bg-black/20 p-4 sm:grid-cols-2">
            <div>
              <p className="text-xs text-[#82968a]">Connected address</p>
              <p className="mt-2 break-all font-mono text-sm text-white">{address}</p>
              <p className="mt-1 text-xs text-[#82968a]">{shortenAddress(address)}</p>
            </div>
            <div>
              <p className="text-xs text-[#82968a]">Connected network</p>
              <p className="mt-2 text-sm font-semibold text-white">{caipNetwork?.name ?? "Unknown network"}</p>
              <p className={`mt-2 text-xs ${isTestnet ? "text-emerald-400" : "text-amber-300"}`}>
                {isTestnet ? "BNB Smart Chain Testnet · Chain 97" : "Wrong network · Testnet required"}
              </p>
              {!isTestnet && (
                <button onClick={() => switchNetwork(bscTestnet)} className="mt-3 rounded-lg border border-emerald-500/30 px-3 py-2 text-xs font-semibold text-emerald-300">
                  Switch to BNB Testnet
                </button>
              )}
              {balance.isError && <p className="mt-2 text-xs text-red-300">Unable to read wallet balance.</p>}
            </div>
          </div>
        )}
        <p className="mt-4 text-xs leading-5 text-[#82968a]">
          A connected admin wallet is not automatically the verified platform treasury. No private key or recovery phrase is requested or stored by this page.
        </p>
      </Card>

      <Card className="border border-amber-400/20 bg-[#151810] p-5">
        <p className="text-xs font-bold uppercase tracking-[0.16em] text-amber-300">Payout protection</p>
        <h2 className="mt-2 text-lg font-bold text-white">On-chain payouts are currently disabled</h2>
        <p className="mt-2 text-sm leading-6 text-[#a5b8aa]">
          Real payouts require a verified treasury address, an approved crypto token and conversion policy,
          plus backend blockchain transaction and receipt verification. Connecting a wallet alone cannot
          approve or pay a withdrawal.
        </p>
      </Card>

      <section className="grid gap-5 xl:grid-cols-2">
        <Card className="border border-[#263c30] bg-[#101713] p-5">
          <h2 className="text-lg font-bold text-white">Approved withdrawals</h2>
          <p className="mt-1 text-xs text-[#82968a]">Requests awaiting a verified payout process</p>
          {approvedQuery.isLoading ? <div className="flex justify-center py-8"><Spinner /></div> :
            approvedQuery.isError ? <div className="mt-4"><ErrorBanner message="Unable to load approved withdrawals." /></div> :
            approved.length === 0 ? <p className="py-8 text-center text-sm text-[#82968a]">No approved withdrawals found.</p> :
            <div className="mt-4 space-y-3">
              {approved.map((item) => (
                <div key={item.id} className="rounded-xl border border-[#263c30] bg-black/20 p-4">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <span className="text-sm font-semibold text-white">{item.user_email}</span>
                    <span className="rounded-full bg-emerald-400/10 px-3 py-1 text-xs font-bold text-emerald-300">APPROVED</span>
                  </div>
                  <p className="mt-2 text-lg font-bold text-white">{item.amount}</p>
                  <p className="mt-1 text-xs text-[#82968a]">{item.destination_type.replace(/_/g, " ")}</p>
                  <p className="mt-2 break-all text-xs text-[#718579]">Withdrawal ID: {item.id}</p>
                </div>
              ))}
            </div>
          }
        </Card>

        <Card className="border border-[#263c30] bg-[#101713] p-5">
          <h2 className="text-lg font-bold text-white">Processing history</h2>
          <p className="mt-1 text-xs text-[#82968a]">Withdrawals currently marked as processing</p>
          {processingQuery.isLoading ? <div className="flex justify-center py-8"><Spinner /></div> :
            processingQuery.isError ? <div className="mt-4"><ErrorBanner message="Unable to load processing withdrawals." /></div> :
            processing.length === 0 ? <p className="py-8 text-center text-sm text-[#82968a]">No processing withdrawals found.</p> :
            <div className="mt-4 space-y-3">
              {processing.map((item) => (
                <div key={item.id} className="rounded-xl border border-[#263c30] bg-black/20 p-4">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <span className="text-sm font-semibold text-white">{item.user_email}</span>
                    <span className="rounded-full bg-sky-400/10 px-3 py-1 text-xs font-bold text-sky-300">PROCESSING</span>
                  </div>
                  <p className="mt-2 text-lg font-bold text-white">{item.amount}</p>
                  <p className="mt-1 break-all text-xs text-[#82968a]">{item.provider_transaction_id || "No transaction reference"}</p>
                  <p className="mt-2 break-all text-xs text-[#718579]">Withdrawal ID: {item.id}</p>
                </div>
              ))}
            </div>
          }
        </Card>
      </section>
    </div>
  );
}
