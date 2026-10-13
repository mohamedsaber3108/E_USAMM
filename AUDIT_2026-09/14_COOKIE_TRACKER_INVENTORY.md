# Cookie & Third-Party Tracker Inventory — E-USAM Frontend

Status: **LOCALLY VERIFIED (build-checked, code-audited)** — not yet staging/live verified.
Date: 2026-09-03
Scope: full sweep of `frontend/` for third-party scripts, analytics SDKs, and
cookie-setting code. Method: `grep` across `frontend/src/**` and
`frontend/index.html` for known tracker domains/APIs
(`googletagmanager`, `google-analytics`, `gtag`, `facebook`/`fbq`, `hotjar`,
`clarity.ms`, `mixpanel`, `amplitude`, `segment`, `intercom`, `plausible`,
`document.cookie`, dynamic `createElement('script')`), plus manual read of each hit.

## Summary finding

**No cookie-setting third-party tracker currently loads in the application.**
The only persistent client-side storage set by the app is a first-party UI
preference cookie and the consent record itself. The analytics layer exists in
code but is dormant and is now consent-gated by default.

## Inventory

| # | Resource | Where | Loads when | Cookies? | Tier | Consent gate |
|---|----------|-------|------------|----------|------|--------------|
| 1 | Google Fonts (`fonts.googleapis.com`, `fonts.gstatic.com`) | `frontend/index.html` `<link>` | Unconditionally, every page | Google Fonts CSS/font delivery sets no cookies; `gstatic` is a static CDN | Necessary (styling) | N/A (no cookies) — see note |
| 2 | Google Identity Services (`accounts.google.com/gsi/client`) | `frontend/src/components/auth/SocialLoginButtons.tsx` (dynamic `createElement('script')`) | Only on auth pages, and only if `GOOGLE_CLIENT_ID` is set | Google may set auth cookies for the sign-in flow | Strictly necessary (user-initiated authentication) | Not gated — user-initiated, functionally required for "Continue with Google" |
| 3 | Plausible (`window.plausible`) | `frontend/src/lib/analytics.ts` | **Never injected by the app** — no `<script>` exists in `index.html`; calls are guarded by `window.plausible` AND now by analytics consent | Plausible is cookieless by design | Analytics | **Gated** — `analytics` consent required (`setAnalyticsConsent`) |
| 4 | Sidebar state cookie (`document.cookie`) | `frontend/src/components/ui/sidebar.tsx` | When the user toggles the sidebar | First-party, UI state only, no PII | Strictly necessary (UI preference) | Always allowed (necessary) |
| 5 | Consent storage (`usam_cookie_consent_v1`, `usam_cookie_consent_id`) | `frontend/src/contexts/CookieConsentContext.tsx` (localStorage) | On first consent decision | First-party localStorage, anonymous consent id | Strictly necessary (consent record) | Exempt (consent mechanism itself) |

## Trackers explicitly NOT present

Confirmed absent via code search: Google Analytics / GTM / gtag, Facebook Pixel,
Hotjar, Microsoft Clarity, Mixpanel, Amplitude, Segment, Intercom. No ad/marketing
pixels of any kind.

## Hardening applied this task

`frontend/src/lib/analytics.ts` is a framework-agnostic module and could not
import the React consent context directly. It is now **off by default**:

- Added module-level `analyticsConsentGranted = false`.
- Added `setAnalyticsConsent(granted: boolean)` export.
- `canTrack()` requires BOTH analytics consent granted AND `window.plausible`
  present before any event fires.
- `CookieConsentContext` calls `setAnalyticsConsent(prefs.analytics)` via
  `useEffect` whenever the analytics decision changes.

Result: even if a Plausible (or other `window.plausible`-compatible) script is
later added, analytics events are suppressed until the visitor explicitly grants
analytics consent — correct-by-construction, no code change needed at that time
beyond adding the (consent-gated) script tag.

## Items flagged for owner / legal review

- **Google Fonts (self-host decision)** — `REQUIRES LEGAL REVIEW`. Loading fonts
  from Google's CDN transmits the visitor IP to Google. Under strict EU/GDPR
  interpretations this has been challenged. Options: (a) keep CDN loading (common,
  low-risk, documented in cookie/privacy policy), or (b) self-host the font files
  to eliminate the third-party request. No code change made — this is a
  policy/legal call for the owner.
- **Google Identity Services cookie disclosure** — the cookie/privacy policy must
  disclose that choosing "Continue with Google" involves Google and may set
  Google cookies. This is authentication, not tracking, so it is treated as
  strictly necessary and is not consent-gated.
- **Plausible go-live** — if/when analytics is actually enabled, add the Plausible
  script tag conditionally (behind `hasConsent('analytics')`) and confirm the
  self-hosted vs. plausible.io endpoint in the privacy policy. Since Plausible is
  cookieless, legal may classify it as necessary-tier; `REQUIRES LEGAL REVIEW`.

## Verification

- `tsc --noEmit -p tsconfig.json` → exit 0 (clean).
- `vite build` → exit 0 (built in ~15s).
- Code-audited; **not** yet verified against a running staging/live site with a
  browser cookie/network inspector. That step remains for staging verification.
