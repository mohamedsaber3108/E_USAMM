/**
 * WT-51 build switch. Set VITE_WT_AUTH_FLOW=1 (or "true") at build time to turn on the
 * auth flow polish. Unset = exactly the old behaviour. Read on each call so tests can stub it.
 * No endpoint: this is a front-end only deploy-time switch.
 */
export function isAuthFlowOn(): boolean {
  const v = String(import.meta.env.VITE_WT_AUTH_FLOW ?? '').trim().toLowerCase();
  return v === '1' || v === 'true';
}

/** Login URL that carries a return path, encoded so '?', '&' and '#' in a slug cannot leak out. */
export function loginUrlWithRedirect(path: string): string {
  return `/login?redirect=${encodeURIComponent(path)}`;
}
