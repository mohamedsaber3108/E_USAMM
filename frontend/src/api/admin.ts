/**
 * Typed admin API surface.
 *
 * Consolidates the admin-only endpoint calls that were previously scattered as
 * inline `client.get('/admin/...')` across the Admin* pages. All calls here are
 * authorized server-side (IsAdminUser); the frontend AdminRoute guard is only a
 * convenience gate.
 *
 * Endpoints span several backend apps (some admin routes live under
 * /admin/, others under /<app>/admin/) — this module hides that inconsistency
 * behind one typed surface.
 */
import client from './client';
import type { PriceIssue, PriceQuotes } from '@/lib/pricing';

// ── Params / generic response helpers ──────────────────────────────────────
type Params = Record<string, string | number | boolean | undefined>;

interface MoneyDto { amount_minor: number; amount: string; currency: string; display_en: string; display_ar: string }
export interface PromoImpact {
  days: number; stacking_rule: string; eligible_orders: number; estimate: boolean;
  revenue: MoneyDto; discount: MoneyDto; revenue_after: MoneyDto;
}

export interface PromoCodeRow {
  id: number; code: string; discount_type: 'percent' | 'fixed'; discount_value: string; currency: string;
  min_order_amount: string; max_uses: number | null; uses_count: number; per_user_limit: number;
  starts_at: string | null; expires_at: string | null; is_active: boolean; hidden: boolean;
  deleted_at: string | null; scope_item_type: string; scope_item_ids: number[]; first_purchase_only: boolean;
}

// ── Pricing dashboard types ─────────────────────────────────────────────────
export interface AdminPricingCourse {
  id: number;
  slug: string;
  title: string;
  category_id: number;
  category_name: string;
  status: string;
  pricing_type: string;
  price: string;
  base_price_egp: number | null;
  currency: string;
  is_free: boolean;
  is_valid: boolean;
  issues: PriceIssue[];
  price_quotes: PriceQuotes;
  /** Non-blocking notes when the price is outside the suggested band/ladder. */
  warnings?: PriceIssue[];
  enrollment_count: number;
  updated_at: string;
}

export interface AdminPricingCourseList {
  count: number;
  page: number;
  page_size: number;
  approved_price_points: number[];
  results: AdminPricingCourse[];
}

export interface AdminPricingRate {
  currency: string;
  rate: string | null;
  source: string | null;
  fetched_at: string | null;
  note: string;
  is_stale: boolean | null;
  available: boolean;
}

export interface AdminPricingRates {
  base_currency: string;
  provider: string;
  stale_after_hours: number;
  rates: AdminPricingRate[];
  ladder_preview: { price: number; quotes: PriceQuotes }[];
  /** The ONE fixed USD surcharge added to every converted course price ("2.00"). */
  usd_surcharge: string;
  usd_surcharge_updated_at: string | null;
  /** ON: only the ladder prices are allowed. OFF: any whole EGP price, ladder is a suggestion. */
  enforce_price_points: boolean;
  /** Global checkout promo-field switch; an override below wins for one item. */
  promo_field_visible: boolean;
  promo_field_overrides: { item_type: PricedItemType; item_id: number; visible: boolean }[];
  rounding: 'ceiling';
  /** Decimal places kept per currency after rounding up (USD is always 0). */
  price_decimals: Record<string, number>;
  rate_sync_enabled: boolean;
  rate_sync_source: string;
  sync?: { updated: Record<string, { before: string | null; after: string }>; missing: string[]; unchanged: string[]; invalid: string[] };
}

export interface AdminPricingSummary {
  total: number;
  free: number;
  paid_valid: number;
  invalid_count: number;
  invalid: { id: number; slug: string; title: string; pricing_type: string; price: string; currency: string; issues: PriceIssue[] }[];
  invalid_by_issue: Record<string, number>;
  approved_price_points: number[];
  distribution: { price: number; count: number; percent: number }[];
  average_price: number | null;
  min_price: number | null;
  max_price: number | null;
  by_category: {
    category_id: number; category_name: string; courses: number; paid: number; free: number;
    invalid: number; min_price: number | null; max_price: number | null; avg_price: number | null;
  }[];
  rates: AdminPricingRate[];
}

export type PricedItemType = 'course' | 'bundle' | 'package';

