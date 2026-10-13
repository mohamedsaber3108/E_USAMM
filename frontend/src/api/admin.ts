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

// ── Params / generic response helpers ──────────────────────────────────────
type Params = Record<string, string | number | boolean | undefined>;

export const adminApi = {
  // ── Users (api/admin_ai) ──────────────────────────────────────────────
  users: {
    stats: <T = unknown>() => client.get<T>('/admin/users/stats/'),
    list: <T = unknown>(params?: Params) => client.get<T>('/admin/users/', { params }),
    setActive: (userId: number, isActive: boolean) =>
      client.patch(`/admin/users/${userId}/`, { is_active: isActive }),
    setStaff: (userId: number, isStaff: boolean) =>
      client.patch(`/admin/users/${userId}/`, { is_staff: isStaff }),
  },

  // ── System health / audit / analytics (api/admin_ai) ──────────────────
  systemHealth: <T = unknown>() => client.get<T>('/admin/health/'),
  auditLog: <T = unknown>(params?: Params) => client.get<T>('/admin/audit-log/', { params }),
  leaderboardAnalytics: <T = unknown>(period: string) =>
    client.get<T>(`/admin/leaderboard-analytics/`, { params: { period } }),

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

  // ── Finance Control Center (api/payments admin; finance permissions) ──
  finance: {
    overview: <T = unknown>() => client.get<T>('/payments/admin/finance/overview/'),
    transactions: <T = unknown>(params?: Params) =>
      client.get<T>('/payments/admin/finance/transactions/', { params }),
    refunds: <T = unknown>(params?: Params) =>
      client.get<T>('/payments/admin/finance/refunds/', { params }),
    reconciliation: <T = unknown>(params?: Params) =>
      client.get<T>('/payments/admin/finance/reconciliation/', { params }),
    approveRefund: (id: number, notes?: string) =>
      client.post(`/payments/refunds/${id}/approve/`, { notes }),
    rejectRefund: (id: number, notes?: string) =>
      client.post(`/payments/refunds/${id}/reject/`, { notes }),
  },
};

export default adminApi;
