"""
Resource Allocation simulation kind (P25-F2).

A resource allocation simulation presents the learner with a budget
and requires optimal allocation across competing priorities.

Kind: resource_allocation
World class: ResourceAllocationWorld
Gated by: SIM_V3_KINDS_ENABLED

Spec schema:
{
    "kind": "resource_allocation",
    "budget": 1000,
    "categories": [
        {"id": "marketing", "name": "Marketing", "min": 0, "max": 500, "weight": 0.3},
        {"id": "rnd", "name": "R&D", "min": 100, "max": 400, "weight": 0.4},
        {"id": "ops", "name": "Operations", "min": 50, "max": 600, "weight": 0.3},
    ],
    "constraints": [
        {"type": "ratio", "cat1": "marketing", "cat2": "rnd", "max_ratio": 2.0},
    ]
}
"""
import random
from typing import Any

from ..core.rng import RngStreams


class ResourceAllocationWorld:
    """
    Resource allocation simulation where learners distribute a budget.
    Does not use World base class - has its own state management.
    """
    
    KIND = "resource_allocation"
    
    def __init__(self, spec: dict, seed: int, session_id: str = None):
        self.spec = spec
        self.seed = seed
        self.session_id = session_id
        self.rng = RngStreams(seed, session_id=session_id)
        self.tick = 0
        
        self.budget = spec.get("budget", 1000)
        self.categories = spec.get("categories", [])
        self.constraints = spec.get("constraints", [])
        self.allocations = {cat["id"]: 0 for cat in self.categories}
        self._done = False
        self._score = 0.0
        
    @classmethod
    def from_spec(cls, spec: dict, seed: int, session_id: str = None):
        return cls(spec, seed, session_id)
    
    def _validate_constraints(self) -> list:
        violations = []
        for c in self.constraints:
            if c["type"] == "ratio":
                cat1 = self.allocations.get(c["cat1"], 0)
                cat2 = self.allocations.get(c["cat2"], 1)
                if cat2 > 0 and cat1 / cat2 > c["max_ratio"]:
                    cat1_name = c["cat1"]
                    cat2_name = c["cat2"]
                    max_ratio = c["max_ratio"]
                    violations.append(f"{cat1_name}/{cat2_name} ratio exceeds {max_ratio}")
        return violations
    
    def _calculate_score(self) -> float:
        total_allocated = sum(self.allocations.values())
        if total_allocated == 0:
            return 0.0
        if total_allocated > self.budget:
            return 0.0
        
        score = 0.0
        for cat in self.categories:
            cat_id = cat["id"]
            allocated = self.allocations.get(cat_id, 0)
            min_val = cat.get("min", 0)
            max_val = cat.get("max", self.budget)
            weight = cat.get("weight", 1.0 / len(self.categories))
            
            if max_val > min_val:
                efficiency = (allocated - min_val) / (max_val - min_val)
                efficiency = max(0, min(1, efficiency))
                score += weight * efficiency * 100
        
        utilization = total_allocated / self.budget
        score *= (0.8 + 0.2 * utilization)
        
        return round(score, 2)
    
    def step(self, actions: dict) -> dict:
        if self._done:
            return {"done": True, "score": self._score}
        
        new_allocations = actions.get("allocations", {})
        for cat_id, amount in new_allocations.items():
            if cat_id in self.allocations:
                self.allocations[cat_id] = max(0, int(amount))
        
        self.tick += 1
        
        if actions.get("submit", False):
            self._done = True
            violations = self._validate_constraints()
            self._score = self._calculate_score() if not violations else 0.0
            return {"done": True, "score": self._score, "allocations": self.allocations, "violations": violations}
        
        total = sum(self.allocations.values())
        return {"allocations": self.allocations, "total_allocated": total, "remaining_budget": self.budget - total, "done": False}
    
    def score(self) -> float:
        return self._score
    
    def state(self) -> dict:
        return {"allocations": self.allocations, "budget": self.budget, "done": self._done, "score": self._score}
