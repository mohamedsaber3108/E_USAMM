"""Model-kind registry for the one simulation engine (P25-A1).

A kind is a module with KIND, a from_spec(spec, seed, session_id=None) class method
on its world class, and step(actions) / score(). `stocks_flows` (P04) is always
available. The P25 kinds (queue_ops, stakeholder_roleplay, investigation, agent_market,
supply_chain, competitive_rounds, crisis_timeline, portfolio_project, workspace) are behind SIM_V3_KINDS_ENABLED, default off, and fail closed (only an exact True).

Numbers come only from the deterministic models and the seeded RNG streams
(ADR-P04-001). The LLM may write narrative around the result; nothing here calls it.
"""
import importlib

from ...flags import v3_kinds_enabled

# kind -> (module path, world class name, needs the v3 flag)
_KINDS = {
    'stocks_flows': ('.stocks_flows', 'StocksFlowsWorld', False),
    'queue_ops': ('.queue_ops', 'QueueOpsWorld', True),
    'stakeholder_roleplay': ('.stakeholder_roleplay', 'StakeholderWorld', True),
    'investigation': ('.investigation', 'InvestigationWorld', True),
    'agent_market': ('.agent_market', 'AgentMarketWorld', True),
    'supply_chain': ('.supply_chain', 'SupplyChainWorld', True),
    'competitive_rounds': ('.competitive_rounds', 'CompetitiveWorld', True),
    'crisis_timeline': ('.crisis_timeline', 'CrisisWorld', True),
    'portfolio_project': ('.portfolio_project', 'PortfolioWorld', True),
    # workspace uses its own fixed rubric checks; a P14/P20 grader check can be added later.
    'workspace': ('.workspace', 'WorkspaceWorld', True),
    # P25-F: Additional kinds
    'decision_tree': ('.decision_tree', 'DecisionTreeWorld', True),
    'resource_allocation': ('.resource_allocation', 'ResourceAllocationWorld', True),
    'negotiation': ('.negotiation', 'NegotiationWorld', True),
}


class KindError(ValueError):
    pass


def available_kinds():
    on = v3_kinds_enabled()
    return sorted(k for k, (_m, _c, gated) in _KINDS.items() if on or not gated)


def get_kind(name, ignore_flag=False):
    """Return the world class for a kind. Unknown or switched-off kinds raise KindError.

    ignore_flag is for offline tools (the playtest command) only. Request paths never set it.
    """
    if not isinstance(name, str) or name not in _KINDS:
        raise KindError('unknown kind')
    module, cls, gated = _KINDS[name]
    if gated and not ignore_flag and not v3_kinds_enabled():
        raise KindError(f'kind {name} is switched off')
    return getattr(importlib.import_module(module, package=__package__), cls)


def build_world(spec, seed, session_id=None):
    if not isinstance(spec, dict):
        raise KindError('spec must be an object')
    return get_kind(spec.get('kind')).from_spec(spec, seed, session_id=session_id)
