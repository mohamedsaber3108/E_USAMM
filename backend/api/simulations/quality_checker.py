"""
Simulation Quality Checker

Automated validation to ensure simulations meet quality standards before activation.
"""

from typing import List, Dict, Any
from .models import SimulationTemplate, SimulationPhase

class SimulationQualityReport:
    def __init__(self):
        self.errors: List[str] = []
        self.warnings: List[str] = []
        self.info: List[str] = []
        self.score: float = 0.0
    
    def is_passing(self) -> bool:
        """Simulation passes if no errors and score >= 70"""
        return len(self.errors) == 0 and self.score >= 70.0
    
    def add_error(self, message: str):
        self.errors.append(message)
    
    def add_warning(self, message: str):
        self.warnings.append(message)
    
    def add_info(self, message: str):
        self.info.append(message)

def check_simulation_quality(template: SimulationTemplate) -> SimulationQualityReport:
    """
    Comprehensive quality check for a simulation template.
    
    Checks:
    - Content completeness
    - Branching logic validity
    - Arabic content quality
    - Realistic difficulty calibration
    - XP/time alignment
    """
    report = SimulationQualityReport()
    score_components = []
    
    # 1. Basic Content Checks (20 points)
    if not template.title or len(template.title) < 10:
        report.add_error("Title too short (min 10 characters)")
    else:
        score_components.append(5)
    
    if not template.description or len(template.description) < 50:
        report.add_error("Description too short (min 50 characters)")
    else:
        score_components.append(5)
    
    if not template.title_ar:
        report.add_warning("Arabic title missing")
    else:
        score_components.append(5)
    
    if not template.description_ar:
        report.add_warning("Arabic description missing")
    else:
        score_components.append(5)
    
    # 2. Phase Structure (25 points)
    phases = template.phases.all()
    phase_count = phases.count()
    
    if phase_count < 3:
        report.add_error(f"Too few phases ({phase_count}). Minimum 3 for meaningful simulation.")
    elif phase_count > 20:
        report.add_warning(f"Many phases ({phase_count}). Ensure learner engagement doesn't drop.")
        score_components.append(20)
    else:
        score_components.append(25)
    
    # 3. Branching Logic (20 points)
    has_branching = False
    for phase in phases:
        if phase.transitions and len(phase.transitions) > 1:
            has_branching = True
            break
    
    if not has_branching:
        report.add_warning("No branching detected. Simulation is linear.")
        score_components.append(10)
    else:
        score_components.append(20)
    
    # 4. Decision Richness (15 points)
    insufficient_choices = []
    for phase in phases:
        if phase.input_mode == 'choices':
            action_count = len(phase.available_actions)
            if action_count < 2:
                insufficient_choices.append(phase.title)
    
    if insufficient_choices:
        report.add_error(f"Phases with < 2 choices: {', '.join(insufficient_choices[:3])}")
    else:
        score_components.append(15)
    
    # 5. Arabic Quality (10 points)
    ar_phases = [p for p in phases if p.title_ar and p.narrative_prompt_ar]
    ar_coverage = (len(ar_phases) / phase_count * 100) if phase_count > 0 else 0
    
    if ar_coverage < 50:
        report.add_error(f"Poor Arabic coverage: {ar_coverage:.0f}% of phases")
    elif ar_coverage < 80:
        report.add_warning(f"Incomplete Arabic: {ar_coverage:.0f}% of phases")
        score_components.append(5)
    else:
        score_components.append(10)
    
    # 6. Reward Calibration (10 points)
    expected_xp = phase_count * 15  # ~15 XP per phase
    if template.xp_reward < expected_xp * 0.5 or template.xp_reward > expected_xp * 2:
        report.add_warning(f"XP mismatch: {template.xp_reward} (expected ~{expected_xp} based on {phase_count} phases)")
        score_components.append(5)
    else:
        score_components.append(10)
    
    report.score = sum(score_components)
    
    if report.is_passing():
        report.add_info(f"✅ Simulation passes quality check with score {report.score}/100")
    else:
        report.add_info(f"❌ Simulation fails quality check. Score: {report.score}/100. Fix errors before activation.")
    
    return report

def generate_quality_report_text(report: SimulationQualityReport) -> str:
    """Format quality report as readable text"""
    lines = []
    lines.append(f"Quality Score: {report.score}/100")
    lines.append(f"Status: {'PASS ✅' if report.is_passing() else 'FAIL ❌'}")
    lines.append("")
    
    if report.errors:
        lines.append("ERRORS:")
        for err in report.errors:
            lines.append(f"  ❌ {err}")
        lines.append("")
    
    if report.warnings:
        lines.append("WARNINGS:")
        for warn in report.warnings:
            lines.append(f"  ⚠️  {warn}")
        lines.append("")
    
    if report.info:
        lines.append("INFO:")
        for info in report.info:
            lines.append(f"  ℹ️  {info}")
    
    return "\n".join(lines)