# Design tokens

Read from the code on main 6ac52b4. Paths are under `frontend/`. Format: `file:line`.
Colour values are HSL triplets (`H S% L%`) used as `hsl(var(--name))`.

## 1. Colours (light, `:root`)

Block: `src/index.css:17-107` (original variables 17-78, WT-04 semantic additions 80-106, see section 9). Tailwind mapping: `tailwind.config.ts:67-170` (WT-04 `surface`, `text`, `state` at 68-87; original colours from 88). Line numbers checked on branch `eusam/feat-wt04-color-tokens`.

| Token | Value | index.css | Tailwind class |
|---|---|---|---|
| `--background` / `--foreground` | `180 15% 97%` / `180 70% 13%` | 18-19 | `background`, `foreground` (91-92) |
| `--card` / `--card-foreground` | `0 0% 100%` / `180 70% 13%` | 21-22 | `card` (132-) |
| `--popover` / `-foreground` | `0 0% 100%` / `180 70% 13%` | 24-25 | `popover` |
| `--primary` / `-foreground` | `178 70% 13%` / `0 0% 100%` | 27-28 | `primary` |
| `--secondary` / `-foreground` | `180 15% 92%` / `180 70% 13%` | 30-31 | `secondary` |
| `--muted` / `-foreground` | `0 0% 95%` / `0 0% 40%` | 33-34 | `muted` |
| `--accent` / `-foreground` | `180 20% 92%` / `180 70% 13%` | 36-37 | `accent` |
| `--destructive` / `-foreground` | `0 84% 60%` / `0 0% 100%` | 39-40 | `destructive` |
| `--success` / `-foreground` | `160 84% 39%` / `0 0% 100%` | 42-43 | `success` |
| `--warning` / `-foreground` | `38 92% 50%` / `0 0% 100%` | 45-46 | `warning` |
| `--info` / `-foreground` | `217 91% 60%` / `0 0% 100%` | 48-49 | `info` |
| `--border`, `--input` | `180 12% 88%` | 51-52 | `border`, `input` |
| `--ring` | `178 70% 13%` | 53 | `ring` |
| `--deep-teal` | `178 70% 13%` | 58 | `usam-teal` |
| `--light-gray` | `0 0% 95%` | 59 | `usam-light` |
| `--pure-black` | `0 0% 0%` | 60 | none |
| `--medium-gray` | `0 0% 78%` | 61 | `usam-gray` |
| `--accent-teal` | `178 45% 70%` | 62 | `usam-accent` |
| `--card-red/green/blue/yellow/black` | `0 84% 60%`, `160 84% 39%`, `217 91% 60%`, `45 93% 47%`, `0 0% 10%` | 65-69 | `card-red` ... (135-139) |
| `--sidebar-*` (8 tokens) | background, foreground, primary, primary-foreground, accent, accent-foreground, border, ring | 71-78 | `sidebar` (160-169) |

Hard-coded palette in Tailwind (not variables): see section 8.

## 2. Dark mode variables

- Switch: class strategy, `tailwind.config.ts:4` (`darkMode: ["class"]`). The `dark` class is set on the root element.
- Override block: `.dark` at `src/index.css:110-192`.
- Overridden before WT-04 (same names as light): background 111, foreground 112, card 114-115, popover 117-118, primary 120-121, secondary 123-124, muted 126-127, accent 129-130, destructive 132-133, border 135, input 136, ring 137, sidebar-* 139-146.
- NOT overridden in `.dark` (they keep light values): `--light-gray`, `--medium-gray`, `--pure-black`, `--radius`. Check contrast before using these on dark surfaces.
- WT-04 changed how 13 existing variables look in dark mode (10 got a dark value, 3 foregrounds got a dark value). See section 9.
- Dark-only hard-coded rules for the onboarding popover: `src/index.css:470, 482, 493, 537, 546, 561-564`.

## 3. Spacing

- No custom spacing scale. `tailwind.config.ts` has no `spacing` key, so the Tailwind default (4px step) applies.
- Only custom layout values: `container.center` (9), `container.padding: "2rem"` (10), `container.screens.2xl: "1400px"` (11-12).
- `theme.extend` starts at line 15.

