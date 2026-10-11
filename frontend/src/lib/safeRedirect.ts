/**
 * safeRedirect — resolve a post-login/return destination that is guaranteed to
 * be an INTERNAL, same-origin path.
 *
 * Why: Login/Register read a `?redirect=` param and navigate there after auth.
 * Without validation that is an open-redirect vector (e.g. `?redirect=https://evil.com`
 * or `?redirect=//evil.com`). This helper only ever returns a path that starts
 * with a single `/` and is not a protocol-relative or absolute URL, so the app
 * can never be bounced to an external origin. Deep links from the USAM Master
 * website (e.g. `/practice`, `/ai-coach`) therefore survive login safely.
 *
 * @param raw      the untrusted redirect value (already URL-decoded or not)
 * @param fallback where to go when the value is missing/unsafe (default "/")
 */
export function safeRedirect(raw: string | null | undefined, fallback = '/'): string {
  if (!raw) return fallback;

  let value = raw.trim();
  // The value may arrive URL-encoded (we encode it in ProtectedRoute).
  try {
    value = decodeURIComponent(value);
  } catch {
    /* keep raw value if it isn't valid encoding */
  }

  // Must be a root-relative path: exactly one leading slash.
  // Rejects: "https://…", "http://…", "//evil.com", "javascript:…", "\\evil",
  // backslash tricks, and empty strings.
  if (!value.startsWith('/')) return fallback;
  if (value.startsWith('//')) return fallback;
  if (value.startsWith('/\\') || value.includes('\\')) return fallback;

  // Guard against embedded control chars / whitespace that some browsers strip.
  if (/[\u0000-\u001f\u007f]/.test(value)) return fallback;

  // Reject anything that still parses as having a scheme or host.
  // (A valid internal path has no scheme; new URL() with a base keeps it same-origin.)
  try {
    const url = new URL(value, 'https://internal.local');
    if (url.origin !== 'https://internal.local') return fallback;
    // Return path + query + hash only — never the origin.
    return `${url.pathname}${url.search}${url.hash}` || fallback;
  } catch {
    return fallback;
  }
}
