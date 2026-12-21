"""
Negotiation simulation kind (P25-F3).

A negotiation simulation presents the learner with a counterparty
and requires reaching an agreement through offers and counteroffers.

Kind: negotiation
World class: NegotiationWorld
Gated by: SIM_V3_KINDS_ENABLED

Spec schema:
{
    "kind": "negotiation",
    "scenario": "salary_negotiation",
    "role": "candidate",
    "counterparty_role": "employer",
    "initial_offer": {"salary": 50000, "benefits": "standard"},
    "targets": {"min_salary": 45000, "target_salary": 60000},
    "max_rounds": 10,
    "batna": {"salary": 40000}  # Best alternative to negotiated agreement
}
"""
import random
from typing import Any

from ..core.world import World


class NegotiationWorld(World):
    """
    Negotiation simulation with offers, counteroffers, and agreement.
    """
    
    KIND = "negotiation"
    
    def __init__(self, spec: dict, seed: int, session_id: str = None):
        super().__init__(spec, seed, session_id)
        self.scenario = spec.get("scenario", "generic_negotiation")
        self.role = spec.get("role", "party_a")
        self.counterparty_role = spec.get("counterparty_role", "party_b")
        self.targets = spec.get("targets", {})
        self.max_rounds = spec.get("max_rounds", 10)
        self.batna = spec.get("batna", {})
        
        self.current_round = 0
        self.current_offer = spec.get("initial_offer", {})
        self.history = []
        self._done = False
        self._score = 0.0
        self._agreement = None
        
    @classmethod
    def from_spec(cls, spec: dict, seed: int, session_id: str = None) -> "NegotiationWorld":
        return cls(spec, seed, session_id)
    
    def _evaluate_offer(self, offer: dict) -> float:
        """Evaluate how good an offer is for the learner."""
        if not offer:
            return 0.0
        
        # Simple evaluation based on targets
        score = 50.0  # Base score for reaching agreement
        
        for key, target_val in self.targets.items():
            offer_val = offer.get(key, 0)
            if isinstance(target_val, (int, float)) and isinstance(offer_val, (int, float)):
                if key == "min_salary":
                    # Higher is better
                    if offer_val >= target_val:
                        score += min(20, (offer_val - target_val) / target_val * 100)
                elif key == "target_salary":
                    # Closer to target is better
                    diff = abs(offer_val - target_val)
                    score += max(0, 10 - diff / target_val * 10)
        
        return round(min(100, max(0, score)), 2)
    
    def step(self, actions: dict) -> dict:
        """Process negotiation action."""
        if self._done:
            return {"done": True, "score": self._score, "agreement": self._agreement}
        
        action_type = actions.get("action")
        
        if action_type == "accept":
            self._done = True
            self._agreement = self.current_offer
            self._score = self._evaluate_offer(self.current_offer)
            return {
                "done": True,
                "agreement": self._agreement,
                "score": self._score,
            }
        
        elif action_type == "reject":
            self._done = True
            self._agreement = None
            # BATNA score
            self._score = self._evaluate_offer(self.batna) * 0.5
            return {
                "done": True,
                "agreement": None,
                "score": self._score,
                "message": "Negotiation failed. BATNA applies.",
            }
        
        elif action_type == "counteroffer":
            self.current_round += 1
            new_offer = actions.get("offer", {})
            self.history.append({
                "round": self.current_round,
                "party": self.role,
                "offer": new_offer,
            })
            self.current_offer = new_offer
            
            if self.current_round >= self.max_rounds:
                self._done = True
                return {
                    "done": True,
                    "message": "Max rounds reached",
                    "score": 0,
                }
            
            # Simulated counterparty response (stub)
            return {
                "round": self.current_round,
                "counterparty_offer": self.current_offer,  # In real impl, counterparty generates
                "done": False,
            }
        
        return {"done": False, "round": self.current_round}
    
    def score(self) -> float:
        return self._score
    
    def state(self) -> dict:
        return {
            "round": self.current_round,
            "current_offer": self.current_offer,
            "history": self.history,
            "done": self._done,
            "score": self._score,
        }
