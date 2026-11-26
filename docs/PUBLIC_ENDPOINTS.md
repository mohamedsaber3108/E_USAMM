# Public endpoints (AllowAny) — T-08 classification

Source: grep of `backend/api` on `origin/main` (9a69a5c). Imports and comments are not counted.

**60 real uses.** 53 are `permission_classes = [AllowAny]` or `@permission_classes([AllowAny])` (the number in the plan).
7 more are `get_permissions()` returning `AllowAny()` (careers 1, gamification 2, knowledge 4). All 60 are listed below.

Prefix for every route: `/api/v1/`.

Decisions: **P** = public by design. **L** = needs login. **R** = needs role.
Status: **done** = changed in this PR. **fix later** = not changed here (other apps are a later PR). **ok** = no change needed.

## Totals

| Decision | Rows |
|---|---|
| P public by design | 59 uses |
| L needs login | 1 use (payments providers, done) |
| R needs role | 0 |
| Routes inside a P use that need a fix | 3 (promotion `apply`, simulation `leaderboard`, bundle detail, all fix later) |

## Payments and legal (changed in this PR)

| # | File:line | View | Route | Method | What it does | Decision | Reason | Status |
|---|---|---|---|---|---|---|---|---|
| 1 | payments/views.py:236 | payment_webhook | `payments/webhook/<provider>/` | POST | Provider callback, settles an order | P | Providers call it with no login. Safety comes from the gateway signature check. Every real gateway is a stub today and answers 501, so no signature code exists yet to review (note only, no provider built). Change: the anonymous `WebhookEvent` write is closed for `manual` only. That provider has no webhook, so it now answers 404 before any database write. The providers `stripe`, `paymob`, `fawry` and `bank_of_alexandria` still write a row before the 501, so an anonymous caller can still add rows (fix later, T-30: write the event only after the signature check, or throttle). | done (manual only) |
| 2 | payments/views.py:315 | payment_providers | `payments/providers/` | GET | Lists providers that are switched on | L | Only the checkout page calls it, and checkout needs login. Before, anyone could see which gateways are on. Now 401 for anonymous. | done |
| 3 | payments/views.py:324 | fx_currencies | `payments/fx/currencies/` | GET | Display currency list | P | Display only, no user data. Used on public pricing. | ok |
| 4 | payments/views.py:342 | fx_rates | `payments/fx/rates/` | GET | Display exchange rates | P | Same as above. | ok |
| 5 | payments/views.py:367 | fx_convert | `payments/fx/convert/` | GET | Converts one amount for display | P | Same as above. Bad input returns 400. | ok |
| 6 | legal/views.py:56 | CurrentPoliciesView | `legal/policies/current/` | GET | Current published policies | P | Public legal text. Drafts only for staff with `?preview=1`. | ok |
| 7 | legal/views.py:84 | PolicyDetailView | `legal/policies/<slug>/` | GET | One published policy | P | Same. Drafts only for staff. | ok |
| 8 | legal/views.py:144 | ConsentPurposesView | `legal/consent-purposes/` | GET | List of consent purposes | P | Public wording shown at sign-up. | ok |
| 9 | legal/views.py:210 | CookieCategoriesView | `legal/cookie-categories/` | GET | Cookie categories | P | Needed by the cookie banner for visitors. | ok |
| 10 | legal/views.py:220 | CookiePreferencesView | `legal/cookie-preferences/` | GET, POST | Read or save cookie choices | P | Anonymous visitors must be able to save a choice. Change: GET by `consent_id` now reads only anonymous records. A record that belongs to a signed-in user is read through that user's login. Side effect: a user who saves a choice while signed in creates a user-owned record, so after logout GET by `consent_id` returns `set: false` and the banner shows again (small, safe). POST has no rate limit yet (fix later, public-write throttle). | done |
| 11 | legal/views.py:296 | ProcessorsView | `legal/processors/` | GET | Sub-processor list | P | Transparency list. | ok |

The other legal routes (accept, my acceptances, consent, privacy requests) already use `IsAuthenticated`. Privacy requests are filtered to the caller's own user. They are covered in the new test.

## Other apps (not changed in this PR)