export interface AdminPriceChange {
  id: number;
  item_type: PricedItemType;
  item_id: number;
  item_label: string;
  old_price: string | null;
  new_price: string | null;
  actor: string | null;
  reason: string;
  at: string;
}

export interface AdminPricingBulkResult {
  success: boolean;
  requested: number;
  updated_count: number;
  results: { id: number; slug: string; title: string; changed: boolean }[];
}

export type BackupKind = 'backup' | 'restore_test';
export type BackupState = 'never' | 'ok' | 'stale' | 'last_failed';

export interface BackupSummary {
  state: BackupState;
  last: { at: string; ok: boolean; note: string } | null;
  last_ok: { at: string } | null;
  days_since_ok: number | null;
  max_age_days: number;
}

export interface BackupStatus {
  backup: BackupSummary;
  restore_test: BackupSummary;
}

export type IntegrationState = 'set' | 'partial' | 'not_set';

export interface AdminIntegration {
  key: string;
  group: string;
  state: IntegrationState;
  vars: { name: string; set: boolean }[];
}

export type RotationState = 'ok' | 'stale' | 'unknown' | 'not_set';

/** Present only while the integrations_rotation switch is on. Dates and counts, never values. */
export interface IntegrationRotation {
  stale_after_days: number;
  master_key: { set: boolean; key_count: number };
  mailboxes: { id: number; name: string; provider: string; has_secret: boolean; rotated_at: string | null; age_days: number | null; state: RotationState }[];
  ai_vault: { id: number; provider: string; label: string; version: number; is_active: boolean; has_secret: boolean; rotated_at: string | null; age_days: number | null; state: RotationState }[];
}

export interface StaffSessionRow {
  id: number;
  user_id: number;
  email: string;
  is_superuser: boolean;
  created_at: string;
  last_seen_at: string;
  ip_address: string | null;
  user_agent: string;
  current: boolean;
}

export interface FeatureFlagModule {
  key: string;
  group: string;
  enabled: boolean;
  default: boolean;
  reason: string;
  updated_at: string | null;
  enforced: boolean;
  /** true when some code reads this switch; false means it is only recorded */
  wired: boolean;
  kill_switch?: boolean;
}

// ── People import (api/people, P24-A1) ──────────────────────────────────────
// Bundle enrolment is not an action yet: it waits for PR 405 (UserBundle.granted_by).
export type PeopleImportAction = 'invite' | 'create' | 'contact' | 'enrol' | 'tag' | 'segment' | 'grant' | 'package';
export interface PeopleImportOptions {
  courses: { id: number; title: string }[];
  courses_more: boolean;
  tags: { id: number; name: string }[];
  segments: { id: number; name: string }[];
  packages: { code: string; name: string; name_ar: string }[];
}
export interface PeopleImportRow {
  row_no: number;
  status: 'new' | 'existing' | 'duplicate' | 'invalid';
  reasons: string[];
  existing: { kind?: string; id?: number; by?: string };
  normalized: { email?: string; phone?: string; first_name?: string; last_name?: string };
  outcome: string;
  error: string;
}
export interface PeopleImportBatch {
  id: number;
  status: 'preview' | 'committing' | 'committed' | 'undone' | 'failed' | 'expired';
  kind: string;
  counts: Record<string, unknown> & { outcomes?: Record<string, number>; undo?: Record<string, number> };
  action: string;
  progress: { done?: number; total?: number };
  undo_deadline: string | null;
  approval_id: number | null;
  /** The reason on record for a grant run. */
  reason?: string;
  rows?: PeopleImportRow[];
}
export interface PeopleImportDryRun {
  action: string;
  would_apply: number;
  would_reactivate?: number;
  would_skip_existing?: number;
  would_skip_not_allowed?: number;
  would_skip_no_account?: number;
  would_skip_duplicate?: number;
  invalid?: number;
  approval_needed: boolean;
  approval_rows?: number;
}
export interface PeopleImportActionBody {
  action: PeopleImportAction;
  params?: { course_id?: number; tag_id?: number; segment_id?: number; package_code?: string; key?: string; days?: number };
  reason?: string;
  adults_attested?: boolean;
}
export type PeopleImportCommitResult =
  | PeopleImportBatch
  | { approval_required: true; approval_id: number; approval_status: string; approval_reason?: string };

