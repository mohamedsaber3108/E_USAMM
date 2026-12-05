# ADR-P07-004: PAYMENTS_ENABLED guard, sandbox_fake, Mastercard stays sandbox

Status: proposed. Needs owner yes on the new setting name.

## Context
The project rules say the live payments flag stays off. No setting named `PAYMENTS_ENABLED` exists in `backend/`. Today only `manual` works; the other adapters raise `NotImplementedError`, which the checkout turns into HTTP 501 and an honest pending message. Pack 06 names env variables `MPGS_*` and `PAYMENT_GATEWAY_MODE`; none exist in the repo. The pack also wants a `sandbox_fake` gateway for tests.

## Decision
1. Add `PAYMENTS_ENABLED` (env, default false). When false, `get_gateway()` refuses every provider except `manual` for creating a checkout. The webhook route stays closed for those providers (it already answers 501 for unconfigured ones).
2. Add `sandbox_fake` to `_GATEWAYS` for tests. It is refused unless `DEBUG` is true or `PAYMENT_GATEWAY_MODE=test` and `PAYMENTS_ENV` is not `production`. It cannot be selected by a client in production because the provider list comes from `available_providers()`.
3. Add the `MPGS_*` names (empty) and `PAYMENT_GATEWAY_MODE=test` to `.env.example`. Add no value. Read them only on the server.
4. No Mastercard network code in slice 1. The Mastercard adapter is written after the owner confirms the inputs in pack 06 and a staging test run. It is a new class beside `BankOfAlexandriaGateway`, which stays. It uses `INITIATE_CHECKOUT` server side, retrieve order on return, webhook secret check, and never trusts the browser.
5. Go-live needs P12, an owner yes, staging tests, a database backup id and a recorded previous SHA.

## Consequences
Behaviour today is unchanged (manual works, others 501). A single setting is the kill switch. The fake gateway lets webhook, duplicate and race tests run without a bank.

## Rollback
Remove the guard setting; default behaviour returns.