## 4. Radius

- Base variable: `--radius: 0.75rem` at `src/index.css:55` (not overridden in `.dark`).
- Tailwind (`tailwind.config.ts:171-175`): `rounded-lg` = `var(--radius)` (172), `rounded-md` = `calc(var(--radius) - 2px)` (173), `rounded-sm` = `calc(var(--radius) - 4px)` (174).

## 5. Type scale

Fonts self-hosted, `src/index.css:2-9` (IBM Plex Sans 400-700 latin, IBM Plex Sans Arabic 400-700 arabic).

| Family class | Stack | tailwind.config.ts |
|---|---|---|
| `font-heading` | IBM Plex Sans, IBM Plex Sans Arabic, sans-serif | 23 |
| `font-body` | same as heading | 24 |
| `font-arabic` | IBM Plex Sans Arabic, IBM Plex Sans, Noto Sans Arabic, sans-serif | 27 |
| `font-arabic-heading` | IBM Plex Sans Arabic, IBM Plex Sans, sans-serif | 28 |

RTL font rule: `src/index.css:422-425` (block starts at the first `[dir="rtl"]` rule, line 422).

Sizes, `tailwind.config.ts:30-46` (size / line height):

| Class | Size / line | Line |
|---|---|---|
| `text-xs` | 11 / 16 | 31 |
| `text-sm` | 13 / 18 | 32 |
| `text-base` | 15 / 22 | 33 |
| `text-lg` | 17 / 26 | 34 |
| `text-xl` | 20 / 28 | 35 |
| `text-2xl` | 24 / 32 | 36 |
| `text-3xl` | 30 / 38 | 37 |
| `text-4xl` | 36 / 44 | 38 |
| `text-5xl` | 48 / 56 | 39 |
| `text-6xl` | 60 / 68 | 40 |
| `text-7xl` | 72 / 80 | 41 |
| `text-h1` | clamp(36px, 5vw, 48px) | 42 |
| `text-h2` | clamp(28px, 4vw, 36px) | 43 |
| `text-h3` | clamp(20px, 3vw, 24px) | 44 |
| `text-body` | clamp(14px, 2vw, 16px) | 45 |

Note: the default Tailwind sizes are overridden (`base` is 15px, not 16px).

## 6. Motion durations and easing

Source of truth: `src/styles/motion-tokens.css` (same values in `src/styles/motion-tokens.json`). Imported at `src/index.css:10`.

| Variable | Value | motion-tokens.css |
|---|---|---|
| `--usam-motion-duration-hover` | 160ms | 4 |
| `--usam-motion-duration-page-fade` | 250ms | 5 |
| `--usam-motion-duration-page-fade-admin` | 150ms | 6 |
| `--usam-motion-duration-dialog` | 200ms | 7 |
| `--usam-motion-duration-sidebar` | 250ms | 8 |
| `--usam-motion-duration-stagger` | 40ms | 9 |
| `--usam-motion-duration-chart-draw` | 600ms | 10 |
| `--usam-motion-duration-hero` | 5000ms | 11 |
| `--usam-motion-easing-standard` | cubic-bezier(0.22, 1, 0.36, 1) | 13 |
| `--usam-motion-easing-drawer` | cubic-bezier(0.32, 0.72, 0, 1) | 14 |
| `--usam-motion-distance-rise` | 8px | 16 |
| `--usam-motion-distance-slide` | 16px | 17 |
| `--usam-motion-dialog-scale-from` | 0.96 | 18 |

- Reduced motion: `@media (prefers-reduced-motion: reduce)` sets all eight durations to `0.01ms`, `motion-tokens.css:21-31`. JSON: `motion-tokens.json` key `reducedMotion`. Another reduced-motion block: `src/index.css:392`.
- Tailwind utilities: `duration-hover` (`tailwind.config.ts:17`), `duration-dialog` (18), `duration-sidebar` (19), `ease-drawer` and `ease-standard` (21). Only these three durations are exposed; page-fade, stagger, chart-draw and hero have no utility.
- Keyframes `tailwind.config.ts:176-221`; animations `222-234` use fixed `ease-out`, `linear` and `ease-in-out` times (for example `fade-in 0.5s ease-out`). They do NOT use the motion tokens. Also in `src/index.css`: shimmer 245, gradient-shift 285, `transition: all 0.15s ease` 513.

