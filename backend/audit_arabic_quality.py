#!/usr/bin/env python
"""
Arabic Content Quality Audit Script
Reviews and analyzes Arabic content coverage and quality across the platform.
"""

import os
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.base')
django.setup()

from api.simulations.models import SimulationTemplate, DomainSpecialization, CareerJourney
from django.db.models import Q


def audit_arabic_coverage():
    """Audit Arabic content coverage statistics."""
    print("\n" + "="*70)
    print("🌍 ARABIC CONTENT COVERAGE AUDIT")
    print("="*70)
    
    # Simulations
    total_sims = SimulationTemplate.objects.filter(is_active=True).count()
    sims_with_arabic = SimulationTemplate.objects.filter(
        is_active=True,
        title_ar__isnull=False
    ).exclude(title_ar='').count()
    
    print(f"\n📊 SIMULATIONS:")
    print(f"   Total Active: {total_sims}")
    print(f"   With Arabic: {sims_with_arabic}/{total_sims} ({sims_with_arabic/total_sims*100:.1f}%)")
    
    # Specializations
    total_specs = DomainSpecialization.objects.count()
    specs_with_arabic = DomainSpecialization.objects.exclude(name_ar='').count()
    
    print(f"\n📊 DOMAIN SPECIALIZATIONS:")
    print(f"   Total: {total_specs}")
    print(f"   With Arabic: {specs_with_arabic}/{total_specs} ({specs_with_arabic/total_specs*100:.1f}%)")
    
    # Career Journeys
    total_journeys = CareerJourney.objects.count()
    journeys_with_arabic = CareerJourney.objects.exclude(title_ar='').count()
    
    print(f"\n📊 CAREER JOURNEYS:")
    print(f"   Total: {total_journeys}")
    print(f"   With Arabic: {journeys_with_arabic}/{total_journeys} ({journeys_with_arabic/total_journeys*100:.1f}%)")
    
    return {
        'total_sims': total_sims,
        'sims_with_arabic': sims_with_arabic,
        'total_specs': total_specs,
        'specs_with_arabic': specs_with_arabic,
        'total_journeys': total_journeys,
        'journeys_with_arabic': journeys_with_arabic,
    }


def sample_arabic_content():
    """Display sample Arabic content for review."""
    print("\n" + "="*70)
    print("📋 SAMPLE ARABIC CONTENT (Simulations)")
    print("="*70)
    
    for sim in SimulationTemplate.objects.filter(is_active=True, title_ar__isnull=False).exclude(title_ar='')[:10]:
        print(f"\n{'─'*70}")
        print(f"ID: {sim.id} | Slug: {sim.slug}")
        print(f"English Title: {sim.title}")
        print(f"Arabic Title: {sim.title_ar}")
        if sim.description_ar:
            print(f"Arabic Description: {sim.description_ar[:150]}...")
        else:
            print("Arabic Description: [MISSING]")


def review_priority_simulations():
    """Review simulations in priority domains for Arabic quality."""
    print("\n" + "="*70)
    print("🔍 SIMULATIONS NEEDING ARABIC REVIEW (Priority Domains)")
    print("="*70)
    
    # Top 10 most popular domains
    priority_domains = ['marketing', 'programming', 'business', 'ai-ml', 'data']
    
    results = []
    
    for domain_slug in priority_domains:
        sims = SimulationTemplate.objects.filter(
            domain__slug=domain_slug,
            is_active=True
        )[:3]
        
        for sim in sims:
            print(f"\n{'─'*70}")
            print(f"ID: {sim.id} | Slug: {sim.slug}")
            print(f"Domain: {sim.domain.name if sim.domain else 'N/A'}")
            print(f"English: {sim.title}")
            print(f"Arabic: {sim.title_ar if sim.title_ar else '[MISSING]'}")
            
            # Check description
            if sim.description_ar:
                desc_preview = sim.description_ar[:200]
                print(f"Arabic Description: {desc_preview}...")
            else:
                print("Arabic Description: [MISSING]")
            
            # Quality assessment
            quality = assess_arabic_quality(sim)
            print(f"Quality Assessment: {quality}")
            
            results.append({
                'id': sim.id,
                'title': sim.title,
                'title_ar': sim.title_ar or '',
                'description_ar': sim.description_ar or '',
                'domain': sim.domain.name if sim.domain else 'N/A',
                'quality': quality,
            })
    
    return results


