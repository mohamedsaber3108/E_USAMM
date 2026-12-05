# ADR-P13C-005: Deferred screens, pricing simulator and rounding rules (PART B)

Status: proposed. Proposals only. Nothing here is built in slice 1.

## Context
Slice 1 builds the feature catalog, package builder, price publish with approval, user overrides, history and the public packages block. The rest of the pack screens have no model on main (see P13C-SLICE1-PLAN section 6). PART B asks for a pricing simulator and rounding rules.

## Decision
1. **Deferred screens** (order after slice 1): course pricing impact preview and bulk schedule; offers (needs P07 T7); credits (needs P13B T5); segments and segment actions (needs a segment model, P07 A5); bundles unified screen (needs P07 T9); organizations; experiments; overview KPIs. Each is a separate slice with its own plan.
2. **Experiments** stay off by default. Rules from the pack stand: new visitors only, fixed assignment, no change mid-checkout, auto-stop on a guardrail, legal note shown first. A price test is a price change and needs approval before it starts.
3. **Pricing simulator** (proposal): a read-only report, no write. Inputs: a draft version and the last 90 days of orders, subscriptions and AI usage. Outputs: revenue and margin range, with the sample size shown. Rule: refuse to show a number when the sample is under 30 orders for that item, and label the output "estimate". It cannot publish. Data source must exist first (P13B usage events, P07 read models). The simulator is not a basis to skip approval.
4. **Rounding** (proposal, test plan only). Today converted prices round up (`round_up_price`, ceiling; USD whole dollars). Package prices are whole EGP set by the owner, so no rounding applies to EGP. For display in other currencies, keep ceiling and show "about". Tests to write when built: ceiling at 0.01 over a whole unit; 249 stays 249; USD never shows cents; AR digits and RTL; the shown amount equals the charged amount in EGP; a monthly price times 12 is never shown as the annual price.
5. **VAT and display**: price shown VAT-inclusive by default (edge case 21). The net and VAT split is not stored until the accountant confirms. Not changed here.

## Consequences
No change to code or data. The list is the backlog for the next plan.

## Rollback
None needed.
