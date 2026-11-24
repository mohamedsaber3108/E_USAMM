# Live Browser Verification Checklist — edu.usamif.com (2026-10-18)

Production state under test: `fb97b14`. No policies published, no FX rates
configured, providers = manual only. **This is read-only verification — do not
change production while verifying.**

Mark each item: **PASS / FAIL / NOT APPLICABLE / BLOCKED**.
Test in a desktop browser and a mobile width (DevTools device toolbar or a phone).
Suggested browsers: one Chromium-based + one other if available. Hard-refresh
(Ctrl/Cmd+Shift+R) so you get the new build, not a cached bundle.

Context note (expected states, so you don't false-FAIL):
- Legal policies are intentionally **unpublished** → public legal pages/links should
  show "not available / coming soon / empty", NOT real policy text. That is PASS.
- No FX rates configured → non-EGP currencies should show no conversion / EGP
  fallback, optionally labelled estimate. That is PASS.
- Providers manual-only → paid checkout should reach an honest pending/unavailable
  state, never a "payment successful" screen. That is PASS.

---

## 1. Arabic / English

| # | Item | How to check | Result |
|---|------|--------------|--------|
| 1.1 | Language switch EN→AR | Use the language toggle; UI text changes to Arabic | |
| 1.2 | Language switch AR→EN | Toggle back; UI returns to English | |
| 1.3 | Language persists | Reload after switching; language is retained | |
| 1.4 | RTL layout in Arabic | `dir="rtl"`; content/nav mirror to right-to-left | |
| 1.5 | LTR layout in English | `dir="ltr"`; normal left-to-right | |
| 1.6 | Navbar (EN) | Links/labels render, no raw keys, aligned | |
| 1.7 | Navbar (AR) | Translated + RTL-aligned, no overflow | |
| 1.8 | Footer (EN) | Links/labels correct, legal links present | |
| 1.9 | Footer (AR) | Translated + RTL, links present | |
| 1.10 | Mobile menu (EN) | Hamburger opens/closes, links work | |
| 1.11 | Mobile menu (AR) | Opens from correct side (RTL), links work | |
| 1.12 | No missing translation keys | Scan for raw keys like `navbar.home` / `checkout.title` | |
| 1.13 | No broken layouts on switch | No overlap/clipping/overflow after EN↔AR | |

## 2. Legal

| # | Item | How to check | Result |
|---|------|--------------|--------|
| 2.1 | Legal Center page loads | Visit `/legal` | |
| 2.2 | Privacy Policy | Open from Legal Center/footer | |
| 2.3 | Terms of Service | Open from Legal Center/footer | |
| 2.4 | Cookie Policy | Open from Legal Center/footer | |
| 2.5 | Refund & Cancellation Policy | Open from Legal Center/footer | |
| 2.6 | Payment Terms | Open from Legal Center/footer | |
| 2.7 | Privacy Center page loads | Visit `/privacy` (or linked route) | |
| 2.8 | Signup legal links | On `/register`, links to Terms/Privacy open correctly | |
| 2.9 | Checkout legal links | On `/checkout/...`, Payment Terms/Refund/ToS links open | |
| 2.10 | Cookie banner appears | First visit (clear cookies) shows the consent banner | |
| 2.11 | Cookie preferences | Open preferences; accept/reject categories works | |
| 2.12 | **Unpublished drafts NOT public** | Policy bodies show "not available/empty", NOT real draft text | |

> 2.12 is the key safety check. Published count is 0 server-side; the UI must not
> surface draft content. Real policy text appearing publicly = **FAIL**.

## 3. EGP (base currency)

| # | Item | How to check | Result |
|---|------|--------------|--------|
| 3.1 | Catalog prices in EGP | `/courses` — prices shown with EGP (E£ / "EGP") | |
| 3.2 | Course detail price in EGP | Open a paid course; price is EGP | |
| 3.3 | Pricing page in EGP | `/pricing` — plan/bundle prices in EGP | |
| 3.4 | Checkout total in EGP | Paid `/checkout/...` — total + "charged in EGP" note | |
| 3.5 | Admin price display (if accessible) | If you can see admin price fields, EGP shown | |
| 3.6 | EGP is authoritative/base | EGP is the real number everywhere; others are estimates only | |

## 4. FX (display-only; no rates configured yet)

| # | Item | How to check | Result |
|---|------|--------------|--------|
| 4.1 | Currency selector visible | Selector present in navbar/pricing | |
| 4.2 | EGP is default | Default selection is EGP on first load | |
| 4.3 | No conversion w/o rate | Pick USD/SAR/AED → price stays EGP (no fake converted number) | |
| 4.4 | Safe fallback to EGP | Non-EGP shows EGP amount (optionally "estimate unavailable") | |
| 4.5 | Estimate label (future rates) | NOT APPLICABLE now (no rates); confirm no misleading "converted" shown | |
| 4.6 | Switching never changes EGP base | Toggle currencies repeatedly; underlying EGP amount is unchanged | |

> With no rates, 4.3/4.4 should show EGP (fallback). 4.5 is NOT APPLICABLE until a
> manual rate is added later. 4.6: repeated switching must never compound/alter the base.

## 5. Checkout

| # | Item | How to check | Result |
|---|------|--------------|--------|
| 5.1 | Free course enrolls directly | Open a FREE course → enroll works without checkout | |
| 5.2 | Paid course routes to checkout | Paid course "Buy now" → navigates to `/checkout/<slug>` | |
| 5.3 | Paid cannot silently enroll | Paid course never grants access without checkout | |
| 5.4 | Legal links visible at checkout | Payment Terms / Refund / ToS links present | |
| 5.5 | Acceptance checkbox required | Proceed disabled until the accept box is ticked | |
| 5.6 | Provider-unavailable honest state | Proceeding → honest pending/"not yet available", no success | |
| 5.7 | No fake payment success | No "payment successful" screen appears (manual-only providers) | |

> Use a test/non-paying account. Do NOT attempt a real payment. Expected: paid
> checkout ends in an honest pending state, never a success confirmation.

## 6. Responsive

| # | Item | How to check | Result |
|---|------|--------------|--------|
| 6.1 | Desktop (EN/LTR) | Full-width layout correct | |
| 6.2 | Desktop (AR/RTL) | Full-width mirrored correctly | |
| 6.3 | Mobile width (EN/LTR) | ~375–414px: nav, pages, checkout usable | |
| 6.4 | Mobile width (AR/RTL) | ~375–414px: RTL layout, menu from correct side | |
| 6.5 | No horizontal scroll/overflow | No clipped text or sideways scroll at mobile width | |

---

## Summary

- Total items: 43
- PASS: ___  FAIL: ___  NOT APPLICABLE: ___  BLOCKED: ___
- Overall browser verdict: **LIVE VERIFIED / PARTIALLY VERIFIED / FAILED**
- Notes / FAIL details (item # + what you saw):
  -

After this is complete we decide separately whether to publish approved policies,
add manual FX rates, or configure the real payment provider. Until then production
remains unchanged at `fb97b14`.
