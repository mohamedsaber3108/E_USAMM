# T-19 Pricing and packages recommendation (research only)

Status: recommendation for the owner. **No final prices are stated.** Every number is a candidate or an observed value, with its source.

Tags: **[V]** verified on a provider page. **[V-2nd]** seen on a third-party page only. **[IN]** from the owner's research pack. **[REPO]** read in this repo. **[A]** my judgment or my own arithmetic.

Sources: `_shared/PRICING_RESEARCH.md` (r1, 2026-11-26), `.usam-ops/plan/PLAN.md` T-19 (about line 179), `backend/services/ai_budget.py`, `.usam-ops/plan/DEPLOY_BATCH.md` (PR 26), `backend/api/payments/*.py`.

## 1. Short answer

| Question | Answer |
|---|---|
| Course price | Keep the observed EGP 300-450. The code already allows only the EGP 200-450 ladder (`pricing.py`, `DEFAULT_PRICE_POINTS`). |
| Bundle | EGP 900 for 3 courses is a candidate. It is 14.3% under the EGP 1,050 list [IN]. |
| Monthly | EGP 299 is a test price only. Not live. |
| Quarterly | Test it next to monthly. The code has no quarterly interval today (section 9). |
| B2B seats | Candidate $120-180 per user per year [IN]. Sell only after a pilot. |
| Saudi Arabia | Own SAR price rows, set by hand. `ExchangeRate` only suggests a start. |
| AI cost per user | **Not measured.** The code counts calls, not tokens or money. |

## 2. Course price

| Item | Value | Source |
|---|---|---|
| USAM course today | EGP 300-450, 6-8 hours | [IN] observed 2026-11-22 |
| almentor monthly (Egypt App Store) | EGP 399.99 | [V] |
| Code price ladder | 200 / 250 / 300 / 350 / 400 / 450 | [REPO] `pricing.py` `DEFAULT_PRICE_POINTS`, setting `COURSE_PRICE_POINTS` |
| Whole numbers only | No decimals | [REPO] `normalize_whole_price` |

Reading [A]: one course costs about one month of almentor. Free providers (Edraak, Rwaq, Doroob) limit what a plain recorded course can charge. USAM must win on Arabic AI help, simulations and certificates.

Fee on a course at the Kashier published rate (2.75% + EGP 3, plus 14% VAT on the fee). Own arithmetic [A] on a [V] rate:

| Customer pays (EGP) | Fee incl. VAT | Share |
|---|---|---|
| 299 | 12.79 | 4.28% |
| 450 | 17.53 | 3.90% |

## 3. Bundle

- Candidate: 3 courses for EGP 900 against EGP 1,050 list [IN].
- Rule from the pack: 10-20% off the sum of parts, test range 5-30% [IN].
- Pack advice: time-boxed access to a bundle (Twal sells 2, 3 and 6 months [V]) limits cost and helps completion.
- Cross-product bundles (Silver, Gold, ONE): launch none until two products have live, tested billing (PRICING_RESEARCH judge change P15).

## 4. Monthly (EGP 299) against quarterly

| | Monthly EGP 299 | Quarterly |
|---|---|---|
| Status | Candidate, test only, **not live** | No USAM number. almentor quarterly is EGP 799.99 [V]. |
| Why test | 25% under almentor monthly [IN] | Egypt buyers like short commitments [A] |
| Risk | Pack cost floor is illustrative, not USAM's real cost [IN] | Needs code change (section 9) |
| Wallet and Fawry buyers | Manual renewal each cycle [A] | Fewer renewals to miss [A] |

Recommendation [A]: run both as test arms, plus a "courses only" arm. Do not publish EGP 299 until the AI cost per active user is known (section 7).

## 5. B2B seats, coupons, scholarships

**B2B seats.** Candidate $120-180 per user per year [IN]. The pack says B2B has no local evidence. The repo has no seat model (no seat field on `Plan` or `Subscription`) [REPO]. Pilot first. WUZZUF employer plans (EGP 50,800-113,400 a year [V]) show Egyptian companies pay annual packs, but that is jobs, not learning.

