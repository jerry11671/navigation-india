"""
Quantum-Inspired Conflict Resolution System
Nash Equilibrium + Game Theory for Agent Disagreements
"""

import numpy as np
from typing import Dict, List, Any, Tuple
from enum import Enum


class ConflictType(str, Enum):
    BINARY = "BINARY"  # Approve vs Reject
    MULTI_CHOICE = "MULTI_CHOICE"  # Multiple options
    CONTINUOUS = "CONTINUOUS"  # Numerical decisions


class NashEquilibriumResolver:
    """
    Resolve agent conflicts using game-theoretic Nash equilibrium
    
    Theory: Multi-agent game where each agent has preferences
    Nash equilibrium = stable solution where no agent wants to deviate
    
    For Navigate: Finds decision that best satisfies all agents simultaneously
    """

    def __init__(self):
        self.agent_weights = {
            "CFO": 2.0,  # Financial decisions
            "CTO": 2.0,  # Technical decisions
            "CLO": 2.0,  # Legal decisions
            "COO": 1.5,  # Operational decisions
            "CMO": 1.5,  # Marketing decisions
            "CSO": 1.5,  # Strategic decisions
            "CHRO": 1.0,
            "CDO": 1.0,
            "CRO": 1.5,
            "CIO": 1.0,
        }

    def resolve_conflict(
        self,
        agent_preferences: Dict[str, str],
        decision_domain: str,
        opportunity: Dict[str, Any],
    ) -> Tuple[str, float, str]:
        """
        Resolve conflict using Nash equilibrium
        
        Args:
            agent_preferences: {agent_name: recommendation}
            decision_domain: "FINANCIAL", "TECHNICAL", "LEGAL", etc.
            opportunity: Full opportunity context
        
        Returns: (decision: str, confidence: float, reasoning: str)
        """
        print(f"🎮 ConflictResolver: Resolving {decision_domain} conflict")
        print(f"   Agent preferences: {agent_preferences}")
        
        # Adjust weights based on domain
        adjusted_weights = self._adjust_weights_for_domain(decision_domain)
        
        # Calculate utility for each possible decision
        possible_decisions = set(agent_preferences.values())
        utilities = {}
        
        for decision in possible_decisions:
            utility = self._calculate_utility(
                decision=decision,
                agent_preferences=agent_preferences,
                weights=adjusted_weights
            )
            utilities[decision] = utility
        
        # Find Nash equilibrium (decision with highest total utility)
        equilibrium_decision = max(utilities, key=utilities.get)
        confidence = utilities[equilibrium_decision] / sum(utilities.values())
        
        # Generate reasoning
        reasoning = self._generate_reasoning(
            decision=equilibrium_decision,
            agent_preferences=agent_preferences,
            utilities=utilities,
            weights=adjusted_weights
        )
        
        print(f"   ✓ Equilibrium: {equilibrium_decision} (confidence: {confidence:.2%})")
        
        return equilibrium_decision, confidence, reasoning

    def _adjust_weights_for_domain(self, domain: str) -> Dict[str, float]:
        """Adjust agent weights based on decision domain"""
        weights = self.agent_weights.copy()
        
        if domain == "FINANCIAL":
            weights["CFO"] = 3.0  # Triple weight for CFO
        elif domain == "TECHNICAL":
            weights["CTO"] = 3.0  # Triple weight for CTO
        elif domain == "LEGAL":
            weights["CLO"] = 3.0  # Triple weight for CLO
        elif domain == "OPERATIONAL":
            weights["COO"] = 2.5
        elif domain == "MARKETING":
            weights["CMO"] = 2.5
        elif domain == "STRATEGIC":
            weights["CSO"] = 2.5
        
        return weights

    def _calculate_utility(
        self,
        decision: str,
        agent_preferences: Dict[str, str],
        weights: Dict[str, float],
    ) -> float:
        """
        Calculate total utility for a decision
        
        Utility = sum of (agent_weight × agreement_score)
        """
        total_utility = 0.0
        
        for agent, preference in agent_preferences.items():
            weight = weights.get(agent, 1.0)
            
            # Agreement score
            if preference == decision:
                agreement = 1.0  # Full agreement
            elif preference == "NEUTRAL":
                agreement = 0.5  # Neutral doesn't oppose
            elif self._is_compatible(preference, decision):
                agreement = 0.7  # Partial agreement
            else:
                agreement = 0.0  # Disagreement
            
            total_utility += weight * agreement
        
        return total_utility

    def _is_compatible(self, pref1: str, pref2: str) -> bool:
        """Check if two preferences are compatible"""
        compatible_pairs = [
            ("APPROVE", "FEASIBLE"),
            ("APPROVE", "MANAGEABLE"),
            ("FEASIBLE", "MANAGEABLE"),
        ]
        
        return (pref1, pref2) in compatible_pairs or (pref2, pref1) in compatible_pairs

    def _generate_reasoning(
        self,
        decision: str,
        agent_preferences: Dict[str, str],
        utilities: Dict[str, float],
        weights: Dict[str, float],
    ) -> str:
        """Generate human-readable reasoning for decision"""
        supporting_agents = [
            agent for agent, pref in agent_preferences.items()
            if pref == decision or pref == "NEUTRAL"
        ]
        
        opposing_agents = [
            agent for agent, pref in agent_preferences.items()
            if pref != decision and pref != "NEUTRAL"
        ]
        
        total_support_weight = sum(weights.get(a, 1.0) for a in supporting_agents)
        total_oppose_weight = sum(weights.get(a, 1.0) for a in opposing_agents)
        
        reasoning = f"Decision: {decision}\n"
        reasoning += f"Supporting agents ({len(supporting_agents)}): {', '.join(supporting_agents)}\n"
        reasoning += f"Support weight: {total_support_weight:.1f}\n"
        
        if opposing_agents:
            reasoning += f"Opposing agents ({len(opposing_agents)}): {', '.join(opposing_agents)}\n"
            reasoning += f"Opposition weight: {total_oppose_weight:.1f}\n"
        
        reasoning += f"Nash equilibrium achieved with {total_support_weight/(total_support_weight+total_oppose_weight):.1%} weighted consensus"
        
        return reasoning

    def detect_deadlock(self, agent_preferences: Dict[str, str]) -> bool:
        """Detect if agents are in deadlock (no consensus possible)"""
        unique_prefs = set(agent_preferences.values())
        
        # Deadlock if all agents have different preferences
        if len(unique_prefs) == len(agent_preferences):
            return True
        
        # Deadlock if equal split between APPROVE and REJECT
        approve_count = sum(1 for p in agent_preferences.values() if p in ["APPROVE", "FEASIBLE"])
        reject_count = sum(1 for p in agent_preferences.values() if p == "REJECT")
        
        if approve_count == reject_count and approve_count > 0:
            return True
        
        return False

    def break_deadlock(
        self,
        agent_preferences: Dict[str, str],
        decision_domain: str,
    ) -> str:
        """
        Break deadlock by consulting domain expert
        
        If no consensus possible, domain expert makes final call
        """
        print("⚠️ ConflictResolver: Deadlock detected, consulting domain expert")
        
        # Identify domain expert
        domain_experts = {
            "FINANCIAL": "CFO",
            "TECHNICAL": "CTO",
            "LEGAL": "CLO",
            "OPERATIONAL": "COO",
            "MARKETING": "CMO",
            "STRATEGIC": "CSO",
        }
        
        expert = domain_experts.get(decision_domain, "CEO")
        expert_decision = agent_preferences.get(expert, "NEUTRAL")
        
        print(f"   Domain expert ({expert}) decides: {expert_decision}")
        
        return expert_decision
