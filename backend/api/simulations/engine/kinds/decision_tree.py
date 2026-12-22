"""
Decision Tree simulation kind (P25-F1).

A decision tree simulation presents the learner with a branching scenario
where each choice leads to different outcomes and scores.

Kind: decision_tree
World class: DecisionTreeWorld
Gated by: SIM_V3_KINDS_ENABLED

Spec schema:
{
    "kind": "decision_tree",
    "nodes": [
        {"id": "start", "text": "You are the CEO...", "choices": [{"text": "Option A", "next": "node_a"}, ...]},
        {"id": "node_a", "text": "Result...", "score": 10, "choices": [...]},
        ...
    ],
    "start_node": "start"
}
"""
import random
from typing import Any

from ..core.rng import RngStreams


class DecisionTreeWorld:
    """
    Decision tree simulation where choices branch to different outcomes.
    Does not use World base class - has its own state management.
    """
    
    KIND = "decision_tree"
    
    def __init__(self, spec: dict, seed: int, session_id: str = None):
        self.spec = spec
        self.seed = seed
        self.session_id = session_id
        self.rng = RngStreams(seed, session_id=session_id)
        self.tick = 0
        
        self.nodes = {n["id"]: n for n in spec.get("nodes", [])}
        self.current_node_id = spec.get("start_node", "start")
        self.visited_nodes = []
        self._total_score = 0
        self._done = False
        
    @classmethod
    def from_spec(cls, spec: dict, seed: int, session_id: str = None):
        return cls(spec, seed, session_id)
    
    def step(self, actions: dict) -> dict:
        if self._done:
            return {"done": True, "score": self._total_score}
        
        choice_idx = actions.get("choice", 0)
        current = self.nodes.get(self.current_node_id, {})
        choices = current.get("choices", [])
        
        if not choices:
            self._done = True
            return {"done": True, "score": self._total_score}
        
        choice_idx = max(0, min(choice_idx, len(choices) - 1))
        choice = choices[choice_idx]
        
        self.visited_nodes.append(self.current_node_id)
        
        if "score" in current:
            self._total_score += current["score"]
        
        next_id = choice.get("next")
        if next_id and next_id in self.nodes:
            self.current_node_id = next_id
        else:
            self._done = True
        
        self.tick += 1
        
        return {
            "node": self.current_node_id,
            "visited": len(self.visited_nodes),
            "score": self._total_score,
            "done": self._done,
        }
    
    def score(self) -> float:
        return float(self._total_score)
    
    def state(self) -> dict:
        return {
            "current_node": self.current_node_id,
            "visited": self.visited_nodes,
            "score": self._total_score,
            "done": self._done,
        }
