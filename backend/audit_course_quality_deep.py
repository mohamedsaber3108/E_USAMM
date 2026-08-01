#!/usr/bin/env python3
"""
E-USAM Deep Course Content Quality Audit
Analyzes actual card content quality in seed files
"""

import os
import re
import json
import ast
from pathlib import Path
from collections import defaultdict

def safe_parse_file(file_path):
    """Parse Python file and extract COURSE and CARDS"""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()

        # Parse as AST
        tree = ast.parse(content)

        course_data = None
        cards_data = []

        for node in ast.walk(tree):
            if isinstance(node, ast.Assign):
                for target in node.targets:
                    if isinstance(target, ast.Name):
                        if target.id == 'COURSE':
                            course_data = ast.literal_eval(node.value)
                        elif target.id == 'CARDS':
                            cards_data = ast.literal_eval(node.value)

        return course_data, cards_data
    except Exception as e:
        return None, []

def analyze_card_quality(card, course_slug):
    """Deep analysis of card content quality"""
    issues = []
    warnings = []

    card_type = card.get('card_type', 'unknown')
    card_id = card.get('card_id', 'unknown')
    title = card.get('title', 'No title')
    content = card.get('content', '')
    details = card.get('details', {})

    # Check content length
    if len(content) < 20:
        issues.append('Content too short (< 20 chars)')
    elif len(content) < 50:
        warnings.append('Content is brief (< 50 chars)')

    # Check details based on card type
    if card_type == 'knowledge':
        required_fields = ['explanation', 'example', 'whyItMatters']
        for field in required_fields:
            if field not in details:
                issues.append(f'Missing knowledge field: {field}')
            elif isinstance(details.get(field), str) and len(details[field]) < 30:
                issues.append(f'{field} too short (< 30 chars)')

    elif card_type == 'quiz':
        required_fields = ['options', 'correctAnswer', 'explanation']
        for field in required_fields:
            if field not in details:
                issues.append(f'Missing quiz field: {field}')

        if 'options' in details:
            opts = details['options']
            if not isinstance(opts, list) or len(opts) < 2:
                issues.append('Quiz needs at least 2 options')
            elif len(opts) < 4:
                warnings.append('Quiz has fewer than 4 options')

    elif card_type == 'action':
        required_fields = ['timeLimit', 'expectedOutput', 'instructorTip']
        for field in required_fields:
            if field not in details:
                issues.append(f'Missing action field: {field}')
            elif isinstance(details.get(field), str) and len(details[field]) < 20:
                warnings.append(f'{field} is brief')

    elif card_type == 'discussion':
        required_fields = ['discussionGoal', 'followUp']
        for field in required_fields:
            if field not in details:
                issues.append(f'Missing discussion field: {field}')

    elif card_type == 'power':
        required_fields = ['usageRule', 'learningEffect']
        for field in required_fields:
            if field not in details:
                issues.append(f'Missing power field: {field}')

    # Check for empty details
    if not details or details == {}:
        issues.append('Details object is empty')

    # Check title quality
    if not title or title == 'No title':
        issues.append('Missing title')
    elif len(title) < 5:
        warnings.append('Title very short')

    # Calculate card quality score (0-100)
    score = 100
    score -= len(issues) * 15  # Each issue -15 points
    score -= len(warnings) * 5  # Each warning -5 points
    score = max(0, min(100, score))

    return {
        'card_type': card_type,
        'card_id': card_id,
        'title': title,
        'content_length': len(content),
        'details_keys': list(details.keys()) if details else [],
        'issues': issues,
        'warnings': warnings,
        'quality_score': score,
    }

def audit_seed_file(file_path):
    """Deep audit of a single seed file"""
    course_data, cards_data = safe_parse_file(file_path)

    if not course_data:
        return None

    results = {
        'file': os.path.basename(file_path),
        'course_title': course_data.get('title', 'Unknown'),
        'course_slug': course_data.get('slug', 'unknown'),
        'course_description_length': len(course_data.get('description', '')),
        'total_cards': len(cards_data),
        'card_breakdown': defaultdict(int),
        'card_analyses': [],
        'issues_count': 0,
        'warnings_count': 0,
        'quality_score': 100,
    }

    for card in cards_data:
        analysis = analyze_card_quality(card, results['course_slug'])
        results['card_analyses'].append(analysis)
        results['card_breakdown'][card.get('card_type', 'unknown')] += 1
        results['issues_count'] += len(analysis['issues'])
        results['warnings_count'] += len(analysis['warnings'])

    # Calculate overall quality score
    if results['total_cards'] > 0:
        avg_card_score = sum(c['quality_score'] for c in results['card_analyses']) / results['total_cards']
        results['quality_score'] = int(avg_card_score)

    # Check course metadata quality
    if results['course_description_length'] < 50:
        results['issues_count'] += 1
        results['quality_score'] -= 10

    if not course_data.get('learning_outcomes'):
        results['warnings_count'] += 1
        results['quality_score'] -= 5

    return results

