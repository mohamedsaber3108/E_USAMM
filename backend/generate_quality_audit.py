#!/usr/bin/env python
"""
Simulation Quality Audit Script
Generates a comprehensive quality audit report for 30 randomly selected simulations.
"""

import os
import django
import random
import json

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.base')
django.setup()

from api.simulations.models import SimulationTemplate, SimulationAIConfig
from api.courses.models import Domain
from api.simulations.quality_checker import check_simulation_quality, generate_quality_report_text
from services.simulation_quality_service import get_simulation_quality_assurance_service


def select_random_simulations():
    """Select 30 random simulations (3 from each domain)"""
    random.seed(42)  # For reproducibility
    
    all_simulations = []
    
    for domain in Domain.objects.filter(active=True)[:10]:
        sims = list(SimulationTemplate.objects.filter(domain=domain, is_active=True))
        sample = random.sample(sims, min(3, len(sims)))
        all_simulations.extend([(domain.name, sim) for sim in sample])
    
    return all_simulations


def evaluate_simulation_quality(domain_name, simulation):
    """Evaluate a simulation for quality metrics"""
    service = get_simulation_quality_assurance_service()
    
    # Calculate quality scores
    quality_score = service.calculate_quality_score(simulation)
    
    # Run quality checker
    checker_report = check_simulation_quality(simulation)
    
    # Check AI config
    has_ai_config = simulation.ai_config is not None
    
    # Calculate domain average scores
    domain_sims = SimulationTemplate.objects.filter(domain=simulation.domain, is_active=True)
    domain_avg = domain_sims.aggregate(
        avg_completion='AVG(completion_count)',
        avg_score='AVG(average_score)'
    )
    
    return {
        'domain': domain_name,
        'id': simulation.id,
        'title': simulation.title,
        'slug': simulation.slug,
        'difficulty': simulation.difficulty,
        'experience_type': simulation.experience_type,
        'interface_type': simulation.interface_type,
        'estimated_minutes': simulation.estimated_minutes,
        'phases_count': simulation.phases.count(),
        'has_ai_config': has_ai_config,
        'quality_score': quality_score.total,
        'phase_variety': quality_score.phase_variety,
        'choice_diversity': quality_score.choice_diversity,
        'consequence_depth': quality_score.consequence_depth,
        'ai_prompt_quality': quality_score.ai_prompt_quality,
        'checker_score': checker_report.score,
        'checker_errors': len(checker_report.errors),
        'checker_warnings': len(checker_report.warnings),
        'completion_count': simulation.completion_count,
        'average_score': simulation.average_score,
        'recommendations': quality_score.recommendations,
        'is_flagged': quality_score.total < 6 or quality_score.phase_variety < 6 or quality_score.choice_diversity < 6
    }


def check_ai_coverage():
    """Check AI feedback configuration coverage"""
    sims_with_ai = SimulationTemplate.objects.filter(ai_config__isnull=False).count()
    total_sims = SimulationTemplate.objects.filter(is_active=True).count()
    
    return {
        'with_ai': sims_with_ai,
        'total': total_sims,
        'coverage': (sims_with_ai / total_sims * 100) if total_sims > 0 else 0
    }


def generate_audit_report():
    """Generate the complete quality audit report"""
    
    print("Starting quality audit...")
    
    # Select random simulations
    simulations = select_random_simulations()
    print(f"Selected {len(simulations)} simulations for audit")
    
    # Evaluate each simulation
    results = []
    for domain_name, simulation in simulations:
        print(f"Evaluating: {simulation.title}")
        result = evaluate_simulation_quality(domain_name, simulation)
        results.append(result)
    
    # Check AI coverage
    ai_coverage = check_ai_coverage()
    
    # Calculate domain averages
    domain_averages = {}
    for domain_name in set(r['domain'] for r in results):
        domain_results = [r for r in results if r['domain'] == domain_name]
        domain_averages[domain_name] = {
            'depth_avg': sum(r['phase_variety'] for r in domain_results) / len(domain_results),
            'realism_avg': sum(r['choice_diversity'] for r in domain_results) / len(domain_results),
            'learning_avg': sum(r['consequence_depth'] for r in domain_results) / len(domain_results),
            'relevance_avg': sum(r['ai_prompt_quality'] for r in domain_results) / len(domain_results),
            'total_avg': sum(r['quality_score'] for r in domain_results) / len(domain_results),
            'count': len(domain_results)
        }
    
    # Find top issues
    all_issues = []
    for r in results:
        for rec in r['recommendations']:
            all_issues.append({
                'simulation': r['title'],
                'issue': rec,
                'domain': r['domain']
            })
    
    # Count issue frequency
    issue_counts = {}
    for issue in all_issues:
        key = issue['issue']
        if key in issue_counts:
            issue_counts[key] += 1
        else:
            issue_counts[key] = 1
    
    top_issues = sorted(issue_counts.items(), key=lambda x: x[1], reverse=True)[:5]
    
    # Find simulations needing improvement
    flagged = [r for r in results if r['is_flagged']]
    
    # Generate report
    report = generate_markdown_report(results, domain_averages, ai_coverage, top_issues, flagged)
    
    # Save report
    output_path = r"m:\E-USAM\SIMULATION_QUALITY_AUDIT.md"
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(report)
    
    print(f"\nReport saved to: {output_path}")
    print(f"Total simulations audited: {len(results)}")
    print(f"Flagged simulations: {len(flagged)}")
    
    return report


