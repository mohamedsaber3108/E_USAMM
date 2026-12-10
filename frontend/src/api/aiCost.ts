// AI Cost Control Center (AI-COST-C): typed client for the limits API (part A) and the report API (part B).
import client from './client';

const B = '/admin/ai-control';

export const LEVELS = ['global', 'feature', 'package', 'user', 'cohort', 'program'] as const;
export type LimitLevel = (typeof LEVELS)[number] | 'org';
export type LimitMetric = 'cost_usd' | 'tokens' | 'messages';
export type LimitPeriod = 'day' | 'month' | 'custom';
export type LimitAction = 'hard_stop' | 'fallback_cheaper' | 'alert_only';
export type OverrideType = '' | 'raise' | 'lower' | 'block' | 'unlimited';

export interface LimitRow {
  id: number;
  level: LimitLevel;
  target: string;
  feature_group: string;
  metric: LimitMetric;
  amount: string;
  period: LimitPeriod;
  period_start: string | null;
  period_end: string | null;
  thresholds: number[];
  action_at_100: LimitAction;
  active_from: string | null;
  active_to: string | null;
  override_type: OverrideType;
  enabled: boolean;
  updated_at: string;
}

export interface FeatureGroup {
  id: number;
  key: string;
  name_en: string;
  name_ar: string;
  patterns: string[];
  enabled: boolean;
  sort_order: number;
}

export interface FloorStatus {
  day: string;
  daily: { env: string; cap: number; used_today: number; pct: number };
  user: { env: string; cap: number; highest_used_today: number; highest_user_id: number | null; pct: number };
  alert_pct: number;
}

export interface LimitsResponse {
  results: LimitRow[];
  needs_global_cap: boolean;
  system_floor: {
    source: string;
    read_only: boolean;
    note?: string;
    AI_DAILY_CALL_MAX?: number | string;
    AI_USER_DAILY_CALL_MAX?: number | string;
    today?: FloorStatus;
  };
  paused: boolean;
  show_egp: boolean;
  groups: FeatureGroup[];
}

export interface LimitInput {
  level: LimitLevel;
  target: string;
  feature_group?: string;
  metric?: LimitMetric;
  amount?: string;
  period?: LimitPeriod;
  period_start?: string | null;
  period_end?: string | null;
  thresholds?: number[];
  action_at_100?: LimitAction;
  active_from?: string | null;
  active_to?: string | null;
  override_type?: OverrideType;
  enabled?: boolean;
  reason: string;
}

export interface BulkOverrideInput {
  user_ids: number[];
  override_type: Exclude<OverrideType, ''>;
  amount?: string;
  metric?: LimitMetric;
  period?: LimitPeriod;
  period_start?: string | null;
  period_end?: string | null;
  action_at_100?: LimitAction;
  thresholds?: number[];
  reason: string;
}

export interface Money {
  usd: number;
  egp: string | null;
  tokens: number;
  calls: number;
}

export interface Cap {
  limit_id: number;
  level: LimitLevel;
  target: string;
  feature_group: string;
  metric: LimitMetric;
  period: LimitPeriod;
  amount: string | number;
  action_at_100: LimitAction;
  override_type: OverrideType;
  thresholds: number[];
  per_user: boolean;
  used: number | null;
  pct: number | null;
  state: 'ok' | 'alert' | 'over' | null;
  period_key: string;
}

export interface SummaryResponse {
  as_of: string;
  today: Money;
  month: Money;
  egp_available: boolean;
  caps: Cap[];
  caps_truncated?: boolean;
  env_floor: FloorStatus;
  needs_global_cap: boolean;
}

export interface BreakdownRow {
  key: string | number | null;
  label: string | null;
  usd: number;
  egp: string | null;
  tokens: number;
  calls: number;
  limit_ids: number[];
}

export const DIMENSIONS = ['feature', 'package', 'cohort', 'program', 'user'] as const;
export type Dimension = (typeof DIMENSIONS)[number];

export interface BreakdownResponse {
  from: string;
  to: string;
  totals: Money;
  breakdown: Partial<Record<Dimension, { rows: BreakdownRow[]; truncated: boolean }>>;
}

export interface ProjectionResponse {
  low_confidence: boolean;
  elapsed_days: number;
  days_in_month: number;
  month_to_date: Money;
  projected_month_end: Money;
  against_global_month_caps: { limit_id: number; amount: string | number; projected_pct: number; will_exceed: boolean }[];
}

export interface AlertRow {
  id: number;
  fired_at: string;
  threshold: number;
  period_key: string;
  subject: string;
  used: number | string;
  floor: string;
  limit_id: number | null;
  limit: { level: string; target: string; feature_group: string; metric: string; period: string; amount: string | number } | null;
}

export const aiCostApi = {
  limits: () => client.get<LimitsResponse>(`${B}/limits/`),
  createLimit: (d: LimitInput) => client.post<LimitRow>(`${B}/limits/`, d),
  updateLimit: (id: number, d: Partial<LimitInput> & { reason: string }) => client.patch<LimitRow>(`${B}/limits/${id}/`, d),
  deleteLimit: (id: number, reason: string) => client.delete(`${B}/limits/${id}/`, { data: { reason } }),
  userOverrides: (d: BulkOverrideInput) => client.post<unknown>(`${B}/limits/user-overrides/`, d),
  setGroup: (id: number, d: { enabled: boolean; reason: string }) => client.patch<FeatureGroup>(`${B}/feature-groups/${id}/`, d),
  setPause: (paused: boolean, reason: string) => client.post<{ paused: boolean }>(`${B}/pause/`, { paused, reason }),
  summary: () => client.get<SummaryResponse>(`${B}/reports/summary/`),
  breakdown: (p: { by?: string; top?: number; from?: string; to?: string }) =>
    client.get<BreakdownResponse>(`${B}/reports/breakdown/`, { params: p }),
  projection: () => client.get<ProjectionResponse>(`${B}/reports/projection/`),
  alerts: () => client.get<{ results: AlertRow[]; truncated: boolean }>(`${B}/reports/alerts/`),
  breakdownCsv: (p: { by: Dimension; from?: string; to?: string }) =>
    client.get<Blob>(`${B}/reports/breakdown.csv`, { params: p, responseType: 'blob' }),
};

/** The server text of an error, as sent. */
export function apiErrorText(err: unknown, fallback: string): string {
  const d = (err as { response?: { data?: unknown } })?.response?.data;
  if (typeof d === 'string' && d.length < 300) return d;
  if (d && typeof d === 'object') {
    const o = d as Record<string, unknown>;
    if (typeof o.detail === 'string') return o.detail;
    for (const v of Object.values(o)) {
      if (typeof v === 'string') return v;
      if (Array.isArray(v) && typeof v[0] === 'string') return v.join(' ');
    }
  }
  return fallback;
}