def assess_arabic_quality(sim):
    """Assess Arabic quality for a simulation."""
    title_ar = sim.title_ar or ''
    desc_ar = sim.description_ar or ''
    
    # Check for missing content
    if not title_ar and not desc_ar:
        return "MISSING"
    if not title_ar:
        return "PARTIAL (Missing title)"
    if not desc_ar:
        return "PARTIAL (Missing description)"
    
    # Check for machine translation signs
    machine_translation_indicators = [
        # English words transliterated poorly
        'تيم', 'تيمز', 'جوجل', 'فيسبوك', 'يوتيوب',  # Poor transliterations
        # Word-for-word translation patterns
        'يجب أن', 'يمكنك أن',  # Overuse of "should/can"
        # Passive voice overuse
        'تم',  # Passive construction
    ]
    
    issues = []
    for indicator in machine_translation_indicators:
        if indicator in title_ar or indicator in desc_ar:
            issues.append(indicator)
    
    if issues:
        return f"MACHINE-TRANSLATED (flags: {', '.join(issues)})"
    
    # Check for professional tone
    if len(title_ar) < 10 or len(desc_ar) < 50:
        return "INCOMPLETE"
    
    return "NATIVE/ACCEPTABLE"


def generate_quality_report(coverage_stats, simulation_results):
    """Generate the Arabic Quality Report."""
    print("\n" + "="*70)
    print("📝 GENERATING ARABIC QUALITY REPORT")
    print("="*70)
    
    report = []
    report.append("# Arabic Content Quality Report")
    report.append("")
    report.append(f"**Generated:** {__import__('datetime').datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    report.append("")
    
    # Coverage Statistics
    report.append("## 📊 Coverage Statistics")
    report.append("")
    report.append("### Simulations")
    report.append(f"- **Total Active Simulations:** {coverage_stats['total_sims']}")
    report.append(f"- **With Arabic Title:** {coverage_stats['sims_with_arabic']}")
    report.append(f"- **Coverage Rate:** {coverage_stats['sims_with_arabic']/coverage_stats['total_sims']*100:.1f}%")
    report.append("")
    
    report.append("### Domain Specializations")
    report.append(f"- **Total Specializations:** {coverage_stats['total_specs']}")
    report.append(f"- **With Arabic:** {coverage_stats['specs_with_arabic']}")
    report.append(f"- **Coverage Rate:** {coverage_stats['specs_with_arabic']/coverage_stats['total_specs']*100:.1f}%")
    report.append("")
    
    report.append("### Career Journeys")
    report.append(f"- **Total Journeys:** {coverage_stats['total_journeys']}")
    report.append(f"- **With Arabic Title:** {coverage_stats['journeys_with_arabic']}")
    report.append(f"- **Coverage Rate:** {coverage_stats['journeys_with_arabic']/coverage_stats['total_journeys']*100:.1f}%")
    report.append("")
    
    # Quality Assessment Summary
    report.append("## 🎯 Quality Assessment Summary")
    report.append("")
    
    quality_counts = {}
    for sim in simulation_results:
        quality = sim['quality']
        quality_counts[quality] = quality_counts.get(quality, 0) + 1
    
    for quality, count in sorted(quality_counts.items(), key=lambda x: -x[1]):
        report.append(f"- **{quality}:** {count} simulations")
    report.append("")
    
    # Top 20 Simulations Needing Improvement
    report.append("## 🚨 Top 20 Simulations Needing Arabic Improvement")
    report.append("")
    report.append("| ID | Title | Domain | Quality | Notes |")
    report.append("|----|-------|--------|---------|-------|")
    
    # Sort by quality priority
    quality_priority = {
        'MISSING': 1,
        'PARTIAL (Missing title)': 2,
        'PARTIAL (Missing description)': 2,
        'MACHINE-TRANSLATED': 3,
        'INCOMPLETE': 4,
        'NATIVE/ACCEPTABLE': 5,
    }
    
    sorted_results = sorted(simulation_results, key=lambda x: quality_priority.get(x['quality'], 0))
    
    for sim in sorted_results[:20]:
        notes = get_quality_notes(sim['quality'], sim['title_ar'], sim['description_ar'])
        report.append(f"| {sim['id']} | {sim['title']} | {sim['domain']} | {sim['quality']} | {notes} |")
    report.append("")
    
    # Recommendations
    report.append("## 💡 Recommendations")
    report.append("")
    report.append("### Immediate Actions")
    report.append("")
    report.append("1. **Fill Missing Arabic Content**")
    report.append("   - Priority: Simulations with 'MISSING' quality")
    report.append("   - Action: Add Arabic translations for title and description")
    report.append("")
    report.append("2. **Review Machine-Translated Content**")
    report.append("   - Priority: Simulations flagged as 'MACHINE-TRANSLATED'")
    report.append("   - Action: Have native Arabic speakers review and improve")
    report.append("")
    report.append("3. **Complete Partial Content**")
    report.append("   - Priority: Simulations with 'PARTIAL' quality")
    report.append("   - Action: Fill in missing Arabic fields")
    report.append("")
    
    report.append("### Long-term Strategy")
    report.append("")
    report.append("1. **Establish Arabic Style Guide**")
    report.append("   - Define technical term handling (keep English or use Arabic)")
    report.append("   - Set formality level standards")
    report.append("   - Create approved terminology glossary")
    report.append("")
    report.append("2. **Professional Translation Process**")
    report.append("   - Use native Arabic speakers for translations")
    report.append("   - Implement quality review process")
    report.append("   - Consider professional translation services for bulk content")
    report.append("")
    report.append("3. **Content Audit Schedule**")
    report.append("   - Quarterly Arabic content reviews")
    report.append("   - Annual comprehensive quality assessment")
    report.append("")
    
    # Quality Criteria Reference
    report.append("## ✅ Arabic Quality Criteria")
    report.append("")
    report.append("### ❌ Machine Translation Signs")
    report.append("")
    report.append("- Word-for-word translation")
    report.append("- Unnatural phrasing")
    report.append("- English terminology transliterated poorly")
    report.append("- Passive voice overuse")
    report.append("- No cultural adaptation")
    report.append("")
    
    report.append("### ✅ Native Arabic")
    report.append("")
    report.append("- Natural sentence flow")
    report.append("- Appropriate formality level")
    report.append("- Technical terms handled correctly")
    report.append("- Cultural context considered")
    report.append("- Active, engaging language")
    report.append("")
    
    # Sample Content
    report.append("## 📋 Sample Arabic Content")
    report.append("")
    report.append("### Good Examples (Native Arabic)")
    report.append("")
    
    native_examples = [s for s in simulation_results if s['quality'] == 'NATIVE/ACCEPTABLE'][:3]
    for sim in native_examples:
        report.append(f"#### {sim['title']}")
        report.append(f"- **English:** {sim['title']}")
        report.append(f"- **Arabic:** {sim['title_ar']}")
        if sim['description_ar']:
            report.append(f"- **Description:** {sim['description_ar'][:200]}...")
        report.append("")
    
    report.append("### Needs Improvement")
    report.append("")
    
    problem_examples = [s for s in simulation_results if s['quality'] in ['MISSING', 'MACHINE-TRANSLATED', 'INCOMPLETE']][:3]
    for sim in problem_examples:
        report.append(f"#### {sim['title']} ({sim['quality']})")
        report.append(f"- **English:** {sim['title']}")
        report.append(f"- **Arabic:** {sim['title_ar'] or '[MISSING]'}")
        report.append("")
    
    # Write report to file
    report_content = "\n".join(report)
    
    with open("ARABIC_QUALITY_REPORT.md", "w", encoding="utf-8") as f:
        f.write(report_content)
    
    print(f"\n✅ Report saved to: ARABIC_QUALITY_REPORT.md")
    
    return report_content


def get_quality_notes(quality, title_ar, desc_ar):
    """Get notes for quality assessment."""
    notes = []
    if quality == "MISSING":
        notes.append("No Arabic content")
    elif quality == "PARTIAL (Missing title)":
        notes.append("Missing Arabic title")
    elif quality == "PARTIAL (Missing description)":
        notes.append("Missing Arabic description")
    elif quality == "MACHINE-TRANSLATED":
        notes.append("Needs native review")
    elif quality == "INCOMPLETE":
        notes.append("Content too short")
    else:
        notes.append("Looks good")
    return "; ".join(notes)


if __name__ == "__main__":
    # Run audit
    coverage_stats = audit_arabic_coverage()
    sample_arabic_content()
    simulation_results = review_priority_simulations()
    
    # Generate report
    report = generate_quality_report(coverage_stats, simulation_results)
    
    print("\n" + "="*70)
    print("✅ Arabic Quality Audit Complete!")
    print("="*70)