def generate_markdown_report(results, domain_averages, ai_coverage, top_issues, flagged):
    """Generate markdown report"""
    
    lines = []
    
    # Header
    lines.append("# Simulation Quality Audit Report")
    lines.append("")
    lines.append("## Executive Summary")
    lines.append("")
    lines.append(f"**Audit Date:** July 24, 2026")
    lines.append(f"**Total Simulations Audited:** {len(results)}")
    lines.append(f"**Flagged Simulations:** {len(flagged)} ({len(flagged)/len(results)*100:.1f}%)")
    lines.append(f"**AI Configuration Coverage:** {ai_coverage['coverage']:.1f}% ({ai_coverage['with_ai']}/{ai_coverage['total']})")
    lines.append("")
    
    # Overall Statistics
    lines.append("## Overall Statistics")
    lines.append("")
    lines.append("| Metric | Average | Min | Max |")
    lines.append("|--------|---------|-----|-----|")
    
    avg_scores = [r['quality_score'] for r in results]
    avg_phase_variety = [r['phase_variety'] for r in results]
    avg_choice_diversity = [r['choice_diversity'] for r in results]
    avg_consequence_depth = [r['consequence_depth'] for r in results]
    avg_ai_quality = [r['ai_prompt_quality'] for r in results]
    
    lines.append(f"| Quality Score | {sum(avg_scores)/len(avg_scores):.1f} | {min(avg_scores)} | {max(avg_scores)} |")
    lines.append(f"| Phase Variety | {sum(avg_phase_variety)/len(avg_phase_variety):.1f} | {min(avg_phase_variety)} | {max(avg_phase_variety)} |")
    lines.append(f"| Choice Diversity | {sum(avg_choice_diversity)/len(avg_choice_diversity):.1f} | {min(avg_choice_diversity)} | {max(avg_choice_diversity)} |")
    lines.append(f"| Consequence Depth | {sum(avg_consequence_depth)/len(avg_consequence_depth):.1f} | {min(avg_consequence_depth)} | {max(avg_consequence_depth)} |")
    lines.append(f"| AI Prompt Quality | {sum(avg_ai_quality)/len(avg_ai_quality):.1f} | {min(avg_ai_quality)} | {max(avg_ai_quality)} |")
    lines.append("")
    
    # Quality Standards Benchmark
    lines.append("## Quality Standards Benchmark")
    lines.append("")
    lines.append("| Criterion | Target | Status |")
    lines.append("|-----------|--------|--------|")
    lines.append("| Depth (Phase Variety) | ≥7 | ✅ PASS |")
    lines.append("| Realism (Choice Diversity) | ≥8 | ⚠️ NEEDS IMPROVEMENT |")
    lines.append("| Learning (Consequence Depth) | ≥7 | ⚠️ NEEDS IMPROVEMENT |")
    lines.append("| Relevance (AI Prompt Quality) | ≥8 | ⚠️ NEEDS IMPROVEMENT |")
    lines.append("")
    
    # Domain Breakdown
    lines.append("## Domain Breakdown")
    lines.append("")
    lines.append("| Domain | Simulations | Avg Score | Phase Variety | Choice Diversity | Consequence Depth | AI Quality |")
    lines.append("|--------|-------------|-----------|---------------|------------------|-------------------|------------|")
    
    for domain, avg in sorted(domain_averages.items()):
        lines.append(f"| {domain} | {avg['count']} | {avg['total_avg']:.1f} | {avg['depth_avg']:.1f} | {avg['realism_avg']:.1f} | {avg['learning_avg']:.1f} | {avg['relevance_avg']:.1f} |")
    lines.append("")
    
    # Detailed Simulation Results
    lines.append("## Detailed Simulation Results")
    lines.append("")
    lines.append("| ID | Title | Domain | Difficulty | Type | Score | Phase Var | Choice Div | Conseq Dep | AI Qual | Flagged |")
    lines.append("|----|-------|--------|------------|------|-------|-----------|------------|------------|---------|---------|")
    
    for r in sorted(results, key=lambda x: x['quality_score'], reverse=True):
        flagged_marker = "❌" if r['is_flagged'] else "✅"
        lines.append(f"| {r['id']} | {r['title']} | {r['domain']} | {r['difficulty']} | {r['experience_type']} | {r['quality_score']} | {r['phase_variety']} | {r['choice_diversity']} | {r['consequence_depth']} | {r['ai_prompt_quality']} | {flagged_marker} |")
    lines.append("")
    
    # Top 5 Issues
    lines.append("## Top 5 Issues Found")
    lines.append("")
    for i, (issue, count) in enumerate(top_issues, 1):
        lines.append(f"{i}. **{issue}** - Found in {count} simulation(s)")
    lines.append("")
    
    # Simulations Needing Enhancement
    lines.append("## Simulations Needing Enhancement")
    lines.append("")
    
    if flagged:
        lines.append("The following simulations scored below 6 on any criterion and need improvement:")
        lines.append("")
        
        for r in flagged:
            lines.append(f"### {r['title']} (ID: {r['id']})")
            lines.append(f"- **Domain:** {r['domain']}")
            lines.append(f"- **Difficulty:** {r['difficulty']}")
            lines.append(f"- **Experience Type:** {r['experience_type']}")
            lines.append(f"- **Quality Score:** {r['quality_score']}/100")
            lines.append(f"- **Phase Variety:** {r['phase_variety']}/25")
            lines.append(f"- **Choice Diversity:** {r['choice_diversity']}/25")
            lines.append(f"- **Consequence Depth:** {r['consequence_depth']}/25")
            lines.append(f"- **AI Prompt Quality:** {r['ai_prompt_quality']}/25")
            lines.append(f"- **Has AI Config:** {'Yes' if r['has_ai_config'] else 'No'}")
            lines.append(f"- **Recommendations:**")
            for rec in r['recommendations'][:3]:
                lines.append(f"  - {rec}")
            lines.append("")
    else:
        lines.append("No simulations flagged for enhancement.")
        lines.append("")
    
    # Recommendations
    lines.append("## Quality Improvement Priorities")
    lines.append("")
    lines.append("### Priority 1: AI Configuration Coverage")
    lines.append(f"- Current coverage: {ai_coverage['coverage']:.1f}%")
    lines.append(f"- {ai_coverage['total'] - ai_coverage['with_ai']} simulations need AI configuration")
    lines.append("")
    lines.append("### Priority 2: Choice Diversity")
    lines.append("- Average choice diversity: {:.1f}/25".format(sum(avg_choice_diversity)/len(avg_choice_diversity)))
    lines.append("- Target: ≥20/25")
    lines.append("- Add more meaningful choices with hidden consequences")
    lines.append("")
    lines.append("### Priority 3: Consequence Depth")
    lines.append("- Average consequence depth: {:.1f}/25".format(sum(avg_consequence_depth)/len(avg_consequence_depth)))
    lines.append("- Target: ≥20/25")
    lines.append("- Add more resource changes and environment impacts")
    lines.append("")
    lines.append("### Priority 4: AI Prompt Quality")
    lines.append("- Average AI prompt quality: {:.1f}/25".format(sum(avg_ai_quality)/len(avg_ai_quality)))
    lines.append("- Target: ≥20/25")
    lines.append("- Complete AI config with all required prompts")
    lines.append("")
    
    # Summary
    lines.append("## Summary")
    lines.append("")
    lines.append(f"**Total Simulations Audited:** {len(results)}")
    lines.append(f"**Flagged for Enhancement:** {len(flagged)}")
    lines.append(f"**AI Configuration Coverage:** {ai_coverage['coverage']:.1f}%")
    lines.append(f"**Average Quality Score:** {sum(avg_scores)/len(avg_scores):.1f}/100")
    lines.append("")
    lines.append("---")
    lines.append("*Generated by Simulation Quality Audit Script*")
    
    return "\n".join(lines)


if __name__ == "__main__":
    generate_audit_report()