export interface ApprovalRow {
  id: number;
  kind: string;
  status: string;
  reason: string;
  payload: Record<string, unknown>;
  requested_by: string | null;
  decided_by: string | null;
  decided_at: string | null;
  decision_note: string;
  expires_at: string;
  created_at: string;
  superuser_only: boolean;
  can_decide: boolean;
}

export interface XpRule {
  id: number;
  verb: string;
  conditions: Record<string, unknown>;
  xp: number;
  active: boolean;
  order: number;
  updated_at: string;
}

export interface XpRulesResponse {
  results: XpRule[];
  min: number;
  max: number;
}

export interface UserGrantRow {
  id: number;
  package: string;
  package_version: number;
  status: string;
  source: string;
  starts_at: string;
  ends_at: string | null;
  name?: string;
  name_ar?: string;
  current?: boolean;
}

export interface UserOverrideRow {
  id: number;
  feature: string;
  value: boolean | number | string;
  reason: string;
  starts_at: string | null;
  ends_at: string | null;
  current?: boolean;
}

export interface UserEntitlementFeature {
  key: string;
  name: string;
  name_ar: string;
  value_type: 'bool' | 'int' | 'enum';
  /** -1 = unlimited, null = denied */
  value: boolean | number | string | null;
  overridden: boolean;
}

export interface UserEntitlements {
  user: { id: number; email: string };
  grants: UserGrantRow[];
  overrides: UserOverrideRow[];
  features: UserEntitlementFeature[];
  available_packages: { code: string; name: string; name_ar: string; version: number }[];
}

export interface AdminInboxRow {
  id: number;
  severity: 'info' | 'warning' | 'critical';
  category: string;
  title: string;
  body: string;
  status: 'open' | 'acked';
  count: number;
  created_at: string;
  last_seen_at: string;
  acked_at: string | null;
}

export interface LaunchStateRow {
  name: string;
  state: string;
  target: string;
  ok: boolean;
  owner_action?: string | null;
  last_change?: string | null;
}

export interface LaunchStateResponse {
  flags: LaunchStateRow[];
  passed: number;
  total: number;
}

export interface FeatureFlagsResponse {
  modules: FeatureFlagModule[];
  note: string;
}

export interface UserAccessReason {
  code: 'suspended' | 'superuser' | 'staff' | 'group' | 'grant';
  name?: string;
  key?: string;
  until?: string;
  reason?: string;
}

export interface UserAccess {
  user_id: number;
  is_active: boolean;
  is_staff: boolean;
  is_superuser: boolean;
  groups: string[];
  reasons: UserAccessReason[];
  modules: { key: string; on_for_everyone: boolean; granted_until: string | null }[];
  grants_enforced: boolean;
}

export interface UserTimelineEvent {
  at: string;
  kind: string;
  by?: string | null;
  course?: string;
  status?: string;
  item_type?: string;
  changes?: Record<string, unknown>;
}

export interface UserTimeline {
  user_id: number;
  events: UserTimelineEvent[];
  limit: number;
}

export interface UserNote {
  id: number;
  text: string;
  author: string | null;
  created_at: string;
}

export interface UserGrant {
  id: number;
  key: string;
  reason: string;
  expires_at: string;
  created_at: string;
  granted_by: string | null;
  revoked_at: string | null;
  active: boolean;
}

