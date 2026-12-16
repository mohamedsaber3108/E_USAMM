/**
 * Admin route -> help key. The text lives in side files (i18n/modules/<item-id>.*.json),
 * under the top-level key "adminHelp". Later items (AR10) add rows here.
 */
export const ADMIN_HELP: Record<string, string> = {};

/** Help text for a key in the current language, or null when the key is missing (never a raw key). */
export function helpText(i18n: { exists: (k: string) => boolean; t: (k: string) => string }, key?: string): string | null {
  return key && i18n.exists(key) ? i18n.t(key) : null;
}

export function helpKeyForRoute(route: string): string | undefined {
  return ADMIN_HELP[route];
}
