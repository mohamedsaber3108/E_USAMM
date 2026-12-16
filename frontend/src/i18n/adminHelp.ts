/**
 * Admin route -> help key. The text lives in side files (i18n/modules/<item-id>.*.json),
 * under the top-level key "adminHelp". Later items (AR10) add rows here.
 * CLOSE-1 rows (text in modules/close1.*.json; the Arabic is draft_ai until the owner reads it).
 */
export const ADMIN_HELP: Record<string, string> = {
  '/admin/programs/:id/deck-settings': 'adminHelp.programDeckSettings',
  '/admin/programs/:id/cohorts/:cid': 'adminHelp.cohort',
  '/admin/programs/cohorts': 'adminHelp.cohortsDashboard',
};

/** Help text for a key in the current language, or null when the key is missing (never a raw key). */
export function helpText(i18n: { exists: (k: string) => boolean; t: (k: string) => string }, key?: string): string | null {
  return key && i18n.exists(key) ? i18n.t(key) : null;
}

export function helpKeyForRoute(route: string): string | undefined {
  return ADMIN_HELP[route];
}