**Coupons.** What exists [REPO]:
- Promo codes with redemption counting, one use per order: `api/bundles/redemption.py`, `bundles 0002_promotionredemption` (PR 17).
- `apply_discount()` in `pricing.py` floors any discount at the lowest approved price (EGP 200). Its docstring says no discount is wired into checkout except through this function.

Proposed rules [A]: percent or fixed amount, start and end date, max uses, one use per user, stackable yes/no. Proposed cap on total stacked discount: 40% (open decision #14). The cap and the cost-floor check must run on the server, with a test that tries to break them (PRC-9). A coupon must never push the price below gateway fee plus AI cost.

**Scholarships.** Nothing exists in the repo [REPO, checked by file listing of `payments` and `bundles` only]. Proposal [A]: 100% or 50% grant by application, yearly budget set by the owner, expiry date, every grant in the audit log. Cheapest start: a one-use 100% promo code per approved person, until a real scholarship model is needed.

## 6. Saudi Arabia

- Saudi Arabia gets **its own SAR price rows, set by hand.** `ExchangeRate` only suggests a starting number. It must not compute a checkout price (PM P6).
- VAT is 15% [V-2nd]. Local methods: mada, Apple Pay, STC Pay, Tabby, Tamara [V-2nd].
- The pack has no SAR file. It has one Gulf USD list [IN]: single course USD 19-29 (test A) or 49-79 (test B), monthly USD 29. Do not launch that list unchanged. Test 2-3 SAR points [A].
- **Do not use Twal as a premium Saudi anchor.** Twal sells 25-hour certificate courses (SAR 249 single [IN], SAR 399 for 3 [V]). USAM courses are 6-8 hours. A like-for-like Saudi anchor is **not found** (gap G5).
- Gateway fees for Saudi Arabia (Moyasar, Tap, HyperPay) are **unverified.** Get two written quotes. Use only verified fees: today only Kashier's published Egypt rate is [V].
- Stripe availability for Egypt and Saudi entities is not confirmed on Stripe's own page (gap G7). Decide the selling entity first (decision #1).

## 7. AI cost per active user, with caps

**Measured.** What the code does today [REPO]:

| Fact | Where |
|---|---|
| Daily cap on real AI calls: 1,500 for all users | `ai_budget.py`, env `AI_DAILY_CALL_MAX` |
| Daily cap per user: 50 | `ai_budget.py`, env `AI_USER_DAILY_CALL_MAX` |
| Counts are in the database (`AIUsageDay`), fail closed, 0 blocks all | `ai_budget.py` docstring |
| It counts **calls, not tokens or money** | `ai_budget.py` docstring: "Counts calls, not tokens or money" |
| Staff can read today's count and the 5 busiest users | `ai_budget.usage_today()` |
| Merged as PR 26, migration `admin_ai 0002_aiusageday` | `DEPLOY_BATCH.md` |

**Not measured.** There is no cost in EGP per call, no tokens, and no real cost per active user anywhere in this repo or in the pack. The pack's costs are illustrative [IN]. This is gap G1 and owner decision #16. I did not invent a number.

**Estimated (my arithmetic [A], from the caps only).**

| Item | Value |
|---|---|
| Heaviest allowed user | 50 calls/day, about 1,500 calls in a 30-day month |
| Users who can hit their own cap before the shared cap stops everyone | 1,500 / 50 = 30 users a day |
| Largest platform total in 30 days | 1,500 x 30 = 45,000 calls |
| Stop-line example at EGP 299 (owner's 70% idea in PRICING_RESEARCH 4.1) | 70% of 299 = EGP 209.30. Minus fee EGP 12.79 = EGP 196.51 left for AI and tax share |
| Highest cost per call that keeps a capped user inside that | 196.51 / 1,500 = about EGP 0.13 per call, before any tax share |

How to read it [A]:
1. Real cost per call is the missing input. Read it from the model bill (or add token counts, as the `ai_budget.py` docstring suggests) for 2-4 weeks before any price goes live.
2. The 1,500 shared cap is a risk for a subscription. About 30 heavy users use it up, and then paying users get a 503. Raise or split the cap (free versus paid) before a subscription launches.
3. If cost is above the line, change the limits first, not only the price (PRICING_RESEARCH 10.2).

Needed from the owner or engineering: model cost per call (EGP), average calls per active user per day (from `AIUsageDay`), support cost per user.

## 8. Price-test design (trial-to-paid and month-2 retention)

| Item | Proposal |
|---|---|
| Question | At the tested price, do enough free users pay, and stay, to cover AI cost plus fee? |
| Main metric | Trial-to-paid conversion |
| Second metric | Month-2 retention (still paying after the second charge) |
| Guard metric | AI cost per paying user, from the call count and the real cost per call |
| Arms | Monthly EGP 299, a quarterly option, courses only (no subscription) |
| Sample | **At least 30 paid conversions per arm** before reading a result. **[judgment, not a power calculation]** |
| Stop line | Set by the owner. Suggested form: stop and re-price if cost per paying user (AI + gateway fee + tax share) is above 70% of the price, or if conversion stays under the owner's minimum for 4 weeks. The owner picks both numbers. |
| Announce | Usage caps stated up front on the pricing page |
| Not allowed in the test | Showing a strike-through "old price" that was never charged |
| Blocked by | A working recurring-payment path (T-18, D3, D4) and a real AI cost per call |

Note: the month-2 metric needs two paid charges. With manual wallet or Fawry renewals, count "paid again within the grace period" [A].

## 9. Fair-pricing rules (apply to every plan)

1. No strike-through or "was" price unless it was a real price shown earlier, for a stated period.
2. Cancel in at most 2 steps. (`BillingService.cancel` already supports "at period end", `billing.py`.)
3. No pre-ticked upsell or add-on, on any product.
4. A renewal reminder before every charge (email, plus SMS or WhatsApp where available).
5. Show VAT included or excluded next to every price. One digit style, fixed (decision #17).
6. Show only payment methods valid in the buyer's country.
7. Campaign banners and countdowns respect reduced motion. No scarcity timers aimed at children.
8. Do not use Twal as a premium Saudi anchor.
9. Use only verified fees. Mark every other fee "unverified" and do not budget from it.

## 10. Can the models do this without a migration?

Method: file reads only. I did **not** run the admin or any test. The PLAN test ("in admin, create a SAR price and a subscription plan without a migration") is **not run** and still needs doing by someone with a shell. Line numbers are in `backend/api/payments/models.py` unless noted. I counted them by hand from file reads, so allow plus or minus 1.

### 10.1 Evidence

| Need | Evidence | Result |
|---|---|---|
| SAR stored on a plan | `Plan.currency` is a free `CharField(max_length=3)`, no `choices` (line 615). `Plan.price_minor` is an integer (614). | Works as data. |
| SAR minor units known | `money.py` lists `SAR` and `AED` in `CURRENCY_MINOR_UNITS` and `CURRENCY_DISPLAY` | Works. |
| SAR rate row | `ExchangeRate.quote_currency` is a free `CharField(max_length=3)` (line 729). `rate` has 8 decimals. | Works as data. |
| SAR shown as a display currency | `fx.py`: `display_currencies()` reads setting `FX_DISPLAY_CURRENCIES` | Config, no migration. |
| SAR **as the charged currency of an order** | `CURRENCY_CHOICES = [("EGP"...), ("USD"...)]` (line 25), used by `Order.currency` and `Transaction.currency` | **Blocked by choices.** The admin or serializer rejects SAR. Changing `choices` makes Django write a state-only migration (no database change). Also `pricing.py` and `fx.py` say every order is stored and settled in EGP. |
| SAR **price for a course, set by hand** | `pricing.py` docstring: the base price is stored once in EGP in `Course.price`. "Prices in every other currency are DERIVED on demand ... never stored per currency." | **No.** Needs a new field or table, so a migration. |
| Quarterly plan | `Plan.INTERVALS = [("monthly"...), ("annual"...)]` (line 606). `billing.py:24-25` `_period_delta` returns 365 days for annual and 30 days for everything else. | **Not without a change.** The admin rejects "quarterly" (choices). A choices edit is a state-only migration. `_period_delta` also needs a 90-day branch, or a quarterly plan would renew every 30 days. |
| Subscription plan row, monthly or annual | `Plan` fields: code, name, name_ar, price_minor, currency, interval, trial_days, grace_days, is_active (lines 603-620) | **Yes.** Create it in Django admin, no migration. |
| Someone can pay for a plan | `ITEM_TYPE_CHOICES` has only `course` and `bundle` (lines 27-30). `Order` has FKs to course and bundle only. `billing.py` `start()` and `renew()` take an optional `order`. | **No payment path for a plan.** Plans can be created and a subscription started by code, but no order type buys one. Needs a model change (T-18 slice 2). |
| Subscription grants access | `Order.grant_entitlement()` enrols in courses only. Nothing reads `Subscription.is_current` to unlock content. (Not fully searched: checked `payments/models.py` and `billing.py` only.) | Not wired as far as I read. |
| Seats for B2B | No seat field on `Plan` or `Subscription` | No. |
| Scholarship | No model in `payments` or `bundles` | No. |

### 10.2 Yes or no, per model

| Model | SAR price | Subscription plan | Without a migration? |
|---|---|---|---|
| `Plan` | **Yes.** Make a separate plan row per currency. `code` is unique, so use codes like `edu-monthly-sar`. Currency has no `choices`. | **Yes** for monthly and annual. Quarterly **no** (needs `choices` edit, a state-only migration, plus a code change in `_period_delta`). | Yes for SAR monthly or annual. |
| `Subscription` | Inherits the plan's currency. Yes. | Yes as a record. No way to pay for it (no plan order type). | Record: yes. Paying: no. |
| `ExchangeRate` | **Yes.** `quote_currency` is free text, so a SAR row can be added in admin. It only suggests. | Not applicable. | Yes. |
| `PricingSettings` | No SAR field. It holds only `usd_surcharge` (`backend/api/payments/models.py:777`), added to converted prices. | Not applicable. | Nothing to do. Fine as is. A surcharge on a hand-set SAR price would be wrong. |
| `Order` and `Transaction` | **No.** `CURRENCY_CHOICES` is EGP and USD only (line 25). | No plan item type. | State-only migration for SAR choices. Real change for plans. |
| `Course` (for the hand-set SAR course price) | **No.** EGP only. SAR is derived. | Not applicable. | Needs a migration. |

Conclusion [A]: SAR on `Plan` and `ExchangeRate`, and monthly or annual plans, work with no migration. A hand-set SAR price on a **course**, a quarterly plan, SAR orders, buying a plan, seats and scholarships all need model work. Treat that as part of T-18 slice 2, not T-19.

## 11. Decisions the owner still has to make

| # | Decision | Why it blocks |
|---|---|---|
| 1 | Selling entity and country | Limits gateways, Stripe, VAT |
| 5 | Does an Education monthly subscription launch | Needs section 7 inputs and section 10 work |
| 6 | Course access: lifetime or timed | Affects bundle design |
| 7 | Prices with VAT or without | Needs a tax adviser |
| 10 / 16 | AI caps and real AI cost per call | Needed before any subscription price |
| 14 | Stacked discount cap and scholarship budget | Section 5 |
| 17 | Digit style on prices | Section 9 |
| 19 | Date to choose the payment provider | Blocks all revenue |
| New | Stop-line numbers for the price test | Section 8 |

## 12. What I did not check

- Real AI cost per call, tokens or users: none in the repo or in the pack.
- Admin behavior. I did not create a SAR plan or run any test.
- Whether any view or serializer outside `payments/models.py`, `payments/billing.py`, `payments/pricing.py` and `payments/fx.py` reads `Subscription` to unlock content.
- Gateway fees other than Kashier's published rate. Moyasar, Tap, HyperPay, Paymob, Fawry fees are unverified.
- VAT status of online courses in Egypt and Saudi Arabia.
- Competitor prices were not re-fetched today. They come from `PRICING_RESEARCH.md`.
