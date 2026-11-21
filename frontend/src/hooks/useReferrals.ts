import { useQuery } from "@tanstack/react-query";

import { api } from "@/lib/api";
import type { Paginated, Referral, ReferralSummary } from "@/types";

export function useReferralSummary() {
  return useQuery({
    queryKey: ["referral-summary"],
    queryFn: () => api.get<ReferralSummary>("/referrals/summary/"),
  });
}

export function useReferralList() {
  return useQuery({
    queryKey: ["referrals"],
    queryFn: () => api.get<Paginated<Referral>>("/referrals/"),
  });
}
