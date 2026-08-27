"""
Backfill learning_objectives and target_skills for 8 flagged simulations
identified in the quality audit (scores < 60).
"""

from django.db import migrations


BACKFILL_DATA = {
    90: {
        "learning_objectives": [
            "Understand design system architecture and component hierarchy",
            "Apply consistent design tokens across UI components",
            "Create reusable, accessible component patterns",
            "Document design decisions for cross-team adoption",
        ],
        "target_skills": [
            "Design Systems",
            "Component Architecture",
            "Design Tokens",
            "Accessibility (WCAG)",
            "Documentation",
        ],
    },
    87: {
        "learning_objectives": [
            "Evaluate wireframe usability through heuristic analysis",
            "Identify interaction gaps and missing states",
            "Apply Nielsen's usability heuristics to low-fidelity designs",
            "Prioritize design feedback by severity and user impact",
        ],
        "target_skills": [
            "Wireframing",
            "Heuristic Evaluation",
            "Usability Analysis",
            "Interaction Design",
            "Design Critique",
        ],
    },
    96: {
        "learning_objectives": [
            "Assess when and how to pivot a business model",
            "Evaluate market signals that indicate product-market misfit",
            "Design pivot strategy while preserving existing user value",
            "Communicate strategic changes to stakeholders and investors",
        ],
        "target_skills": [
            "Business Model Design",
            "Market Analysis",
            "Strategic Pivoting",
            "Stakeholder Communication",
            "Risk Assessment",
        ],
    },
    36: {
        "learning_objectives": [
            "Design viral marketing loops with measurable K-factors",
            "Evaluate content virality potential across platforms",
            "Build referral mechanisms that incentivize organic sharing",
            "Measure and optimize viral coefficient over time",
        ],
        "target_skills": [
            "Viral Marketing",
            "Growth Loops",
            "Referral Programs",
            "Content Strategy",
            "Analytics & Attribution",
        ],
    },
    84: {
        "learning_objectives": [
            "Plan and execute qualitative UX research studies",
            "Synthesize user interview data into actionable insights",
            "Create research-backed personas and journey maps",
            "Present findings with evidence-based recommendations",
        ],
        "target_skills": [
            "UX Research",
            "User Interviews",
            "Affinity Mapping",
            "Persona Development",
            "Research Synthesis",
        ],
    },
    99: {
        "learning_objectives": [
            "Define minimum viable product scope from user problems",
            "Plan a launch strategy that validates core assumptions",
            "Set success metrics and interpret early traction signals",
            "Iterate on MVP based on real user feedback",
        ],
        "target_skills": [
            "MVP Definition",
            "Launch Strategy",
            "Lean Startup",
            "Metrics & KPIs",
            "Customer Discovery",
        ],
    },
    78: {
        "learning_objectives": [
            "Identify root causes of interpersonal workplace conflicts",
            "Apply active listening and empathy in tense conversations",
            "Facilitate resolution that preserves professional relationships",
            "De-escalate emotionally charged situations constructively",
        ],
        "target_skills": [
            "Conflict Resolution",
            "Active Listening",
            "Emotional Intelligence",
            "Negotiation",
            "Mediation",
        ],
    },
    33: {
        "learning_objectives": [
            "Calculate and optimize customer acquisition cost (CAC)",
            "Evaluate channel efficiency across paid and organic sources",
            "Design experiments to reduce CAC while maintaining quality",
            "Balance short-term acquisition with long-term LTV",
        ],
        "target_skills": [
            "Customer Acquisition",
            "CAC Optimization",
            "Channel Analysis",
            "Marketing Analytics",
            "Experimentation",
        ],
    },
}


def backfill_objectives(apps, schema_editor):
    SimulationTemplate = apps.get_model("simulations", "SimulationTemplate")
    for sim_id, data in BACKFILL_DATA.items():
        SimulationTemplate.objects.filter(id=sim_id).update(
            learning_objectives=data["learning_objectives"],
            target_skills=data["target_skills"],
        )


def reverse_backfill(apps, schema_editor):
    SimulationTemplate = apps.get_model("simulations", "SimulationTemplate")
    for sim_id in BACKFILL_DATA:
        SimulationTemplate.objects.filter(id=sim_id).update(
            learning_objectives=[],
            target_skills=[],
        )


class Migration(migrations.Migration):

    dependencies = [
        ("simulations", "0009_simulationtemplate_learning_objectives"),
    ]

    operations = [
        migrations.RunPython(backfill_objectives, reverse_backfill),
    ]
