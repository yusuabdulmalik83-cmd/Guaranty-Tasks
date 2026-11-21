import { useQuery } from "@tanstack/react-query";

import { api } from "@/lib/api";
import type { Paginated, WalletSummary, WalletTransaction } from "@/types";

export function useWalletSummary() {
  return useQuery({
    queryKey: ["wallet-summary"],
    queryFn: () => api.get<WalletSummary>("/wallet/"),
  });
}

export function useWalletTransactions() {
  return useQuery({
    queryKey: ["wallet-transactions"],
    queryFn: () => api.get<Paginated<WalletTransaction>>("/wallet/transactions/"),
  });
}