| # | File:line | View | Route | Method | What it does | Decision | Reason | Status |
|---|---|---|---|---|---|---|---|---|
| 12 | bundles/views.py:27 | BundleViewSet | `bundles/bundles/`, `.../<id>/`, `featured`, etc. | GET | Browse bundles | P | Shop window. | ok |
| 13 | bundles/views.py:207 | BundlePromotionViewSet | `bundles/promotions/`, `valid` | GET | Browse valid promotions | P (reads) | Public reads. | ok |
| 13b | bundles/views.py:239 | same, action `apply` | `bundles/promotions/<id>/apply/` | POST | Counts one use of a promotion | L | Anonymous callers can use up a promotion's use count. Needs login (and a check that it is used at checkout, not alone) (T-31). | fix later |
| 14 | careers/views.py:42 | CareerGoalViewSet | `careers/goals/`, `.../roadmap/` | GET | Career goals | P | Public catalogue. | ok |
| 15 | careers/views.py:66 | RoadmapViewSet | `careers/roadmaps/` | GET | Roadmaps | P | Public catalogue. | ok |
| 16 | core/views.py:22 | health_check | `health/` | GET | Health status | P | Load balancer check. Check later that it shows no internal detail. | fix later |
| 17 | core/views.py:64 | contact_form | `contact/` | POST | Sends a mail to the support address | P | Visitors must be able to write. No rate limit: mail flood risk. | fix later (throttle) |
| 18 | core/views.py:93 | global_search | `search/` | GET | Search courses, simulations, knowledge, careers | P | Public catalogue. `limit=abc` raises a 500 (`int()` not guarded). | fix later |
| 19 | courses/views.py:56 | CourseCategoryViewSet | `categories/` | GET | Categories | P | Catalogue. | ok |
| 20 | courses/views.py:83 | CourseViewSet | `courses/`, `courses/<slug>/`, `.../preview/` | GET | Published courses and preview cards | P | Catalogue. Queryset is `status=published`. `content` and `enroll` actions override to login. | ok |
| 21 | courses/views.py:233 | CourseViewSet.reviews | `courses/<slug>/reviews/` | GET | Approved reviews | P | Only `is_approved`. Check which reviewer fields the serializer shows. | fix later (check) |
| 22 | courses/views.py:624 | CertificateVerificationView | `certificates/verify/<code>/` | GET | Check a certificate code | P | Public verification by design. Only `is_public` certificates. | ok |
| 23 | courses/views.py:672 | DomainViewSet | `domains/` | GET | Domains | P | Catalogue. | ok |
| 24 | courses/views.py:682 | DomainsWithCategoriesView | `domains/with-categories/` | GET | Domains with categories | P | Catalogue. | ok |
| 25 | courses/views.py:765 | rss_feed | `courses/feed/` | GET | RSS feed | P | Public feed. | ok |
| 26 | courses/views.py:815 | course_json_ld | `courses/<slug>/json-ld/` | GET | SEO data | P | Public SEO data. | ok |
| 27 | courses/views_pricing.py:33 | CoursePricingViewSet | `pricing/courses/` | GET | Course prices | P | Public prices. The PATCH route uses `CanEditPricing` (get_permissions). | ok |
| 28 | courses/views_pricing.py:72 | BundlePricingViewSet | `pricing/bundles/` | GET | Bundle prices | P | Public prices. The PATCH route uses `IsAdminUser`. | ok |
| 29 | courses/views_bundle.py:18 | LandingBundlesView | `bundles/landing/` | GET | Landing bundles | P | Shop window. | ok |
| 30 | courses/views_bundle.py:34 | BundleListView | `bundles/` | GET | Bundles | P | Shop window. | ok |
| 31 | courses/views_bundle.py:59 | BundleDetailView | `bundles/<id>/` | GET | One bundle | P (list only); detail leaks personal bundles; fix later (T-29) | The queryset has no `is_official` or `user=None` filter, so an anonymous caller can read a personal Masar AI bundle by id. The list view does filter. | fix later |
| 32 | gamification/views.py:43 | BadgeViewSet | `gamification/badges/` | GET | Badge catalogue | P | Public catalogue. | ok |
| 33 | gamification/views.py:157 | ChallengeViewSet | `gamification/challenges/` | GET | Active challenges | P | Public catalogue. | ok |
| 34 | knowledge/views.py:42 | SourceTagViewSet | `knowledge/tags/` | GET (list, retrieve) | Source tags | P | Writes are `IsAdminUser`. | ok |
| 35 | knowledge/views.py:59 | SourceCollectionViewSet | `knowledge/collections/` | GET (list, retrieve) | Collections | P | Writes are `IsAdminUser`. | ok |
| 36 | knowledge/views.py:81 | KnowledgeSourceViewSet | `knowledge/sources/`, `by-topic`, `citations` | GET | Knowledge sources | P | Writes are `IsAdminUser`. Not checked: whether the queryset hides unverified sources. | fix later (check) |
| 37 | knowledge/views.py:115 | ContentCitationViewSet.for_content | `knowledge/citations/for-content/` | GET | Citations for one content item | P | Other actions are `IsAdminUser`. | ok |
| 38 | marketing/views.py:23 | BrandAssetsView | `marketing/brand-assets/` | GET | Brand assets | P | Public marketing. | ok |
| 39 | marketing/views.py:37 | LandingPageContentView | `marketing/landing-content/` | GET | Landing text | P | Public marketing. | ok |
| 40 | marketing/views.py:51 | TestimonialsView | `marketing/testimonials/` | GET | Testimonials | P | Public marketing. | ok |
| 41 | marketing/views.py:61 | FeaturedTestimonialsView | `marketing/testimonials/featured/` | GET | Featured testimonials | P | Public marketing. | ok |
| 42 | marketing/views.py:78 | WelcomeMessageView | `marketing/welcome-message/` | GET | Welcome message by audience | P | Works for anonymous and signed-in users. | ok |
| 43 | practice/views.py:34 | PracticeProblemListView | `practice/problems/` | GET | Browse problems | P | Catalogue. | ok |
| 44 | practice/views.py:62 | PracticeProblemDetailView | `practice/problems/<id>/` | GET | One problem | P | Catalogue. The serializer returns `expected_output` to everyone, which can be the answer for output-type problems. | fix later (check) |
| 45 | simulations/views.py:61 | SimulationTemplateViewSet | `simulations/templates/`, `featured` | GET | Simulation catalogue | P | Catalogue. | ok |
| 45b | simulations/views.py:190 | same, action `leaderboard` | `simulations/templates/<slug>/leaderboard/` | GET | Top 50 results | L | Returns user id, full name and avatar of learners to anyone. Needs login, or hide the names. | fix later |
| 46 | simulations/views.py:695 | DomainSpecializationViewSet | `simulations/specializations/` | GET | Specializations | P | Catalogue. | ok |
| 47 | simulations/views.py:722 | CareerJourneyViewSet | `simulations/career-journeys/` | GET | Career journeys | P | Catalogue. | ok |
| 48 | simulations/views.py:756 | SimulationSequenceViewSet | `simulations/sequences/` | GET | Sequences | P | Catalogue. | ok |
| 49 | simulations/views_risk_mitigation.py:115 | RecommendationReasonViewSet | `simulations/recommendation-reasons/` | GET | Reason texts | P | Static texts. | ok |
| 50 | users/cognito_views.py:66 | CognitoRegisterView | `cognito/register/` | POST | Sign up | P | Must be open. Needs a rate limit (fix later). | fix later (throttle) |
| 51 | users/cognito_views.py:113 | CognitoVerifyEmailView | `cognito/verify-email/` | POST | Confirm e-mail code | P | Pre-login step. | ok |
| 52 | users/cognito_views.py:147 | CognitoResendCodeView | `cognito/resend-code/` | POST | Resend code | P | Pre-login step. Needs a rate limit. | fix later (throttle) |
| 53 | users/cognito_views.py:179 | CognitoLoginView | `cognito/login/` | POST | Log in | P | Must be open. | ok |
| 54 | users/cognito_views.py:264 | CognitoMFAVerifyView | `cognito/mfa/verify/` | POST | Second factor | P | Pre-login step. | ok |
| 55 | users/cognito_views.py:326 | CognitoForgotPasswordView | `cognito/forgot-password/` | POST | Start reset | P | Pre-login step. Needs a rate limit. | fix later (throttle) |
| 56 | users/cognito_views.py:362 | CognitoResetPasswordView | `cognito/reset-password/` | POST | Finish reset | P | Pre-login step. | ok |
| 57 | users/social_views.py:53 | GoogleSocialLoginView | `social/google/` | POST | Google sign-in | P | Must be open. | ok |
| 58 | users/social_views.py:107 | GitHubSocialLoginView | `social/github/` | POST | GitHub sign-in | P | Must be open. | ok |
| 59 | users/views.py:42 | RateLimitedLoginView | `login/` | POST | Log in with rate limit | P | Must be open. | ok |
| 60 | users/views.py:89 | ResetPasswordView | `user/reset-password/` | POST | Password reset | P | Pre-login step. | ok |

Rows 13b and 45b are single routes inside the uses in rows 13 and 45. They are not extra uses.

## Not verified

- Anonymous calls were made in tests only for payments and legal. The other rows are read from code, not called.
- Whether sub-routes of other apps add their own permission was read only where the table says so.
- The public-read throttle scope (`public_read`) and the human Arabic error messages are not in this PR.
