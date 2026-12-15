/**
 * Admin route -> help key. The text lives in side files (i18n/modules/<item-id>.*.json),
 * under the top-level key "adminHelp". Later items (AR10) add rows here.
 */
export const ADMIN_HELP: Record<string, string> = {};

export function helpKeyForRoute(route: string): string | undefined {
  return ADMIN_HELP[route];
}
