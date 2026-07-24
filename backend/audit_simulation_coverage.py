#!/usr/bin/env python
"""
Simulation Coverage Audit Script
Generates a comprehensive report of simulation coverage across domains and specializations.
"""

import os
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.base')
django.setup()

from django.db.models import Count
from api.simulations.models import SimulationTemplate, DomainSpecialization
from api.courses.models import Domain


def generate_coverage_report():
    """Generate simulation coverage report and save to file."""
    
    report_lines = []
    report_lines.append("# Simulation Coverage Report")
    report_lines.append("")
    report_lines.append("## Overview")
    report_lines.append("")
    
    # Total simulations
    total_sims = SimulationTemplate.objects.count()
    report_lines.append(f"**Total Simulations:** {total_sims}")
    report_lines.append("")
    
    # Simulations by difficulty
    report_lines.append("## Simulations by Difficulty")
    report_lines.append("")
    
    for difficulty in ['beginner', 'intermediate', 'advanced']:
        count = SimulationTemplate.objects.filter(difficulty=difficulty).count()
        report_lines.append(f"- **{difficulty.capitalize()}:** {count}")
    report_lines.append("")
    
    # Simulations by experience type
    report_lines.append("## Simulations by Experience Type")
    report_lines.append("")
    
    experience_counts = SimulationTemplate.objects.values('experience_type').annotate(count=Count('id'))
    for item in experience_counts:
        report_lines.append(f"- **{item['experience_type']}:** {item['count']}")
    report_lines.append("")
    
    # Simulations by interface type
    report_lines.append("## Simulations by Interface Type")
    report_lines.append("")
    
    interface_counts = SimulationTemplate.objects.values('interface_type').annotate(count=Count('id'))
    for item in interface_counts:
        report_lines.append(f"- **{item['interface_type']}:** {item['count']}")
    report_lines.append("")
    
    # Coverage by Domain
    report_lines.append("## Coverage by Domain")
    report_lines.append("")
    
    for domain in Domain.objects.filter(active=True).order_by('display_order', 'name'):
        sims = SimulationTemplate.objects.filter(domain=domain)
        sim_count = sims.count()
        
        # Count by difficulty
        beginner_count = sims.filter(difficulty='beginner').count()
        intermediate_count = sims.filter(difficulty='intermediate').count()
        advanced_count = sims.filter(difficulty='advanced').count()
        
        report_lines.append(f"### {domain.name}")
        report_lines.append("")
        report_lines.append(f"- **Total Simulations:** {sim_count}")
        report_lines.append(f"- **Beginner:** {beginner_count}")
        report_lines.append(f"- **Intermediate:** {intermediate_count}")
        report_lines.append(f"- **Advanced:** {advanced_count}")
        
        # Check for specialization coverage
        specializations = DomainSpecialization.objects.filter(domain=domain, is_active=True)
        spec_count = specializations.count()
        sims_with_spec = sims.filter(specialization__isnull=False).distinct().count()
        
        report_lines.append(f"- **Domain Specializations:** {spec_count}")
        report_lines.append(f"- **Simulations with Specialization:** {sims_with_spec}")
        
        if spec_count > 0:
            coverage_rate = (sims_with_spec / spec_count * 100) if spec_count > 0 else 0
            report_lines.append(f"- **Coverage Rate:** {coverage_rate:.1f}%")
        
        report_lines.append("")
        
        # List specializations and their simulation counts
        if spec_count > 0:
            report_lines.append("#### Specialization Coverage")
            report_lines.append("")
            for spec in specializations:
                spec_sims = sims.filter(specialization=spec).count()
                report_lines.append(f"- {spec.name}: {spec_sims} simulation(s)")
            report_lines.append("")
    
    # Gap Analysis
    report_lines.append("## Coverage Gaps")
    report_lines.append("")
    
    # Domains with no simulations
    domains_without_sims = Domain.objects.filter(active=True).exclude(simulations__isnull=False).distinct()
    if domains_without_sims.exists():
        report_lines.append("### Domains with No Simulations")
        report_lines.append("")
        for domain in domains_without_sims:
            report_lines.append(f"- {domain.name}")
        report_lines.append("")
    
    # Specializations with no simulations
    specs_without_sims = DomainSpecialization.objects.filter(is_active=True).exclude(simulations__isnull=False).distinct()
    if specs_without_sims.exists():
        report_lines.append("### Specializations with No Simulations")
        report_lines.append("")
        for spec in specs_without_sims:
            report_lines.append(f"- {spec.domain.name} → {spec.name}")
        report_lines.append("")
    
    # Difficulty gaps per domain
    report_lines.append("### Difficulty Gaps by Domain")
    report_lines.append("")
    
    for domain in Domain.objects.filter(active=True).order_by('display_order', 'name'):
        sims = SimulationTemplate.objects.filter(domain=domain)
        
        gaps = []
        if sims.filter(difficulty='beginner').count() == 0:
            gaps.append("beginner")
        if sims.filter(difficulty='intermediate').count() == 0:
            gaps.append("intermediate")
        if sims.filter(difficulty='advanced').count() == 0:
            gaps.append("advanced")
        
        if gaps:
            report_lines.append(f"- **{domain.name}:** Missing {', '.join(gaps)} level(s)")
    
    report_lines.append("")
    
    # Experience Type Gaps
    report_lines.append("## Experience Type Coverage Gaps")
    report_lines.append("")
    
    all_experience_types = ['scenario', 'debug', 'incident', 'conversation', 'campaign', 'case_study', 'audit', 'build']
    
    for domain in Domain.objects.filter(active=True).order_by('display_order', 'name'):
        sims = SimulationTemplate.objects.filter(domain=domain)
        domain_types = set(sims.values_list('experience_type', flat=True).distinct())
        
        missing_types = [t for t in all_experience_types if t not in domain_types]
        
        if missing_types:
            report_lines.append(f"- **{domain.name}:** Missing {', '.join(missing_types)}")
    
    report_lines.append("")
    
    # Recommendations
    report_lines.append("## Recommendations")
    report_lines.append("")
    report_lines.append("### Priority 1: Fill Critical Gaps")
    report_lines.append("")
    
    # Count domains with no simulations
    domains_needing_sims = Domain.objects.filter(active=True).exclude(simulations__isnull=False).distinct().count()
    report_lines.append(f"1. **{domains_needing_sims} domain(s)** have no simulations at all")
    report_lines.append("")
    
    # Count specializations with no simulations
    specs_needing_sims = DomainSpecialization.objects.filter(is_active=True).exclude(simulations__isnull=False).distinct().count()
    report_lines.append(f"2. **{specs_needing_sims} specialization(s)** have no simulations")
    report_lines.append("")
    
    report_lines.append("### Priority 2: Improve Difficulty Balance")
    report_lines.append("")
    
    # Count domains missing beginner content
    domains_missing_beginner = 0
    for domain in Domain.objects.filter(active=True):
        if SimulationTemplate.objects.filter(domain=domain, difficulty='beginner').count() == 0:
            domains_missing_beginner += 1
    report_lines.append(f"1. **{domains_missing_beginner} domain(s)** lack beginner-level simulations")
    report_lines.append("")
    
    report_lines.append("### Priority 3: Expand Experience Types")
    report_lines.append("")
    report_lines.append("1. Consider adding more interactive experience types (debug, incident, campaign)")
    report_lines.append("2. Ensure each domain has at least 3 different experience types")
    report_lines.append("")
    
    report_lines.append("### Priority 4: Specialization Mapping")
    report_lines.append("")
    report_lines.append("1. Map existing simulations to specific specializations")
    report_lines.append("2. Create new simulations targeting high-priority specializations")
    report_lines.append("")
    
    # Summary statistics
    report_lines.append("## Summary Statistics")
    report_lines.append("")
    
    total_domains = Domain.objects.filter(active=True).count()
    domains_with_sims = Domain.objects.filter(simulations__isnull=False).distinct().count()
    domain_coverage = (domains_with_sims / total_domains * 100) if total_domains > 0 else 0
    
    total_specs = DomainSpecialization.objects.filter(is_active=True).count()
    specs_with_sims = DomainSpecialization.objects.filter(simulations__isnull=False).distinct().count()
    spec_coverage = (specs_with_sims / total_specs * 100) if total_specs > 0 else 0
    
    report_lines.append(f"- **Domain Coverage:** {domains_with_sims}/{total_domains} ({domain_coverage:.1f}%)")
    report_lines.append(f"- **Specialization Coverage:** {specs_with_sims}/{total_specs} ({spec_coverage:.1f}%)")
    report_lines.append(f"- **Average Simulations per Domain:** {total_sims/total_domains:.1f}" if total_domains > 0 else "- **Average Simulations per Domain:** N/A")
    report_lines.append("")
    
    # Save report
    report_content = "\n".join(report_lines)
    
    output_path = r"m:\E-USAM\SIMULATION_COVERAGE_REPORT.md"
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(report_content)
    
    print(f"Coverage report generated: {output_path}")
    print(f"Total simulations: {total_sims}")
    print(f"Total domains: {total_domains}")
    print(f"Domains with simulations: {domains_with_sims}")
    
    return report_content


if __name__ == "__main__":
    generate_coverage_report()