## 7. Other CSS variables

- `--radix-accordion-content-height` is set by Radix, used at `tailwind.config.ts:179, 182`. Not a design token.

## 8. Hard-coded colours that bypass the variables

### 8.1 Tailwind config (known debt)

| Entry | File:line | Value |
|---|---|---|
| `accent.orange` | `tailwind.config.ts:124` | `hsl(25, 95%, 58%)` |
| `accent.purple` | `tailwind.config.ts:125` | `hsl(270, 75%, 60%)` |
| `accent.emerald` | `tailwind.config.ts:126` | `hsl(160, 84%, 45%)` |
| `teal` 50-950 (11 steps) | `tailwind.config.ts:142-152` | fixed HSL, no variable, same in dark mode |
| `pulse-glow` shadow | `tailwind.config.ts` keyframe `pulse-glow` | `rgba(10, 56, 54, ...)` |

### 8.2 Palette classes (`bg-white`, `text-gray-*`, ...)

Pattern: `(bg|text|border|ring|from|to|via|fill|stroke|divide|outline|shadow|placeholder)-<colour>(-NNN)?` where colour is white, black, gray, slate, zinc, neutral, stone, red, orange, amber, yellow, lime, green, emerald, teal, cyan, sky, blue, indigo, violet, purple, fuchsia, pink or rose. Searched in `src/**/*.{ts,tsx,js,jsx}`.

Count = lines that match, per file. **Total about 2808 lines in 100 files.** Files with 0 are not listed. The list gives per-file counts. For the exact lines, run this command (one pattern):

`grep -rnE "\b(bg|text|border|ring|from|to|via|fill|stroke|divide|outline|shadow|placeholder)-(white|black|gray|slate|zinc|neutral|stone|red|orange|amber|yellow|lime|green|emerald|teal|cyan|sky|blue|indigo|violet|purple|fuchsia|pink|rose)(-[0-9]{2,3})?\b" frontend/src --include=*.tsx --include=*.ts`

Note: `teal-*` and `accent-orange/purple/emerald` come from the Tailwind config (8.1), so they are counted here although they are defined tokens. `bg-white` and `text-gray-*` are real bypasses.

Pages (`src/pages/`):

| File | Lines |
|---|---|
| LearningPaths.tsx | 93 |
| LearningAnalytics.tsx | 90 |
| Landing.tsx | 86 |
| AdminSimulationGenerator.tsx | 84 |
| AdminUsers.tsx | 82 |
| Leaderboard.tsx | 81 |
| AdminContentStandards.tsx | 80 |
| AdminNotifications.tsx | 77 |
| CoursePlayer.tsx | 75 |
| AdminCourses.tsx | 70 |
| AdminDashboard.tsx | 70 |
| Profile.tsx | 69 |
| AdminBundles.tsx | 67 |
| AdminCertificates.tsx | 65 |
| Challenges.tsx | 63 |
| KnowledgeLibrary.tsx | 57 |
| BundleDetail.tsx | 55 |
| MyLearning.tsx | 54 |
| AdminChallenges.tsx | 50 |
| AdminRoadmaps.tsx | 50 |
| AdminKnowledge.tsx | 46 |
| Onboarding.tsx | 47 |
| AdminLearningPaths.tsx | 47 |
| Badges.tsx | 45 |
| DynamicSimulationPlayer.tsx | 39 |
| Bundles.tsx | 38 |
| CareerJourney.tsx | 37 |
| Dashboard.tsx | 36 |
| RoadmapDetail.tsx | 35 |
| Notifications.tsx | 34 |
| AdminLeaderboardAnalytics.tsx | 28 |
| CareerPaths.tsx | 26 |
| AdminSystemHealth.tsx | 25 |
| CourseDetail.tsx | 25 |
| AdminAuditLog.tsx | 24 |
| AdminFeatureFlags.tsx | 23 |
| MasarShowcase.tsx | 21 |
| AdminBackup.tsx | 18 |
| AICoach.tsx | 15 |
| AdminIntegrations.tsx | 14 |
| Pricing.tsx | 14 |
| CourseAssessment.tsx | 13 |
| CourseCatalog.tsx | 11 |
| NotFound.tsx | 6 |
| Login.tsx | 5 |
| SimulationPlayer.tsx, Simulations.tsx | 4 each |
| CertificateVerify.tsx | 3 |
| About, Categories, Contact, SimulationResultPage | 2 each |
| Checkout, LandingMotion.test, LandingMotionReduced.test, MyCareerPath, Practice, VerifyEmail | 1 each |