def generate_report(all_results):
    """Generate comprehensive markdown report"""
    total_cards = sum(r['total_cards'] for r in all_results)
    total_issues = sum(r['issues_count'] for r in all_results)
    total_warnings = sum(r['warnings_count'] for r in all_results)

    # Calculate overall quality
    avg_quality = sum(r['quality_score'] for r in all_results) / len(all_results) if all_results else 0

    report = []
    report.append("# E-USAM Course Content Quality Audit Report")
    report.append(f"\n**Audit Date:** 2026-08-01")
    report.append(f"\n## Executive Summary\n")
    report.append(f"- **Total Courses Audited:** {len(all_results)}")
    report.append(f"- **Total Cards:** {total_cards}")
    report.append(f"- **Critical Issues:** {total_issues}")
    report.append(f"- **Warnings:** {total_warnings}")
    report.append(f"- **Overall Quality Score:** {avg_quality:.1f}%\n")

    if avg_quality >= 90:
        status = "EXCELLENT - Platform ready for production"
    elif avg_quality >= 80:
        status = "GOOD - Minor improvements recommended"
    elif avg_quality >= 70:
        status = "FAIR - Multiple courses need attention"
    else:
        status = "NEEDS WORK - Significant content gaps found"

    report.append(f"**Status:** {status}\n")

    # Course breakdown by quality
    report.append("\n## Courses by Quality Score\n")

    excellent = [r for r in all_results if r['quality_score'] >= 95]
    good = [r for r in all_results if 85 <= r['quality_score'] < 95]
    needs_improvement = [r for r in all_results if 70 <= r['quality_score'] < 85]
    critical = [r for r in all_results if r['quality_score'] < 70]

    report.append(f"- **Excellent (95-100%):** {len(excellent)} courses")
    report.append(f"- **Good (85-94%):** {len(good)} courses")
    report.append(f"- **Needs Improvement (70-84%):** {len(needs_improvement)} courses")
    report.append(f"- **Critical (<70%):** {len(critical)} courses\n")

    # Detailed course analysis
    if critical:
        report.append("\n## CRITICAL: Courses Needing Immediate Attention\n")
        for r in sorted(critical, key=lambda x: x['quality_score']):
            report.append(f"\n### {r['course_title']} - {r['quality_score']}%")
            report.append(f"- **File:** `{r['file']}`")
            report.append(f"- **Slug:** `{r['course_slug']}`")
            report.append(f"- **Cards:** {r['total_cards']}")
            report.append(f"- **Issues:** {r['issues_count']}")
            report.append(f"- **Warnings:** {r['warnings_count']}")

            # Show problematic cards
            problem_cards = [c for c in r['card_analyses'] if c['issues']]
            if problem_cards:
                report.append(f"\n**Problematic Cards:**")
                for card in problem_cards[:5]:
                    report.append(f"\n- **[{card['card_type']}] {card['card_id']}:** {card['title']}")
                    for issue in card['issues']:
                        report.append(f"  - {issue}")

    if needs_improvement:
        report.append("\n## Courses Needing Improvement\n")
        for r in sorted(needs_improvement, key=lambda x: x['quality_score']):
            report.append(f"\n- **{r['course_title']}** ({r['quality_score']}%) - {r['total_cards']} cards, {r['issues_count']} issues")

    # Card type statistics
    report.append("\n## Card Type Distribution\n")
    all_card_types = defaultdict(int)
    for r in all_results:
        for card_type, count in r['card_breakdown'].items():
            all_card_types[card_type] += count

    report.append("| Card Type | Count | Percentage |")
    report.append("|-----------|-------|------------|")
    for card_type, count in sorted(all_card_types.items(), key=lambda x: x[1], reverse=True):
        pct = (count / total_cards * 100) if total_cards > 0 else 0
        report.append(f"| {card_type.title()} | {count} | {pct:.1f}% |")

    # Action Plan
    report.append("\n## Recommended Action Plan\n")

    if critical:
        report.append("\n### PRIORITY 1: Fix Critical Courses")
        report.append("These courses have major structural issues:\n")
        for r in critical[:10]:
            report.append(f"1. **{r['course_title']}** - Fix {r['issues_count']} issues")

    if needs_improvement:
        report.append("\n### PRIORITY 2: Improve Moderate Courses")
        report.append(f"Review and enhance {len(needs_improvement)} courses with scores 70-84%\n")

    report.append("\n### PRIORITY 3: Quality Assurance")
    report.append("- Review all card content for typos and clarity")
    report.append("- Ensure all Arabic translations are complete")
    report.append("- Add preview cards (first 1-2 cards) for each course")
    report.append("- Verify all external links and resources")

    # Timeline estimate
    report.append("\n## Estimated Timeline\n")

    hours_per_critical = 3
    hours_per_improvement = 1
    hours_qa = len(all_results) * 0.5

    total_hours = (len(critical) * hours_per_critical +
                   len(needs_improvement) * hours_per_improvement +
                   hours_qa)

    report.append(f"- **Critical fixes:** {len(critical)} courses × {hours_per_critical}h = {len(critical) * hours_per_critical}h")
    report.append(f"- **Improvements:** {len(needs_improvement)} courses × {hours_per_improvement}h = {len(needs_improvement) * hours_per_improvement}h")
    report.append(f"- **QA review:** {len(all_results)} courses × 0.5h = {hours_qa}h")
    report.append(f"- **TOTAL ESTIMATED TIME:** {total_hours:.0f} hours ({total_hours/8:.1f} days)")

    if total_hours < 8:
        report.append("\n**Timeline: 1 working day**")
    elif total_hours < 40:
        report.append(f"\n**Timeline: 1 working week**")
    else:
        report.append(f"\n**Timeline: {total_hours/40:.1f} working weeks**")

    report.append("\n---\n*Generated by E-USAM Content Audit Tool*")

    return "\n".join(report)

