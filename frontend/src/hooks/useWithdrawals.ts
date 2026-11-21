import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { api } from "@/lib/api";
import type { Paginated, Withdrawal } from "@/types";

export function useWithdrawals() {
  return useQuery({
    queryKey: ["withdrawals"],
    queryFn: () => api.get<Paginated<Withdrawal>>("/withdrawals/"),
  });
}

interface RequestWithdrawalPayload {
  amount: number;
  destination_type: "PAYPAL" | "BANK_TRANSFER" | "MOBILE_MONEY";
  destination_details: Record<string, string>;
}

export function useRequestWithdrawal() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (payload: RequestWithdrawalPayload) => api.post<Withdrawal>("/withdrawals/request/", payload),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["withdrawals"] });
      queryClient.invalidateQueries({ queryKey: ["wallet-summary"] });
    },
  });
}

export function useCancelWithdrawal() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (withdrawalId: string) => api.post<Withdrawal>(`/withdrawals/${withdrawalId}/cancel/`),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["withdrawals"] });
      queryClient.invalidateQueries({ queryKey: ["wallet-summary"] });
    },
  });
}