Components (`src/components/`):

| File | Lines |
|---|---|
| simulation/CareerMapPanel.tsx | 58 |
| CategoryIcon.tsx | 49 |
| simulation/ResultScreen.tsx | 46 |
| simulation/CommunicationInterface.tsx | 38 |
| simulation/NarrativeInterface.tsx | 36 |
| LevelProgress.tsx | 32 |
| simulation/WorkspaceInterface.tsx | 31 |
| simulation/PrioritizationInterface.tsx | 30 |
| simulation/DashboardInterface.tsx | 29 |
| LearningOnboardingModal.tsx | 28 |
| simulation/SimulationHUD.tsx | 28 |
| MasarCompanion.tsx | 27 |
| simulation/HintButton.tsx | 25 |
| AchievementPopup.tsx | 22 |
| WeeklyGoalWidget.tsx | 22 |
| simulation/AnalysisInterface.tsx | 22 |
| simulation/ConsequenceReveal.tsx | 19 |
| AIWorkspace.tsx | 18 |
| PWAPrompt.tsx | 15 |
| CodeSandbox.tsx | 14 |
| MasarSuggestions.tsx | 14 |
| CourseCard.tsx | 12 |
| admin/AdminShared.tsx | 12 |
| BundlesSection.tsx | 9 |
| SolutionsMenu.tsx | 7 |
| Header.tsx | 6 |
| LoadingSkeletons.tsx, GlobalSearch.tsx, WelcomeOverlay.tsx | 4 each |
| OptimizedImage.tsx, admin/AdminEnvBar.tsx, admin/AdminNav.tsx | 3 each |
| CategoryFilter, ExploreCoursesModal, QuickActions, animations/index | 2 each |
| CookieConsentBanner, Footer, LoadingSpinner, Navbar, StreakWidget, admin/AdminCommandPalette, admin/AdminLayout | 1 each |
| ui/alert-dialog, ui/dialog, ui/drawer, ui/sheet, ui/toast | 1 each |

Other: `src/App.tsx` 3.

### 8.3 Hex colours

Pattern: `#[0-9a-fA-F]{3,8}\b` in `src/**/*.{ts,tsx,css}`. **146 hex values in 22 files.** Three more matches are HTML entities, not colours: `pages/ForgotPassword.tsx:37`, `pages/ResetPassword.tsx:26`, `pages/ResetPassword.tsx:75`.

