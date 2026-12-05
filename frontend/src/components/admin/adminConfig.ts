/** Admin shell config (EDU-ADM-01): environment name. The menu list lives in @/admin/design/navConfig. */

export { ADMIN_NAV_GROUPS, type AdminNavGroup, type AdminNavItem } from '@/admin/design/navConfig';

export type Env = 'production' | 'staging' | 'development';

export function resolveAdminEnv(appEnv?: string, mode?: string): Env {
  const v = (appEnv || mode || '').toLowerCase();
  if (v === 'production' || v === 'prod') return 'production';
  if (v === 'staging' || v === 'stage') return 'staging';
  if (v === 'development' || v === 'dev' || v === 'test') return 'development';
  // Unknown (e.g. a "preview" build on a real host): show the production bar, never a safe-looking one.
  return 'production';
}