export const adminApi = {
  // ── Users (api/admin_ai) ──────────────────────────────────────────────
  users: {
    stats: <T = unknown>() => client.get<T>('/admin/users/stats/'),
    list: <T = unknown>(params?: Params) => client.get<T>('/admin/users/', { params }),
    setActive: (userId: number, isActive: boolean) =>
      client.patch(`/admin/users/${userId}/`, { is_active: isActive }),
    setStaff: (userId: number, isStaff: boolean) =>
      client.patch(`/admin/users/${userId}/`, { is_staff: isStaff }),
    // EDU-ADM-22 part 2: why access, timeline, notes, time-limited grants.
    access: (userId: number) => client.get<UserAccess>(`/admin/users/${userId}/access/`),
    timeline: (userId: number) => client.get<UserTimeline>(`/admin/users/${userId}/timeline/`),
    notes: (userId: number) => client.get<{ results: UserNote[] }>(`/admin/users/${userId}/notes/`),
    addNote: (userId: number, text: string) => client.post<UserNote>(`/admin/users/${userId}/notes/`, { text }),
    grants: (userId: number) => client.get<{ results: UserGrant[] }>(`/admin/users/${userId}/grants/`),
    addGrant: (userId: number, data: { key: string; days: number; reason: string }) =>
      client.post<UserGrant>(`/admin/users/${userId}/grants/`, data),
    revokeGrant: (userId: number, grantId: number) =>
      client.post<UserGrant>(`/admin/users/${userId}/grants/${grantId}/revoke/`, {}),
  },

  // ── People import (api/people). Staff only; the server also needs PEOPLE_IMPORT_ENABLED. ──
  peopleImport: {
    options: () => client.get<PeopleImportOptions>('/admin/import/options/'),
    createBatch: (src: { text?: string; file?: File }) => {
      if (src.file) {
        const form = new FormData();
        form.append('file', src.file);
        return client.post<PeopleImportBatch>('/admin/import/batches/', form);
      }
      return client.post<PeopleImportBatch>('/admin/import/batches/', { text: src.text ?? '' });
    },
    batch: (id: number) =>
      client.get<PeopleImportBatch>(`/admin/import/batches/${id}/`, { params: { rows: 1 } }),
    fixRow: (id: number, rowNo: number, fields: Record<string, string>) =>
      client.patch<{ batch: PeopleImportBatch; row: PeopleImportRow }>(`/admin/import/batches/${id}/rows/${rowNo}/`, fields),
    dryRun: (id: number, body: PeopleImportActionBody) =>
      client.post<PeopleImportDryRun>(`/admin/import/batches/${id}/dry-run/`, body),
    commit: (id: number, body: PeopleImportActionBody) =>
      client.post<PeopleImportCommitResult>(`/admin/import/batches/${id}/commit/`, body),
    undo: (id: number) => client.post<PeopleImportBatch>(`/admin/import/batches/${id}/undo/`),
    errorsCsv: (id: number) =>
      client.get<Blob>(`/admin/import/batches/${id}/errors.csv`, { responseType: 'blob' }),
  },

  // ── System health / audit / analytics (api/admin_ai) ──────────────────
  systemHealth: <T = unknown>() => client.get<T>('/admin/health/'),
  auditLog: <T = unknown>(params?: Params) => client.get<T>('/admin/audit-log/', { params }),
  leaderboardAnalytics: <T = unknown>(period: string) =>
    client.get<T>(`/admin/leaderboard-analytics/`, { params: { period } }),

  backupStatus: {
    get: () => client.get<BackupStatus>('/admin/backup-status/'),
    record: (data: { kind: BackupKind; happened_at?: string; ok: boolean; note?: string }) =>
      client.post<BackupStatus>('/admin/backup-status/', data),
  },

  integrations: () => client.get<{ integrations: AdminIntegration[]; rotation?: IntegrationRotation }>('/admin/integrations/'),
  staffSessions: {
    list: () => client.get<{ results: StaffSessionRow[] }>('/admin/security/sessions/'),
    end: (id: number, reason: string) => client.post<{ id: number; ended: boolean }>(`/admin/security/sessions/${id}/end/`, { reason }),
  },
  launchState: {
    get: () => client.get<LaunchStateResponse>('/admin/launch-state/'),
  },

  // RQ-082: answers 404 while PROGRAMS_CERT_RULES_ENABLED is off (it is a setting, not a module switch).
  certRulesProbe: () => client.get('/programs/admin/certificates/overview/'),

  featureFlags: {
    list: () => client.get<FeatureFlagsResponse>('/admin/feature-flags/'),
    set: (data: { key: string; enabled?: boolean; kill_switch?: boolean; reason: string }) =>
      client.post<FeatureFlagsResponse>('/admin/feature-flags/', data),
  },

  // ── Sidebar module registry (P06 S2 T08) ──────────────────────────────
  modules: () =>
    client.get<{ modules: { key: string; visible: boolean; reason: string }[] }>('/admin/modules/'),

  // ── Admin inbox (P06 S2 T04) ──────────────────────────────────────────
  inbox: {
    list: (status: 'open' | 'acked') =>
      client.get<{ results: AdminInboxRow[]; open_count: number }>('/admin/inbox/', { params: { status } }),
    ack: (id: number) => client.post<AdminInboxRow>(`/admin/inbox/${id}/ack/`),
  },

  // ── Approvals (api/ops) ───────────────────────────────────────────────
  approvals: {
    list: (status: 'pending' | 'decided' | 'all') =>
      client.get<{ results: ApprovalRow[] }>('/admin/approvals/', { params: { status } }),
    decide: (id: number, data: { approve: boolean; note: string }) =>
      client.post<ApprovalRow>(`/admin/approvals/${id}/decide/`, data),
  },

  // ── XP rules (api/gamification) ───────────────────────────────────────
  xpRules: {
    list: () => client.get<XpRulesResponse>('/admin/xp-rules/'),
    update: (id: number, data: { xp?: number; active?: boolean; reason: string }) =>
      client.patch<XpRule>(`/admin/xp-rules/${id}/`, data),
  },

  // ── Course bundles (api/courses admin) ────────────────────────────────
  courseBundles: {
    setActive: (id: number, isActive: boolean) =>
      client.patch(`/admin/course-bundles/${id}/`, { is_active: isActive }),
  },

  // ── Careers / roadmaps (api/careers admin) ────────────────────────────
  careers: {
    goals: <T = unknown>(params?: Params) => client.get<T>('/careers/admin/goals/', { params }),
    roadmaps: <T = unknown>() => client.get<T>('/careers/admin/roadmaps/'),
    stages: <T = unknown>(roadmap: number | string) =>
      client.get<T>('/careers/admin/stages/', { params: { roadmap } }),
    toggleGoalActive: (slug: string) =>
      client.post(`/careers/admin/goals/${slug}/toggle-active/`),
  },

  // ── Notifications (api/notifications admin) ───────────────────────────
  notifications: {
    stats: <T = unknown>() => client.get<T>('/notifications/admin/notifications/stats/'),
    list: <T = unknown>(params?: Params) =>
      client.get<T>('/notifications/admin/notifications/', { params }),
    emailLogs: <T = unknown>(params?: Params) =>
      client.get<T>('/notifications/admin/email-logs/', { params }),
    broadcast: (data: { title: string; body: string; action_url: string }) =>
      client.post('/notifications/admin/notifications/broadcast/', data),
    delete: (id: number) => client.delete(`/notifications/admin/notifications/${id}/`),
  },

  // ── Learning paths (api/onboarding admin) ─────────────────────────────
  learningPaths: {
    list: <T = unknown>(params?: Params) =>
      client.get<T>('/onboarding/admin/learning-paths/', { params }),
    toggleActive: (id: number) =>
      client.post(`/onboarding/admin/learning-paths/${id}/toggle-active/`),
    delete: (id: number) => client.delete(`/onboarding/admin/learning-paths/${id}/`),
  },

  // ── Course pricing dashboard (api/courses; pricing_edit / currency_manage) ──
  // Reads need a staff account; price writes need `payments.pricing_edit`; rate
  // writes need `payments.currency_manage`. ALL rules are enforced server-side.
  pricing: {
    courses: (params?: Params) =>
      client.get<AdminPricingCourseList>('/pricing/admin/courses/', { params }),
    summary: () => client.get<AdminPricingSummary>('/pricing/admin/summary/'),
    updateCourse: (id: number, data: { price?: number; pricing_type?: string; reason?: string }) =>
      client.patch<AdminPricingCourse>(`/pricing/admin/courses/${id}/`, data),
    bulkUpdate: (data: { course_ids: number[]; price?: number; pricing_type?: string }) =>
      client.post<AdminPricingBulkResult>('/pricing/admin/bulk/', data),
    rates: () => client.get<AdminPricingRates>('/pricing/admin/rates/'),
    setRate: (currency: string, rate: string, note?: string) =>
      client.put<AdminPricingRates>(`/pricing/admin/rates/${currency}/`, { rate, note }),
    /** Pull current rates from the live source now (needs `currency_manage`). */
    syncRates: () => client.post<AdminPricingRates>('/pricing/admin/rates/sync/'),
    /** Set the fixed USD surcharge (needs `pricing_edit`). */
    setSurcharge: (usdSurcharge: string) =>
      client.put<AdminPricingRates>('/pricing/admin/settings/', { usd_surcharge: usdSurcharge }),
    /** Flip the enforce-price-points and/or the global promo-field switch (needs `pricing_edit`). */
    setSwitches: (data: { enforce_price_points?: boolean; promo_field_visible?: boolean }) =>
      client.put<AdminPricingRates>('/pricing/admin/settings/', data),
    /** Show/hide the promo field for one item; visible null removes the override. */
    setPromoFieldOverride: (data: { item_type: PricedItemType; item_id: number; visible: boolean | null }) =>
      client.put<AdminPricingRates>('/pricing/admin/promo-field/', data),
    /** Price change history, newest first. */
    priceChanges: (params?: Params) =>
      client.get<{ results: AdminPriceChange[] }>('/pricing/admin/price-changes/', { params }),
  },

  // ── One user's package and feature overrides (api/billing; needs pricing.override.grant) ──
  userPackages: {
    get: (userId: number) => client.get<UserEntitlements>(`/pricing/admin/users/${userId}/entitlements/`),
    assign: (userId: number, data: { package_code: string; starts_at?: string; ends_at?: string; reason: string }) =>
      client.post<UserGrantRow>(`/pricing/admin/users/${userId}/packages/`, data),
    cancel: (userId: number, grantId: number, reason: string) =>
      client.post<UserGrantRow>(`/pricing/admin/users/${userId}/packages/${grantId}/cancel/`, { reason }),
    addOverride: (
      userId: number,
      data: { feature_key: string; value: boolean | number | string; ends_at?: string; reason: string },
    ) => client.post<UserOverrideRow>(`/pricing/admin/users/${userId}/overrides/`, data),
    removeOverride: (userId: number, overrideId: number, reason: string) =>
      client.delete(`/pricing/admin/users/${userId}/overrides/${overrideId}/`, { data: { reason } }),
  },

  // ── Finance Control Center (api/payments admin; finance permissions) ──
  finance: {
    overview: <T = unknown>() => client.get<T>('/payments/admin/finance/overview/'),
    transactions: <T = unknown>(params?: Params) =>
      client.get<T>('/payments/admin/finance/transactions/', { params }),
    refunds: <T = unknown>(params?: Params) =>
      client.get<T>('/payments/admin/finance/refunds/', { params }),
    reconciliation: <T = unknown>(params?: Params) =>
      client.get<T>('/payments/admin/finance/reconciliation/', { params }),
    approveRefund: (id: number, reason: string) =>
      client.post(`/payments/refunds/${id}/approve/`, { reason }),
    rejectRefund: (id: number, reason: string) =>
      client.post(`/payments/refunds/${id}/reject/`, { reason }),
    funnel: <T = unknown>(params?: Params) =>
      client.get<T>('/payments/admin/finance/funnel/', { params }),
  },

  // ── Promo batch tools (P07-S2-T11; 404 while PROMO_BATCH_TOOLS_ENABLED is off) ──
  promoBatch: {
    create: (data: Record<string, unknown>) =>
      client.post<{ count: number; codes: string[] }>('/payments/admin/promo/batch/', data),
    impact: (params: Params) =>
      client.get<PromoImpact>('/payments/admin/promo/impact/', { params }),
    // Single codes (P24-A4-T2/T3). Same flag; the server does all the checks.
    list: (params?: Params) =>
      client.get<{ results: PromoCodeRow[] }>('/payments/admin/promo/codes/', { params }),
    createOne: (data: Record<string, unknown>) =>
      client.post<PromoCodeRow>('/payments/admin/promo/codes/', data),
    update: (id: number, data: Record<string, unknown>) =>
      client.patch<PromoCodeRow>(`/payments/admin/promo/codes/${id}/`, data),
    action: (id: number, action: 'disable' | 'enable' | 'restore' | 'duplicate', data?: Record<string, unknown>) =>
      client.post<PromoCodeRow>(`/payments/admin/promo/codes/${id}/${action}/`, data ?? {}),
    remove: (id: number) =>
      client.delete<PromoCodeRow>(`/payments/admin/promo/codes/${id}/`),
  },
};

export default adminApi;