| File | Values | Lines |
|---|---|---|
| `src/index.css` | 21 | 462, 471, 479, 483, 489, 494, 499, 518 (2), 526 (2), 533, 534, 538, 539, 543, 547, 551, 558, 565 |
| `src/components/simulation/AnalysisInterface.tsx` | 19 | 33 (6), 102, 103, 104, 105 (2), 133, 140 (2), 179, 180, 181, 182 (2) |
| `src/pages/Landing.tsx` | 16 | 327 (3), 392, 411, 609 (2), 729 (3), 736, 819 (3), 825, 847 |
| `src/pages/AdminDashboard.tsx` | 24 | 132, 133, 134, 169, 313 (6), 422, 426, 428, 432, 441, 444, 449, 452, 502, 503, 508, 514, 519, 520 |
| `src/components/simulation/DashboardInterface.tsx` | 8 | 247, 248, 249, 251 (2), 259 (3) |
| `src/lib/onboarding/engine.ts` | 7 | 230 (2), 237, 238, 241 (2), 244 |
| `src/components/MasarCompanion.tsx` | 6 | 457 (6) |
| `src/pages/BundleDetail.tsx` | 6 | 90 (3), 147 (3) |
| `src/pages/CourseDetail.tsx` | 6 | 142 (3), 192 (3) |
| `src/components/MasarCharacter.tsx` | 5 | 120, 126, 132, 138, 147 |
| `src/components/ui/chart.tsx` | 5 | 48 (5) |
| `src/components/auth/SocialLoginButtons.tsx` | 4 | 27, 28, 29, 30 (Google brand colours, keep) |
| `src/pages/CoursePlayer.tsx` | 4 | 258, 261 (3) |
| `src/styles/mobile.css` | 4 | 877, 891, 897, 971 |
| `src/App.css` | 3 | 15, 18, 41 (Vite starter leftovers) |
| `src/components/OptimizedImage.tsx` | 3 | 43, 47, 48 |
| `src/components/CardVisualElement.tsx` | 2 | 50, 51 |
| `src/components/MasarIcon.tsx` | 1 | 15 |
| `src/pages/AdminChallenges.tsx` | 1 | 105 |
| `src/pages/Leaderboard.tsx` | 1 | 362 |

Repeated values worth a token: `#0d9488` (teal), `#0a2929` / `#0d3333` / `#0f3d3d` / `#071e1e` / `#041414` / `#0a2a2a` (dark teal gradients), `#e5e7eb`, `#6b7280`, `#374151`, `#9ca3af`, `#1f2937` (Tailwind gray hex), `#10b981`, `#f59e0b`, `#3b82f6`, `#8b5cf6`, `#ef4444`, `#14b8a6`.

### 8.4 rgb() / rgba()

Pattern: `rgba?\(` in `src/**/*.{ts,tsx,css}`. **40 values in 6 files** (34 before WT-04, which added six `rgb(0 0 0 / a)` shadow values in `src/index.css`).

| File | Values | Lines |
|---|---|---|
| `src/styles/mobile.css` | 12 | 317, 679, 720, 721, 729, 743, 758, 819, 864, 922, 938, 947 |
| `src/index.css` | 16 | 99, 100, 101, 182, 183, 184 (WT-04 shadows), 229, 234, 238, 243, 464 (2), 472 (2), 521, 528 |
| `src/lib/onboarding/engine.ts` | 5 | 166, 230, 240 (2), 241 |
| `src/lib/animations.ts` | 4 | 130, 134, 144, 149 |
| `src/pages/Landing.tsx` | 2 | 335 (2) |
| `src/components/MasarCharacter.tsx` | 1 | 348 |

### 8.5 Totals

| Kind | Count |
|---|---|
| Palette-class lines | about 2808 |
| Hex values | 146 |
| rgb()/rgba() values | 40 |
| Total | about 2994 |

Palette lines are lines, hex and rgb are values, so the total mixes units. Counts were taken with grep on 2026-12-05; they do not exclude comments or test files, except where named.

## 9. Semantic tokens (WT-04)

Added to `src/index.css` (`:root` and `.dark`) and mapped in `tailwind.config.ts`. No light value changed. No existing `:root` value changed. In dark mode, 13 existing variables now have their own dark value (listed below, ADR 12.2); before WT-04 they fell back to the light value. No page uses the new semantic tokens yet. Test: `src/design/tokens.test.ts` (every variable has both values; contrast on the pairs below). Colours are HSL triplets used as `hsl(var(--name))`.

