import client from '@/api/client';

// Partner rewards. The server answers 404 on every route while PARTNER_REWARDS_ENABLED is off.
export interface MyReward {
  id: number;
  partner: string;
  status: 'pending' | 'claimed' | 'expired' | 'cancelled';
  qualifier_type: string;
  qualifier_id: number | null;
  milestone_met: boolean;
  expires_at: string | null;
  claimed_at: string | null;
  voucher_code: string;
}

export interface AdminClaim {
  id: number;
  user_id: number;
  user_email: string;
  partner: string;
  voucher_code: string;
  qualifier_type: string;
  qualifier_id: number | null;
  claimed_at: string;
}

export interface ClaimFilters {
  reward?: string;
  user?: string;
  date_from?: string;
  date_to?: string;
}

export const partnerRewardsApi = {
  mine: () => client.get<{ results: MyReward[] }>('/payments/partner-rewards/'),
  claim: (id: number) => client.post<MyReward>(`/payments/partner-rewards/${id}/claim/`),
  adminClaims: (filters: ClaimFilters = {}) => {
    const params = Object.fromEntries(Object.entries(filters).filter(([, v]) => v)) as Record<string, string>;
    return client.get<{ results: AdminClaim[] }>('/payments/admin/partner-rewards/claims/', { params });
  },
};

/** The stable refusal code of a failed claim, or '' when there is none. */
export const claimErrorCode = (err: unknown): string => {
  const code = (err as { response?: { data?: { code?: unknown } } })?.response?.data?.code;
  return typeof code === 'string' ? code : '';
};
