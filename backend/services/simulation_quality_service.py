"""
Simulation Quality Assurance Service - Quality Scoring and Validation for Simulations.

Calculates quality scores for simulations based on:
- Phase variety (0-25 points)
- Choice diversity (0-25 points)
- Consequence depth (0-25 points)
- AI prompt quality (0-25 points)

Minimum score for approval: 70/100
"""

import logging
from typing import Dict, Any, List, Optional
from dataclasses import dataclass
from django.db.models import Count, Avg

logger = logging.getLogger(__name__)


# Quality thresholds
MIN_QUALITY_SCORE = 70
MIN_PHASES = 3
MIN_CHOICES_PER_PHASE = 2
MIN_CONSEQUENCES = 2


@dataclass
class SimulationQualityScore:
    """Quality score result with breakdown"""
    total: int
    phase_variety: int
    choice_diversity: int
    consequence_depth: int
    ai_prompt_quality: int
    objective_alignment: int
    details: Dict[str, Any]
    passed: bool
    recommendations: List[str]


class SimulationQualityAssuranceService:
    """
    Service for calculating and validating simulation quality scores.
    
    Scoring breakdown:
    - Phase variety: 0-25 points
    - Choice diversity: 0-25 points
    - Consequence depth: 0-25 points
    - AI prompt quality: 0-25 points
    
    Total: 0-100 points
    Minimum for approval: 70 points
    """
    
    def calculate_quality_score(self, template) -> SimulationQualityScore:
        """
        Calculate the quality score for a simulation template.

        Args:
            template: SimulationTemplate model instance

        Returns:
            SimulationQualityScore with total score and breakdown

        Scoring (0-115):
        - Phase variety: 0-25
        - Choice diversity: 0-25
        - Consequence depth: 0-25
        - AI prompt quality: 0-25
        - Objective alignment: 0-15 (bonus)
        """
        details = {}
        recommendations = []

        # Calculate each component
        phase_variety_score, phase_details = self._calculate_phase_variety(template)
        choice_diversity_score, choice_details = self._calculate_choice_diversity(template)
        consequence_depth_score, consequence_details = self._calculate_consequence_depth(template)
        ai_prompt_quality_score, ai_details = self._calculate_ai_prompt_quality(template)
        objective_alignment_score, objective_details = self._calculate_objective_alignment(template)

        # Combine details
        details["phase_variety"] = phase_details
        details["choice_diversity"] = choice_details
        details["consequence_depth"] = consequence_details
        details["ai_prompt_quality"] = ai_details
        details["objective_alignment"] = objective_details

        # Calculate total
        total = (
            phase_variety_score + choice_diversity_score +
            consequence_depth_score + ai_prompt_quality_score +
            objective_alignment_score
        )

        # Generate recommendations
        recommendations = self._generate_recommendations(
            phase_details, choice_details, consequence_details, ai_details, objective_details
        )

        # Determine if passed
        passed = total >= MIN_QUALITY_SCORE

        return SimulationQualityScore(
            total=total,
            phase_variety=phase_variety_score,
            choice_diversity=choice_diversity_score,
            consequence_depth=consequence_depth_score,
            ai_prompt_quality=ai_prompt_quality_score,
            objective_alignment=objective_alignment_score,
            details=details,
            passed=passed,
            recommendations=recommendations,
        )
    
    def _calculate_phase_variety(self, template) -> tuple:
        """
        Calculate phase variety score (0-25 points).
        
        Breakdown:
        - Minimum 3 phases (10 pts)
        - Phase variety (different types) (10 pts)
        - Phase length distribution (5 pts)
        """
        score = 0
        details = {
            "phase_count": 0,
            "has_minimum_phases": False,
            "phase_types": [],
            "phase_length_distribution": {},
        }
        
        phases = template.phases.all()
        phase_count = phases.count()
        details["phase_count"] = phase_count
        
        # Check minimum phases (10 pts)
        if phase_count >= MIN_PHASES:
            score += 10
            details["has_minimum_phases"] = True
        elif phase_count >= 2:
            score += 5  # Partial credit
        elif phase_count >= 1:
            score += 2  # Minimal credit
        
        # Check phase variety (10 pts)
        if phase_count > 0:
            phase_types = set()
            for phase in phases:
                if phase.input_mode:
                    phase_types.add(phase.input_mode)
            
            details["phase_types"] = list(phase_types)
            
            # Score based on variety
            if len(phase_types) >= 3:
                score += 10
            elif len(phase_types) >= 2:
                score += 7
            elif len(phase_types) >= 1:
                score += 3
        
        # Check phase length distribution (5 pts)
        if phase_count > 0:
            max_score = max(phase.max_phase_score for phase in phases)
            min_score = min(phase.max_phase_score for phase in phases)
            
            if max_score - min_score <= 5:
                # Uniform distribution
                score += 5
                details["phase_length_distribution"] = "uniform"
            elif max_score - min_score <= 10:
                # Slightly varied
                score += 3
                details["phase_length_distribution"] = "slightly_varied"
            else:
                # Highly varied
                score += 1
                details["phase_length_distribution"] = "highly_varied"
        
        return score, details
    
    def _calculate_choice_diversity(self, template) -> tuple:
        """
        Calculate choice diversity score (0-25 points).
        
        Breakdown:
        - Minimum choices per phase (10 pts)
        - Choice variety (different types) (10 pts)
        - Hidden consequences (5 pts)
        """
        score = 0
        details = {
            "total_choices": 0,
            "phases_with_choices": 0,
            "min_choices_per_phase": 0,
            "max_choices_per_phase": 0,
            "phases_with_hidden_consequences": 0,
        }
        
        phases = template.phases.all()
        total_choices = 0
        phases_with_choices = 0
        min_choices = float('inf')
        max_choices = 0
        phases_with_hidden = 0
        
        for phase in phases:
            available_actions = phase.available_actions or []
            action_count = len(available_actions)
            
            if action_count > 0:
                phases_with_choices += 1
                total_choices += action_count
                min_choices = min(min_choices, action_count)
                max_choices = max(max_choices, action_count)
                
                # Check for hidden consequences
                for action in available_actions:
                    if action.get('hidden_consequences'):
                        phases_with_hidden += 1
                        break
        
        details["total_choices"] = total_choices
        details["phases_with_choices"] = phases_with_choices
        details["min_choices_per_phase"] = min_choices if min_choices != float('inf') else 0
        details["max_choices_per_phase"] = max_choices
        details["phases_with_hidden_consequences"] = phases_with_hidden
        
        # Score minimum choices (10 pts)
        if phases_with_choices > 0:
            avg_choices = total_choices / phases_with_choices
            if avg_choices >= 4:
                score += 10
            elif avg_choices >= 3:
                score += 7
            elif avg_choices >= 2:
                score += 4
        
        # Score choice variety (10 pts)
        if phases_with_choices > 0:
            # Check if choices have different types
            choice_types = set()
            for phase in phases:
                for action in phase.available_actions or []:
                    if action.get('type'):
                        choice_types.add(action.get('type'))
            
            if len(choice_types) >= 3:
                score += 10
            elif len(choice_types) >= 2:
                score += 7
            elif len(choice_types) >= 1:
                score += 3
        
        # Score hidden consequences (5 pts)
        if phases_with_choices > 0:
            hidden_pct = phases_with_hidden / phases_with_choices
            if hidden_pct >= 0.5:
                score += 5
            elif hidden_pct >= 0.3:
                score += 3
            elif hidden_pct >= 0.1:
                score += 1
        
        return score, details
    
    def _calculate_consequence_depth(self, template) -> tuple:
        """
        Calculate consequence depth score (0-25 points).
        
        Breakdown:
        - Resource changes (10 pts)
        - Environment changes (10 pts)
        - Narrative consequences (5 pts)
        """
        score = 0
        details = {
            "phases_with_resource_changes": 0,
            "phases_with_environment_changes": 0,
            "phases_with_narrative": 0,
            "total_consequences": 0,
        }
        
        phases = template.phases.all()
        phases_with_resources = 0
        phases_with_environment = 0
        phases_with_narrative = 0
        total_consequences = 0
        
        for phase in phases:
            # Check for resource changes in transitions
            transitions = phase.transitions or {}
            if transitions:
                phases_with_resources += 1
                total_consequences += len(transitions)
            
            # Check for environment changes in endings
            endings = template.endings or []
            for ending in endings:
                if ending.get('conditions'):
                    phases_with_environment += 1
                    break
            
            # Check for narrative
            if phase.narrative_prompt or phase.static_narrative:
                phases_with_narrative += 1
        
        details["phases_with_resource_changes"] = phases_with_resources
        details["phases_with_environment_changes"] = phases_with_environment
        details["phases_with_narrative"] = phases_with_narrative
        details["total_consequences"] = total_consequences
        
        # Score resource changes (10 pts)
        if phases.count() > 0:
            resource_pct = phases_with_resources / phases.count()
            if resource_pct >= 0.8:
                score += 10
            elif resource_pct >= 0.5:
                score += 7
            elif resource_pct >= 0.3:
                score += 4
        
        # Score environment changes (10 pts)
        if len(endings) >= 3:
            score += 10
        elif len(endings) >= 2:
            score += 7
        elif len(endings) >= 1:
            score += 4
        
        # Score narrative (5 pts)
        if phases.count() > 0:
            narrative_pct = phases_with_narrative / phases.count()
            if narrative_pct >= 0.9:
                score += 5
            elif narrative_pct >= 0.7:
                score += 3
            elif narrative_pct >= 0.5:
                score += 2
        
        return score, details
    
    def _calculate_ai_prompt_quality(self, template) -> tuple:
        """
        Calculate AI prompt quality score (0-25 points).
        
        Breakdown:
        - Narrative prompt quality (10 pts)
        - Evaluation criteria quality (10 pts)
        - AI config completeness (5 pts)
        """
        score = 0
        details = {
            "narrative_prompt_quality": 0,
            "evaluation_criteria_quality": 0,
            "ai_config_complete": False,
            "has_static_fallback": False,
        }
        
        # Check narrative prompts (10 pts)
        phases = template.phases.all()
        narrative_prompts = [p.narrative_prompt for p in phases if p.narrative_prompt]
        
        if len(narrative_prompts) >= MIN_PHASES:
            score += 10
            details["narrative_prompt_quality"] = 10
        elif len(narrative_prompts) >= 2:
            score += 7
            details["narrative_prompt_quality"] = 7
        elif len(narrative_prompts) >= 1:
            score += 4
            details["narrative_prompt_quality"] = 4
        
        # Check evaluation criteria (10 pts)
        phases_with_criteria = sum(1 for p in phases if p.evaluation_criteria)
        
        if phases_with_criteria >= phases.count():
            score += 10
            details["evaluation_criteria_quality"] = 10
        elif phases_with_criteria >= phases.count() * 0.7:
            score += 7
            details["evaluation_criteria_quality"] = 7
        elif phases_with_criteria >= phases.count() * 0.5:
            score += 4
            details["evaluation_criteria_quality"] = 4
        
        # Check AI config completeness (5 pts)
        ai_config = template.ai_config
        if ai_config:
            has_all_prompts = all([
                ai_config.narrator_prompt,
                ai_config.evaluator_prompt,
                ai_config.coach_prompt,
            ])
            
            if has_all_prompts:
                score += 5
                details["ai_config_complete"] = True
            else:
                score += 2
                details["ai_config_complete"] = False
        else:
            # Check for static fallback
            has_static = any(p.static_narrative or p.static_narrative_ar for p in phases)
            if has_static:
                score += 2
                details["has_static_fallback"] = True
        
        return score, details
    
    def _calculate_objective_alignment(self, template) -> tuple:
        """
        Calculate objective alignment score (0-15 bonus points).

        Breakdown:
        - Has learning objectives defined (5 pts)
        - Has target skills defined (5 pts)
        - Objectives align with phases (5 pts)
        """
        score = 0
        details = {
            "has_objectives": False,
            "objectives_count": 0,
            "has_target_skills": False,
            "target_skills_count": 0,
            "phase_alignment": 0,
        }

        objectives = getattr(template, 'learning_objectives', None) or []
        target_skills = getattr(template, 'target_skills', None) or []

        # Has learning objectives (5 pts)
        if objectives and len(objectives) >= 2:
            score += 5
            details["has_objectives"] = True
            details["objectives_count"] = len(objectives)
        elif objectives and len(objectives) >= 1:
            score += 2
            details["has_objectives"] = True
            details["objectives_count"] = len(objectives)

        # Has target skills (5 pts)
        if target_skills and len(target_skills) >= 3:
            score += 5
            details["has_target_skills"] = True
            details["target_skills_count"] = len(target_skills)
        elif target_skills and len(target_skills) >= 1:
            score += 2
            details["has_target_skills"] = True
            details["target_skills_count"] = len(target_skills)

        # Objectives align with phases (5 pts)
        if objectives and hasattr(template, 'phases'):
            phases = template.phases.all()
            phase_count = phases.count()
            if phase_count > 0 and len(objectives) > 0:
                ratio = min(phase_count / len(objectives), len(objectives) / max(phase_count, 1))
                if ratio >= 0.5:
                    score += 5
                    details["phase_alignment"] = 5
                elif ratio >= 0.3:
                    score += 3
                    details["phase_alignment"] = 3

        return score, details

    def _generate_recommendations(
        self,
        phase_details: dict,
        choice_details: dict,
        consequence_details: dict,
        ai_details: dict,
        objective_details: dict = None,
    ) -> List[str]:
        """Generate improvement recommendations based on score details"""
        recommendations = []
        
        # Phase variety recommendations
        if not phase_details.get("has_minimum_phases"):
            recommendations.append(
                f"Add more phases (minimum {MIN_PHASES} required, current: {phase_details.get('phase_count', 0)})"
            )
        
        if len(phase_details.get("phase_types", [])) < 3:
            recommendations.append(
                "Add phases with different input modes (choices, open_ended, code, conversation)"
            )
        
        # Choice diversity recommendations
        if choice_details.get("min_choices_per_phase", float('inf')) < MIN_CHOICES_PER_PHASE:
            recommendations.append(
                f"Add more choices per phase (minimum {MIN_CHOICES_PER_PHASE} required)"
            )
        
        if choice_details.get("phases_with_hidden_consequences", 0) == 0:
            recommendations.append(
                "Add hidden consequences to create more engaging decision-making"
            )
        
        # Consequence depth recommendations
        if consequence_details.get("phases_with_resource_changes", 0) < phase_details.get("phase_count", 0) * 0.8:
            recommendations.append(
                "Add resource changes to most phases for more impactful decisions"
            )
        
        if len(consequence_details.get("endings", [])) < 3:
            recommendations.append(
                "Add more endings (minimum 3 recommended) for varied outcomes"
            )
        
        # AI prompt quality recommendations
        if not ai_details.get("ai_config_complete"):
            recommendations.append(
                "Complete AI config with all required prompts (narrator, evaluator, coach)"
            )
        
        if ai_details.get("narrative_prompt_quality", 0) < 10:
            recommendations.append(
                "Add detailed narrative prompts for each phase"
            )

        # Objective alignment recommendations
        if objective_details:
            if not objective_details.get("has_objectives"):
                recommendations.append(
                    "Add learning_objectives to define what the learner will achieve"
                )
            if not objective_details.get("has_target_skills"):
                recommendations.append(
                    "Add target_skills to specify which skills are practiced"
                )

        return recommendations
    
    def validate_for_publishing(self, template) -> Dict[str, Any]:
        """
        Validate if a simulation is ready for publishing.
        
        Returns:
            {
                "valid": bool,
                "quality_score": SimulationQualityScore,
                "blocking_issues": list,
                "warnings": list,
            }
        """
        quality_score = self.calculate_quality_score(template)
        blocking_issues = []
        warnings = []
        
        # Check minimum requirements
        phases_count = template.phases.count()
        
        if phases_count < MIN_PHASES:
            blocking_issues.append(f"Minimum {MIN_PHASES} phases required (current: {phases_count})")
        
        if not template.title:
            blocking_issues.append("Simulation title is required")
        
        if not template.description:
            blocking_issues.append("Simulation description is required")
        
        if quality_score.total < MIN_QUALITY_SCORE:
            blocking_issues.append(
                f"Quality score must be at least {MIN_QUALITY_SCORE} (current: {quality_score.total})"
            )
        
        # Warnings (non-blocking)
        if not template.ai_config:
            warnings.append("AI config is missing - using fallback generation")
        
        if quality_score.phase_variety < 15:
            warnings.append("Phase variety could be improved")
        
        if quality_score.choice_diversity < 15:
            warnings.append("Choice diversity could be improved")
        
        return {
            "valid": len(blocking_issues) == 0,
            "quality_score": quality_score,
            "blocking_issues": blocking_issues,
            "warnings": warnings,
        }
    
    def get_difficulty_calibration(self, template) -> Dict[str, Any]:
        """
        Get difficulty calibration analysis for a simulation.
        
        Returns:
            {
                "calculated_difficulty": str,
                "confidence": float,
                "factors": dict,
                "recommendations": list
            }
        """
        quality_score = self.calculate_quality_score(template)
        
        # Calculate difficulty based on multiple factors
        factors = {
            "phase_count": template.phases.count(),
            "choice_complexity": self._analyze_choice_complexity(template),
            "consequence_complexity": self._analyze_consequence_complexity(template),
            "ai_config_quality": quality_score.ai_prompt_quality,
        }
        
        # Calculate difficulty score (0-100)
        difficulty_score = (
            factors["phase_count"] * 5 +
            factors["choice_complexity"] * 10 +
            factors["consequence_complexity"] * 10 +
            factors["ai_config_quality"]
        )
        
        # Determine difficulty level
        if difficulty_score >= 70:
            calculated_difficulty = "advanced"
        elif difficulty_score >= 40:
            calculated_difficulty = "intermediate"
        else:
            calculated_difficulty = "beginner"
        
        # Calculate confidence
        confidence = min(0.95, 0.5 + (quality_score.total / 100) * 0.45)
        
        # Generate recommendations
        recommendations = []
        if calculated_difficulty != template.difficulty:
            recommendations.append(
                f"Consider updating difficulty from '{template.difficulty}' to '{calculated_difficulty}'"
            )
        
        if factors["choice_complexity"] < 5:
            recommendations.append("Add more complex choices to increase difficulty")
        
        if factors["consequence_complexity"] < 5:
            recommendations.append("Add more complex consequences to increase difficulty")
        
        return {
            "calculated_difficulty": calculated_difficulty,
            "confidence": round(confidence, 2),
            "factors": factors,
            "recommendations": recommendations,
        }
    
    def _analyze_choice_complexity(self, template) -> int:
        """Analyze choice complexity (0-10)"""
        phases = template.phases.all()
        if not phases:
            return 0
        
        total_complexity = 0
        for phase in phases:
            actions = phase.available_actions or []
            complexity = 0
            
            for action in actions:
                # Check for hidden consequences
                if action.get('hidden_consequences'):
                    complexity += 2
                
                # Check for long descriptions
                if action.get('description') and len(action.get('description', '')) > 50:
                    complexity += 1
            
            total_complexity += complexity
        
        avg_complexity = total_complexity / len(phases) if phases else 0
        return min(10, int(avg_complexity))
    
    def _analyze_consequence_complexity(self, template) -> int:
        """Analyze consequence complexity (0-10)"""
        endings = template.endings or []
        if not endings:
            return 0
        
        total_complexity = 0
        for ending in endings:
            # Check for multiple conditions
            conditions = ending.get('conditions', [])
            total_complexity += len(conditions) * 2
            
            # Check for narrative depth
            if ending.get('narrative') and len(ending.get('narrative', '')) > 100:
                total_complexity += 2
        
        return min(10, total_complexity)