| Variable | Light | Dark | Tailwind |
|---|---|---|---|
| `--surface-1` / `-2` / `-3` | `0 0% 100%` / `180 15% 97%` / `180 12% 93%` | `178 50% 6%` / `178 40% 10%` / `178 30% 15%` | `bg-surface-1` ... |
| `--text-1` / `-2` / `-3` | `180 70% 13%` / `180 20% 25%` / `180 10% 35%` | `0 0% 95%` / `0 0% 78%` / `0 0% 65%` | `text-text-1` ... |
| `--border-subtle` / `--border-strong` | `180 8% 52%` / `180 12% 35%` | `178 12% 50%` / `178 15% 68%` | `border-subtle`, `border-strong` |
| `--state-success` (+`-bg`) | `160 84% 18%` / `160 50% 94%` | `160 70% 70%` / `160 50% 12%` | `text-state-success`, `bg-state-success-bg` |
| `--state-warning` (+`-bg`) | `30 90% 20%` / `40 90% 93%` | `40 90% 70%` / `38 60% 12%` | same pattern |
| `--state-danger` (+`-bg`) | `0 70% 35%` / `0 80% 95%` | `0 90% 80%` / `0 50% 14%` | same pattern |
| `--state-info` (+`-bg`) | `217 80% 35%` / `217 85% 95%` | `217 95% 80%` / `217 50% 14%` | same pattern |
| `--focus-ring` | `178 70% 13%` | `178 55% 70%` | `ring-focus` |
| `--target-min` | `24px` | `24px` | `min-w-target`, `min-h-target` |
| `--shadow-1/2/3` | soft black shadows | stronger black shadows | `shadow-level-1/2/3` |
| `--z-base/sticky/dropdown/overlay/modal/toast` | `0/10/20/30/40/50` | same | `z-base` ... `z-toast` |

Dark values for existing variables (light values unchanged). Old dark value = the light value, which was used because `.dark` had no entry.

| Variable | Old dark | New dark | Real uses in `src/` |
|---|---|---|---|
| `--success` | `160 84% 39%` | `160 70% 45%` | many `text-success`, `bg-success` |
| `--warning` | `38 92% 50%` | `38 92% 55%` | many `text-warning` |
| `--info` | `217 91% 60%` | `217 91% 68%` | `text-info`, `from-info` |
| `--card-red` | `0 84% 60%` | `0 72% 58%` | none |
| `--card-green` | `160 84% 39%` | `160 70% 45%` | none |
| `--card-blue` | `217 91% 60%` | `217 91% 68%` | none |
| `--card-yellow` | `45 93% 47%` | `45 93% 55%` | none |
| `--card-black` | `0 0% 10%` | `0 0% 85%` | none |
| `--deep-teal` (`usam-teal`) | `178 70% 13%` | `178 55% 33%` | `CategoryFilter.tsx:12` (gradient start, with `text-white`) |
| `--accent-teal` (`usam-accent`) | `178 45% 70%` | `178 45% 30%` | `CategoryFilter.tsx:12` (gradient end, with `text-white`) |
| `--success-foreground` | `0 0% 100%` | `178 80% 8%` | `Simulations.tsx:340`, `SimulationHistory.tsx:259` |
| `--warning-foreground` | `0 0% 100%` | `178 80% 8%` | none |
| `--info-foreground` | `0 0% 100%` | `178 80% 8%` | none |

Why `--deep-teal` is `178 55% 33%` and not a light teal: its only real use puts `text-white` on it, so it must stay dark enough for white text (4.56:1). It still reads as a fill on the dark page (4.03:1 on `--background`, 3:1 or more). It is not for body text on dark; use `--primary` for that.

Known gap, needs a page edit (not token-fixable): hard-coded `text-white` on `bg-success` (`MyCareerPath.tsx:135`) and on `from-info` (`AICoach.tsx:53, 62`) is under 4.5:1 in dark mode. It was already under 4.5:1 before WT-04 (success 2.59, info 3.63; now 2.27 and 2.75). A token cannot fix both these and the many `text-success`/`text-info` uses on the dark page. See `.usam-ops/plan/reports/wt04-fix1.md`.

Contrast rules tested: text pairs 4.5:1 (text-1/2/3 on surface-1/2/3; state text on its `-bg` and on surface-1); real dark uses 4.5:1 (success/warning/info text on `--background` and `--card`; the three foregrounds on their fills; white on `--deep-teal` and `--accent-teal`); 3:1 (`--deep-teal` on `--background`, borders on surface-1 and surface-2, focus ring on all three surfaces).
