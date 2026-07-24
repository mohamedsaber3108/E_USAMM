#!/usr/bin/env python
"""
Specialization Coherence Analysis Script
Maps simulations to specializations and analyzes thematic coherence.
"""

import os
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.base')
django.setup()

from api.simulations.models import SimulationTemplate, DomainSpecialization
from collections import defaultdict


def analyze_specialization_coherence():
    """Analyze coherence of simulations within each specialization."""
    
    print("\n" + "="*80)
    print("🎯 SPECIALIZATION → SIMULATION MAPPING & COHERENCE ANALYSIS")
    print("="*80)
    
    # Get all specializations
    specializations = DomainSpecialization.objects.all().order_by('domain__name', 'name')
    
    results = []
    
    for spec in specializations:
        # Get simulations from same domain
        domain_sims = SimulationTemplate.objects.filter(
            domain=spec.domain,
            is_active=True
        )
        
        # Get simulation titles and descriptions
        sim_titles = list(domain_sims.values_list('title', flat=True))
        sim_descriptions = list(domain_sims.values_list('description', flat=True))
        
        # Check if any simulation titles/descriptions mention specialization keywords
        keywords = spec.name.lower().split()
        related_titles = []
        
        for title in sim_titles:
            title_lower = title.lower()
            if any(keyword in title_lower for keyword in keywords if len(keyword) > 3):
                related_titles.append(title)
        
        # Calculate coherence score
        total_sims = domain_sims.count()
        related_count = len(related_titles)
        
        # Coherence factors
        thematic_score = min(10, (related_count / max(total_sims, 1)) * 10 * 2)  # Weight related sims more
        
        # Check for progression indicators
        progression_indicators = ['beginner', 'intermediate', 'advanced', 'fundamentals', 'intro', 'basic', 'advanced', 'expert']
        has_progression = any(
            any(indicator in (title + desc).lower() for indicator in progression_indicators)
            for title, desc in zip(sim_titles, sim_descriptions)
        )
        
        # Coverage score (how many core topics are covered)
        core_topics = [
            'marketing', 'sales', 'advertising', 'content', 'seo', 'social', 'email',
            'data', 'analysis', 'python', 'sql', 'excel', 'design', 'development',
            'leadership', 'management', 'strategy', 'consulting', 'entrepreneurship'
        ]
        topic_coverage = sum(
            1 for topic in core_topics 
            if topic in (spec.name + spec.description).lower()
        )
        coverage_score = min(10, (topic_coverage / len(core_topics)) * 10)
        
        # Overall coherence score
        coherence_score = round((thematic_score * 0.5 + has_progression * 5 * 0.3 + coverage_score * 0.2), 1)
        
        results.append({
            'specialization': spec.name,
            'domain': spec.domain.name,
            'total_sims': total_sims,
            'related_sims': related_count,
            'related_titles': related_titles[:5],
            'coherence_score': min(10, coherence_score),
            'has_progression': has_progression,
            'coverage_score': round(coverage_score, 1)
        })
    
    return results


def print_detailed_analysis(results):
    """Print detailed analysis for top specializations."""
    
    # Sort by coherence score
    sorted_results = sorted(results, key=lambda x: x['coherence_score'], reverse=True)
    
    print("\n" + "="*80)
    print("📊 DETAILED COHERENCE ANALYSIS")
    print("="*80)
    
    # Top 15 specializations by name (as requested)
    top_specializations = [
        'Performance Marketing', 'Content Marketing', 'SEO & SEM', 'Prompt Engineering',
        'Data Analysis', 'Frontend Development', 'User Research', 'Product Discovery',
        'Incident Response', 'Leadership', 'Entrepreneurship', 'Rate Setting',
        'Strategy Consulting', 'Email Marketing', 'Backend Development'
    ]
    
    print("\n" + "-"*80)
    print("TOP 15 SPECIALIZATIONS ANALYSIS")
    print("-"*80)
    
    for spec_name in top_specializations:
        spec_result = next((r for r in sorted_results if spec_name.lower() in r['specialization'].lower()), None)
        
        if spec_result:
            print(f"\n{spec_result['specialization']} ({spec_result['domain']})")
            print(f"  Coherence Score: {spec_result['coherence_score']}/10")
            print(f"  Total Simulations: {spec_result['total_sims']}")
            print(f"  Related Simulations: {spec_result['related_sims']}")
            print(f"  Has Progression: {'Yes' if spec_result['has_progression'] else 'No'}")
            print(f"  Coverage Score: {spec_result['coverage_score']}/10")
            
            if spec_result['related_titles']:
                print(f"  Sample Related Simulations:")
                for title in spec_result['related_titles'][:3]:
                    print(f"    - {title}")
            else:
                print(f"  ⚠️ No obviously related simulations found")
        else:
            print(f"\n{spec_name}: NOT FOUND")
    
    # Print all specializations sorted by coherence
    print("\n" + "="*80)
    print("ALL SPECIALIZATIONS SORTED BY COHERENCE SCORE")
    print("="*80)
    
    for i, result in enumerate(sorted_results[:30], 1):
        score = result['coherence_score']
        if score < 5:
            status = "⚠️ POOR"
        elif score < 7:
            status = "🟡 ACCEPTABLE"
        elif score < 9:
            status = "🟢 GOOD"
        else:
            status = "⭐ EXCELLENT"
        
        print(f"{i:2}. {result['specialization'][:30]:<30} | Score: {score:.1f}/10 | {status}")


