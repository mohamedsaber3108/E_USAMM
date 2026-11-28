/** Admin shell config (EDU-ADM-01): menu groups and environment name. */

export interface AdminNavItem {
  labelKey: string;
  path: string;
  superuserOnly?: boolean;
}

export interface AdminNavGroup {
  key: string;
  items: AdminNavItem[];
}

// ONE list drives the menu. Add a new /admin route here and in App.tsx.
// superuserOnly is a menu hint only; the server still decides access.
// Today every admin page can be read by staff (writes are checked on the server).
export const ADMIN_NAV_GROUPS: AdminNavGroup[] = [
  { key: 'overview', items: [{ labelKey: 'dashboard', path: '/admin' }] },
  {
    key: 'content',
    items: [
      { labelKey: 'courses', path: '/admin/courses' },
      { labelKey: 'bundles', path: '/admin/bundles' },
      { labelKey: 'learningPaths', path: '/admin/learning-paths' },
      { labelKey: 'roadmaps', path: '/admin/roadmaps' },
      { labelKey: 'knowledge', path: '/admin/knowledge' },
      { labelKey: 'challenges', path: '/admin/challenges' },
      { labelKey: 'certificates', path: '/admin/certificates' },
    ],
  },
  {
    key: 'users',
    items: [
      { labelKey: 'users', path: '/admin/users' },
      { labelKey: 'notifications', path: '/admin/notifications' },
    ],
  },
  {
    key: 'finance',
    items: [
      { labelKey: 'finance', path: '/admin/finance' },
      { labelKey: 'pricing', path: '/admin/pricing' },
    ],
  },
  { key: 'ai', items: [{ labelKey: 'simulationGenerator', path: '/admin/simulations/generate' }] },
  {
    key: 'quality',
    items: [
      { labelKey: 'contentStandards', path: '/admin/content-standards' },
      { labelKey: 'leaderboardAnalytics', path: '/admin/leaderboard-analytics' },
      { labelKey: 'systemHealth', path: '/admin/system-health' },
    ],
  },
  { key: 'security', items: [{ labelKey: 'auditLog', path: '/admin/audit-log' }] },
  {
    key: 'settings',
    items: [
      { labelKey: 'integrations', path: '/admin/integrations' },
      { labelKey: 'featureFlags', path: '/admin/feature-flags' },
      { labelKey: 'backup', path: '/admin/backup' },
    ],
  },
];

export type Env = 'production' | 'staging' | 'development';

export function resolveAdminEnv(appEnv?: string, mode?: string): Env {
  const v = (appEnv || mode || '').toLowerCase();
  if (v === 'production' || v === 'prod') return 'production';
  if (v === 'staging' || v === 'stage') return 'staging';
  if (v === 'development' || v === 'dev' || v === 'test') return 'development';
  // Unknown (e.g. a "preview" build on a real host): show the production bar, never a safe-looking one.
  return 'production';
}
