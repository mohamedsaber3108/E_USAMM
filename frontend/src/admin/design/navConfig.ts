/** Admin sidebar config (P06 A2): groups, routes, label keys and icon names. */

export type AdminIconName =
  | 'dashboard' | 'courses' | 'bundles' | 'learningPaths' | 'roadmaps' | 'knowledge'
  | 'challenges' | 'certificates' | 'standards' | 'users' | 'notifications' | 'finance'
  | 'pricing' | 'generator' | 'analytics' | 'health' | 'audit' | 'integrations'
  | 'flags' | 'backup' | 'approvals' | 'xp';

export interface AdminNavItem {
  labelKey: string; // adminNav.items.<labelKey>
  path: string; // must match a route in App.tsx
  icon: AdminIconName;
  superuserOnly?: boolean; // menu hint only; the server still decides access
}

export interface AdminNavGroup {
  key: string; // adminNav.groups.<key>
  items: AdminNavItem[];
}

// Server-rendered Django admin. Not a SPA route, so it stays out of ADMIN_NAV_GROUPS.
// Superusers only; the server enforces it (config/urls.py).
export const LEGACY_DJANGO_ADMIN = {
  labelKey: 'legacyDjangoAdmin',
  href: '/django-admin/',
  icon: 'backup' as AdminIconName,
};

// ONE list drives the sidebar and the command palette. Add a new /admin route here and in App.tsx.
export const ADMIN_NAV_GROUPS: AdminNavGroup[] = [
  { key: 'overview', items: [{ labelKey: 'dashboard', path: '/admin', icon: 'dashboard' }] },
  {
    key: 'learningContent',
    items: [
      { labelKey: 'courses', path: '/admin/courses', icon: 'courses' },
      { labelKey: 'learningPaths', path: '/admin/learning-paths', icon: 'learningPaths' },
      { labelKey: 'roadmaps', path: '/admin/roadmaps', icon: 'roadmaps' },
      { labelKey: 'knowledge', path: '/admin/knowledge', icon: 'knowledge' },
      { labelKey: 'challenges', path: '/admin/challenges', icon: 'challenges' },
      { labelKey: 'xpRules', path: '/admin/xp-rules', icon: 'xp' },
      { labelKey: 'certificates', path: '/admin/certificates', icon: 'certificates' },
      { labelKey: 'contentStandards', path: '/admin/content-standards', icon: 'standards' },
      { labelKey: 'practiceTemplates', path: '/admin/practice-templates', icon: 'standards' },
      { labelKey: 'programs', path: '/admin/programs', icon: 'learningPaths' },
    ],
  },
  {
    key: 'usersAccess',
    items: [
      { labelKey: 'users', path: '/admin/users', icon: 'users' },
      { labelKey: 'notifications', path: '/admin/notifications', icon: 'notifications' },
      { labelKey: 'approvals', path: '/admin/approvals', icon: 'approvals' },
      { labelKey: 'inbox', path: '/admin/inbox', icon: 'notifications' },
      { labelKey: 'discussionsModeration', path: '/admin/discussions', icon: 'notifications' },
    ],
  },
  {
    key: 'commerce',
    items: [
      { labelKey: 'bundles', path: '/admin/bundles', icon: 'bundles' },
      { labelKey: 'finance', path: '/admin/finance', icon: 'finance' },
      { labelKey: 'pricing', path: '/admin/pricing', icon: 'pricing' },
      { labelKey: 'packages', path: '/admin/packages', icon: 'pricing' },
      { labelKey: 'promoBatch', path: '/admin/promo-codes', icon: 'pricing' },
    ],
  },
  {
    key: 'ai',
    items: [
      { labelKey: 'simulationGenerator', path: '/admin/simulations/generate', icon: 'generator' },
      { labelKey: 'simulationScenarios', path: '/admin/simulations/scenarios', icon: 'generator' },
    ],
  },
  {
    key: 'operations',
    items: [
      { labelKey: 'leaderboardAnalytics', path: '/admin/leaderboard-analytics', icon: 'analytics' },
      { labelKey: 'systemHealth', path: '/admin/system-health', icon: 'health' },
      { labelKey: 'auditLog', path: '/admin/audit-log', icon: 'audit' },
    ],
  },
  {
    key: 'settings',
    items: [
      { labelKey: 'integrations', path: '/admin/integrations', icon: 'integrations' },
      { labelKey: 'featureFlags', path: '/admin/feature-flags', icon: 'flags' },
      { labelKey: 'aiControl', path: '/admin/ai-control', icon: 'integrations' },
      { labelKey: 'aiInsights', path: '/admin/ai-control/insights', icon: 'analytics' },
      { labelKey: 'backup', path: '/admin/backup', icon: 'backup' },
    ],
  },
];