def generate_report(results):
    """Generate SPECIALIZATION_COHERENCE_REPORT.md"""
    
    sorted_results = sorted(results, key=lambda x: x['coherence_score'])
    
    report = []
    report.append("# Specialization Coherence Report")
    report.append("")
    report.append("## Executive Summary")
    report.append("")
    report.append(f"**Total Specializations Analyzed**: {len(results)}")
    report.append(f"**Average Coherence Score**: {round(sum(r['coherence_score'] for r in results) / len(results), 2)}/10")
    
    # Count by quality tier
    excellent = sum(1 for r in results if r['coherence_score'] >= 9)
    good = sum(1 for r in results if 7 <= r['coherence_score'] < 9)
    acceptable = sum(1 for r in results if 5 <= r['coherence_score'] < 7)
    poor = sum(1 for r in results if r['coherence_score'] < 5)
    
    report.append("")
    report.append("### Quality Distribution")
    report.append("")
    report.append(f"- **⭐ Excellent (9-10)**: {excellent} specializations")
    report.append(f"- **🟢 Good (7-8)**: {good} specializations")
    report.append(f"- **🟡 Acceptable (5-6)**: {acceptable} specializations")
    report.append(f"- **⚠️ Poor (<5)**: {poor} specializations")
    
    # Top 5 with poor coherence
    poor_coherence = [r for r in sorted_results if r['coherence_score'] < 5][:5]
    
    report.append("")
    report.append("## Top 5 Specializations with Poor Coherence")
    report.append("")
    
    for i, spec in enumerate(poor_coherence, 1):
        report.append(f"### {i}. {spec['specialization']} ({spec['domain']})")
        report.append(f"- **Coherence Score**: {spec['coherence_score']}/10")
        report.append(f"- **Total Simulations**: {spec['total_sims']}")
        report.append(f"- **Related Simulations**: {spec['related_sims']}")
        report.append("")
    
    # Content gap analysis
    report.append("")
    report.append("## Content Gap Analysis")
    report.append("")
    report.append("### Missing Core Topics by Specialization")
    report.append("")
    
    # Identify gaps
    core_topics_by_domain = {
        'Marketing': ['Performance Marketing', 'Content Marketing', 'SEO & SEM', 'Email Marketing', 'Social Media Marketing'],
        'Development': ['Frontend Development', 'Backend Development', 'Full Stack Development', 'Mobile Development'],
        'Data': ['Data Analysis', 'Data Science', 'Business Intelligence', 'Data Engineering'],
        'Product': ['Product Management', 'Product Discovery', 'User Research', 'Product Strategy'],
        'Leadership': ['Leadership', 'Management', 'Strategy Consulting', 'Entrepreneurship'],
    }
    
    for domain, topics in core_topics_by_domain.items():
        report.append(f"### {domain} Domain")
        report.append("")
        found_topics = [t for t in topics if any(t.lower() in r['specialization'].lower() for r in results)]
        missing_topics = [t for t in topics if t not in found_topics]
        
        if found_topics:
            report.append(f"**Found**: {', '.join(found_topics)}")
        if missing_topics:
            report.append(f"**Missing**: {', '.join(missing_topics)}")
        report.append("")
    
    # Recommendations
    report.append("")
    report.append("## Recommendations")
    report.append("")
    report.append("### For Better Thematic Grouping")
    report.append("")
    report.append("1. **Add Progression Indicators**: Include 'beginner', 'intermediate', 'advanced' in simulation titles")
    report.append("2. **Standardize Naming**: Use consistent naming conventions across specializations")
    report.append("3. **Add Core Topic Keywords**: Ensure simulation titles/descriptions include specialization-relevant keywords")
    report.append("")
    report.append("### Suggested New Simulations")
    report.append("")
    
    # Suggest new simulations based on gaps
    suggested = [
        "A/B Testing Methodology",
        "Conversion Rate Optimization Fundamentals",
        "Landing Page Design Best Practices",
        "Multi-Channel Attribution Modeling",
        "Budget Allocation Strategies",
        "ROAS Optimization Techniques",
        "Prompt Engineering for Developers",
        "Prompt Engineering for Content Creators",
        "Advanced Data Visualization",
        "Machine Learning Fundamentals"
    ]
    
    for sim in suggested:
        report.append(f"- **{sim}**")
    
    report.append("")
    report.append("## Detailed Coherence Scores")
    report.append("")
    report.append("| Specialization | Domain | Score | Status |")
    report.append("|----------------|--------|-------|--------|")
    
    for result in sorted_results:
        score = result['coherence_score']
        if score < 5:
            status = "Poor"
        elif score < 7:
            status = "Acceptable"
        elif score < 9:
            status = "Good"
        else:
            status = "Excellent"
        
        report.append(f"| {result['specialization']} | {result['domain']} | {score}/10 | {status} |")
    
    report.append("")
    report.append("---")
    report.append("*Generated by Specialization Coherence Analysis Script*")
    
    return "\n".join(report)


def main():
    """Main function."""
    print("\nStarting Specialization Coherence Analysis...")
    print("="*80)
    
    # Analyze coherence
    results = analyze_specialization_coherence()
    
    # Print detailed analysis
    print_detailed_analysis(results)
    
    # Generate report
    report = generate_report(results)
    
    # Save report
    report_path = "SPECIALIZATION_COHERENCE_REPORT.md"
    with open(report_path, 'w', encoding='utf-8') as f:
        f.write(report)
    
    print(f"\n{'='*80}")
    print(f"✅ Report saved to: {report_path}")
    print(f"{'='*80}")


if __name__ == "__main__":
    main()