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

from ..core.world import World


class ResourceAllocationWorld(World):
    """
    Resource allocation simulation where learners distribute a budget.
    """
    
    KIND = "resource_allocation"
    
    def __init__(self, spec: dict, seed: int, session_id: str = None):
        super().__init__(spec, seed, session_id)
        self.budget = spec.get("budget", 1000)
        self.categories = spec.get("categories", [])
        self.constraints = spec.get("constraints", [])
        self.allocations = {cat["id"]: 0 for cat in self.categories}
        self._done = False
        self._score = 0.0
        
    @classmethod
    def from_spec(cls, spec: dict, seed: int, session_id: str = None) -> "ResourceAllocationWorld":
        return cls(spec, seed, session_id)
    
    def _validate_constraints(self) -> list:
        """Check if allocations satisfy constraints."""
        violations = []
        for c in self.constraints:
            if c["type"] == "ratio":
                cat1 = self.allocations.get(c["cat1"], 0)
                cat2 = self.allocations.get(c["cat2"], 1)
                if cat2 > 0 and cat1 / cat2 > c["max_ratio"]:
                    violations.append(f"{c['cat1']}/{c['cat2']} ratio exceeds {c['max_ratio']}")
        return violations
    
    def _calculate_score(self) -> float:
        """Calculate score based on allocation efficiency."""
        total_allocated = sum(self.allocations.values())
        if total_allocated == 0:
            return 0.0
        
        # Check budget constraint
        if total_allocated > self.budget:
            return 0.0  # Over budget = 0 score
        
        # Calculate weighted efficiency
        score = 0.0
        for cat in self.categories:
            cat_id = cat["id"]
            allocated = self.allocations.get(cat_id, 0)
            min_val = cat.get("min", 0)
            max_val = cat.get("max", self.budget)
            weight = cat.get("weight", 1.0 / len(self.categories))
            
            # Score is highest when allocation is near max (efficient use)
            if max_val > min_val:
                efficiency = (allocated - min_val) / (max_val - min_val)
                efficiency = max(0, min(1, efficiency))
                score += weight * efficiency * 100
        
        # Bonus for full budget utilization
        utilization = total_allocated / self.budget
        score *= (0.8 + 0.2 * utilization)  # Up to 20% bonus
        
        return round(score, 2)
    
    def step(self, actions: dict) -> dict:
        """Process allocation action."""
        if self._done:
            return {"done": True, "score": self._score}
        
        # Update allocations
        new_allocations = actions.get("allocations", {})
        for cat_id, amount in new_allocations.items():
            if cat_id in self.allocations:
                self.allocations[cat_id] = max(0, int(amount))
        
        # Check if done
        if actions.get("submit", False):
            self._done = True
            violations = self._validate_constraints()
            self._score = self._calculate_score() if not violations else 0.0
            return {
                "done": True,
                "score": self._score,
                "allocations": self.allocations,
                "violations": violations,
            }
        
        # Return current state
        total = sum(self.allocations.values())
        return {
            "allocations": self.allocations,
            "total_allocated": total,
            "remaining_budget": self.budget - total,
            "done": False,
        }
    
    def score(self) -> float:
        return self._score
    
    def state(self) -> dict:
        return {
            "allocations": self.allocations,
            "budget": self.budget,
            "done": self._done,
            "score": self._score,
        }