# ---------------------------------------------------------------------------
# Dict wrappers — let the scoring logic run on raw AI-generated dicts
# before any DB rows exist.
# ---------------------------------------------------------------------------

class _ListAsQueryset:
    """Minimal list wrapper that exposes .all(), .count(), iteration."""

    def __init__(self, items):
        self._items = items

    def all(self):
        return self

    def count(self):
        return len(self._items)

    def __iter__(self):
        return iter(self._items)

    def __len__(self):
        return len(self._items)


class _PhaseDictWrapper:
    """Makes a phase dict look like a SimulationPhase model instance."""

    def __init__(self, d: dict):
        self.pk = d.get('phase_id', 0)
        self.input_mode = d.get('input_mode', 'text')
        self.max_phase_score = d.get('max_phase_score', 100)
        self.available_actions = d.get('available_actions', [])
        self.transitions = d.get('transitions', {})
        self.narrative_prompt = d.get('narrative_prompt', '')
        self.static_narrative = d.get('static_narrative', '')
        self.static_narrative_ar = d.get('static_narrative_ar', '')
        self.evaluation_criteria = d.get('evaluation_criteria', [])


class _TemplateDictWrapper:
    """Makes a simulation data dict look like a SimulationTemplate model."""

    def __init__(self, data: dict):
        self.title = data.get('title', '')
        self.title_ar = data.get('title_ar', '')
        self.description = data.get('description', '')
        self.description_ar = data.get('description_ar', '')
        self.difficulty = data.get('difficulty', 'intermediate')
        self.endings = data.get('endings', [])
        self.learning_objectives = data.get('learning_objectives', [])
        self.target_skills = data.get('target_skills', [])
        self.ai_config = None
        self.domain = None
        phase_wrappers = [_PhaseDictWrapper(p) for p in data.get('phases', [])]
        self.phases = _ListAsQueryset(phase_wrappers)


def calculate_quality_score_from_dict(simulation_data: dict) -> SimulationQualityScore:
    """Score a simulation from raw AI-generated dict, before any DB write."""
    wrapper = _TemplateDictWrapper(simulation_data)
    return get_simulation_quality_assurance_service().calculate_quality_score(wrapper)


# Singleton instance
_simulation_qa_service = None


def get_simulation_quality_assurance_service() -> SimulationQualityAssuranceService:
    """Get or create the SimulationQualityAssuranceService singleton"""
    global _simulation_qa_service
    if _simulation_qa_service is None:
        _simulation_qa_service = SimulationQualityAssuranceService()
    return _simulation_qa_service