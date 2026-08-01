#!/usr/bin/env python3
"""
E-USAM Course Content Quality Audit Script
Scans all seed files for placeholder and incomplete content
"""

import os
import re
import json
from pathlib import Path
from collections import defaultdict

# Placeholder patterns to detect
PLACEHOLDER_PATTERNS = [
    r"Detailed explanation\.\.\.",
    r"Practical example\.\.\.",
    r"Why is this important\.\.\.",
    r"Real-world application\.\.\.",
    r"Exercise:\s*\.\.\.",
    r"TODO",
    r"Coming soon",
    r"Lorem ipsum",
    r"Sample text",
    r"Placeholder",
    r"Add content here",
    r"TBD",
    r"To be determined",
    r"Fill in later",
    r"Example content",
    r"Sample content",
    r"\[placeholder\]",
    r"\[TODO\]",
    r"Replace this",
    r"Generic explanation",
]

# Compile patterns
PATTERN_REGEX = re.compile("|".join(PLACEHOLDER_PATTERNS), re.IGNORECASE)

def extract_course_info(file_path):
    """Extract course title and slug from seed file"""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()

        # Extract course title
        title_match = re.search(r'title\s*=\s*["\']([^"\']+)["\']', content)
        slug_match = re.search(r'slug\s*=\s*["\']([^"\']+)["\']', content)

        title = title_match.group(1) if title_match else "Unknown"
        slug = slug_match.group(1) if slug_match else "unknown"

        return title, slug, content
    except Exception as e:
        return "Error", "error", ""

def extract_cards(content):
    """Extract all card definitions from the file"""
    cards = []

    # Pattern to find Card( blocks
    card_pattern = r'Card\((.*?)\)(?=\s*,|\s*\])'

    matches = re.finditer(card_pattern, content, re.DOTALL)

    for match in matches:
        card_text = match.group(1)
        cards.append(card_text)

    return cards

def check_card_for_placeholders(card_text):
    """Check if a card contains placeholder content"""
    issues = []

    # Check for placeholder patterns
    for match in PATTERN_REGEX.finditer(card_text):
        issues.append({
            'type': 'placeholder_text',
            'text': match.group(0),
            'context': card_text[max(0, match.start()-50):min(len(card_text), match.end()+50)]
        })

    # Check for very short content (likely incomplete)
    content_match = re.search(r'content\s*=\s*["\']([^"\']{0,30})["\']', card_text)
    if content_match and len(content_match.group(1).strip()) < 10:
        issues.append({
            'type': 'too_short',
            'text': content_match.group(1),
            'context': 'Content is suspiciously short'
        })

    # Check for empty details fields
    if re.search(r'details\s*=\s*\{\s*\}', card_text):
        issues.append({
            'type': 'empty_details',
            'text': 'Empty details object',
            'context': 'Details field is empty'
        })

    # Extract card type and title for reporting
    card_type_match = re.search(r'card_type\s*=\s*["\']([^"\']+)["\']', card_text)
    title_match = re.search(r'title\s*=\s*["\']([^"\']{0,100})["\']', card_text)

    card_type = card_type_match.group(1) if card_type_match else "unknown"
    title = title_match.group(1) if title_match else "No title"

    return card_type, title, issues

def audit_seed_file(file_path):
    """Audit a single seed file"""
    course_title, course_slug, content = extract_course_info(file_path)

    if not content:
        return None

    cards = extract_cards(content)

    results = {
        'file': os.path.basename(file_path),
        'course_title': course_title,
        'course_slug': course_slug,
        'total_cards': len(cards),
        'problematic_cards': [],
        'placeholder_count': 0,
        'quality_score': 100,
    }

    for card_text in cards:
        card_type, title, issues = check_card_for_placeholders(card_text)

        if issues:
            results['problematic_cards'].append({
                'card_type': card_type,
                'title': title,
                'issues': issues
            })
            results['placeholder_count'] += len(issues)

    # Calculate quality score (0-100)
    if results['total_cards'] > 0:
        problem_ratio = len(results['problematic_cards']) / results['total_cards']
        results['quality_score'] = max(0, int(100 - (problem_ratio * 100)))

    return results

def main():
    """Main audit process"""
    print("E-USAM Course Content Quality Audit")
    print("=" * 80)

    # Find all seed files
    seed_dir = Path(__file__).parent / "api" / "courses" / "management" / "commands"
    seed_files = list(seed_dir.glob("seed*.py"))

    print(f"\nFound {len(seed_files)} seed files to audit\n")

    all_results = []
    total_cards = 0
    total_placeholder_cards = 0

    for seed_file in sorted(seed_files):
        print(f"Auditing: {seed_file.name}...", end=" ")
        result = audit_seed_file(seed_file)

        if result:
            all_results.append(result)
            total_cards += result['total_cards']
            total_placeholder_cards += len(result['problematic_cards'])

            status = "[OK]" if result['quality_score'] >= 90 else "[WARN]" if result['quality_score'] >= 70 else "[FAIL]"
            print(f"{status} Score: {result['quality_score']}% ({result['total_cards']} cards, {len(result['problematic_cards'])} issues)")
        else:
            print("[SKIP] (no content)")

    # Generate report
    print("\n" + "=" * 80)
    print("AUDIT SUMMARY")
    print("=" * 80)
    print(f"Total Courses Audited: {len(all_results)}")
    print(f"Total Cards: {total_cards}")
    print(f"Cards with Issues: {total_placeholder_cards}")

    if total_cards > 0:
        quality_percentage = ((total_cards - total_placeholder_cards) / total_cards) * 100
        print(f"Overall Quality: {quality_percentage:.1f}%")

    # Sort by quality score (worst first)
    all_results.sort(key=lambda x: x['quality_score'])

    print("\nCOURSES NEEDING ATTENTION (sorted by priority):")
    print("-" * 80)

    for i, result in enumerate(all_results[:20], 1):  # Show top 20 worst
        if result['quality_score'] < 100:
            print(f"\n{i}. {result['course_title']} ({result['course_slug']})")
            print(f"   File: {result['file']}")
            print(f"   Quality Score: {result['quality_score']}%")
            print(f"   Cards: {result['total_cards']} | Issues: {len(result['problematic_cards'])}")

            if result['problematic_cards'][:3]:  # Show first 3 problem cards
                print(f"   Sample Issues:")
                for card in result['problematic_cards'][:3]:
                    print(f"     - [{card['card_type']}] {card['title'][:60]}")
                    if card['issues']:
                        print(f"       Issue: {card['issues'][0]['type']}")

    # Save detailed JSON report
    report_path = Path(__file__).parent / "CONTENT_AUDIT_RESULTS.json"
    with open(report_path, 'w', encoding='utf-8') as f:
        json.dump(all_results, f, indent=2, ensure_ascii=False)

    print(f"\nDetailed report saved to: {report_path}")
    print("\nAudit complete!")

if __name__ == "__main__":
    main()