def main():
    """Main audit process"""
    print("=" * 80)
    print("E-USAM DEEP COURSE CONTENT QUALITY AUDIT")
    print("=" * 80)

    # Find all seed files
    seed_dir = Path(__file__).parent / "api" / "courses" / "management" / "commands"
    seed_files = sorted(seed_dir.glob("seed*.py"))

    print(f"\nScanning {len(seed_files)} seed files...\n")

    all_results = []

    for seed_file in seed_files:
        print(f"Analyzing: {seed_file.name}...", end=" ")
        result = audit_seed_file(seed_file)

        if result:
            all_results.append(result)
            score = result['quality_score']

            if score >= 95:
                status = "[EXCELLENT]"
            elif score >= 85:
                status = "[GOOD]    "
            elif score >= 70:
                status = "[WARNING] "
            else:
                status = "[CRITICAL]"

            print(f"{status} {score}% ({result['total_cards']} cards, {result['issues_count']} issues)")
        else:
            print("[SKIP] Could not parse")

    # Generate reports
    print("\n" + "=" * 80)
    print("GENERATING REPORTS")
    print("=" * 80)

    # Save detailed JSON
    json_path = Path(__file__).parent / "AUDIT_DETAILED_RESULTS.json"
    with open(json_path, 'w', encoding='utf-8') as f:
        json.dump(all_results, f, indent=2, ensure_ascii=False)
    print(f"\nDetailed JSON: {json_path}")

    # Generate and save markdown report
    markdown_report = generate_report(all_results)
    md_path = Path(__file__).parent / "CONTENT_QUALITY_AUDIT.md"
    with open(md_path, 'w', encoding='utf-8') as f:
        f.write(markdown_report)
    print(f"Markdown Report: {md_path}")

    # Print summary
    avg_quality = sum(r['quality_score'] for r in all_results) / len(all_results) if all_results else 0
    total_cards = sum(r['total_cards'] for r in all_results)
    total_issues = sum(r['issues_count'] for r in all_results)

    print("\n" + "=" * 80)
    print("AUDIT COMPLETE")
    print("=" * 80)
    print(f"Overall Quality: {avg_quality:.1f}%")
    print(f"Total Cards: {total_cards}")
    print(f"Total Issues: {total_issues}")
    print(f"\nSee {md_path.name} for full report")
    print("=" * 80)

if __name__ == "__main__":
    main()
