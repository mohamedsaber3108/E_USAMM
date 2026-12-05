# ADR-P04-004: Mesa (Apache-2.0) for the `population` kind

Status: proposed, deferred. Phase P04 (Part B 3). Matches final decision section 4 ("Deferred, Phase S-3").

## Context
`population` models segments that adopt, churn and spread word of mouth. Mesa runs agent-by-agent, which costs more per tick and makes snapshots large.

## Decision
Start with segments as stocks and flows (Bass-like adoption, elasticity) in `stocks_flows`. Add a `population` kind with segment arrays only when a scenario needs it. Consider Mesa only if a scenario needs a network of individual agents, and then cap the agent count (for example 2,000) and measure rollout time before accepting.

## Consequences
- No dependency now, nothing built in slice 1.
- Word-of-mouth network effects are approximated by a lookup curve until proven insufficient.
