#!/usr/bin/env python
"""
Course Content Quality Audit Script
Analyzes all courses for completeness and quality issues.
Generates CSV report with quality scores and recommendations.
"""

import os
import sys
import django
import csv
from datetime import datetime

# Setup Django
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from api.courses.models import Course, Card


def calculate_quality_score(course):
    """Calculate quality score (0-100) based on multiple factors"""
    score = 0
    issues = []

    # 1. Title (10 points)
    if course.title and course.title.strip():
        score += 5
    else:
        issues.append("Missing title")

    if course.title_ar and course.title_ar.strip():
        score += 5
    else:
        issues.append("Missing Arabic title")

    # 2. Description (10 points)
    if course.description and len(course.description) >= 100:
        score += 5
    elif course.description:
        score += 3
        issues.append("Description too short (<100 chars)")
    else:
        issues.append("Missing description")

    if course.description_ar and len(course.description_ar) >= 100:
        score += 5
    elif course.description_ar:
        score += 3
        issues.append("Arabic description too short")
    else:
        issues.append("Missing Arabic description")

    # 3. Thumbnail (10 points)
    if course.thumbnail:
        score += 10
    else:
        issues.append("Missing thumbnail")

    # 4. Card Count (20 points)
    card_count = course.cards.filter(is_active=True).count()
    if card_count >= 20:
        score += 20
    elif card_count >= 10:
        score += 15
        issues.append(f"Low card count ({card_count} cards, recommended: 20+)")
    elif card_count >= 5:
        score += 10
        issues.append(f"Very low card count ({card_count} cards)")
    else:
        issues.append(f"Critical: Only {card_count} cards (minimum: 5)")

    # 5. Card Quality (30 points)
    cards = course.cards.filter(is_active=True)
    if cards.exists():
        # Check bilingual card content
        cards_with_ar_title = cards.exclude(title_ar__isnull=True).exclude(title_ar='').count()
        cards_with_ar_content = cards.exclude(content_ar__isnull=True).exclude(content_ar='').count()

        ar_title_ratio = cards_with_ar_title / card_count if card_count > 0 else 0
        ar_content_ratio = cards_with_ar_content / card_count if card_count > 0 else 0

        if ar_title_ratio >= 0.9:
            score += 10
        elif ar_title_ratio >= 0.5:
            score += 5
            issues.append(f"Incomplete Arabic card titles ({int(ar_title_ratio*100)}%)")
        else:
            issues.append(f"Most cards missing Arabic titles ({int(ar_title_ratio*100)}%)")

        if ar_content_ratio >= 0.9:
            score += 10
        elif ar_content_ratio >= 0.5:
            score += 5
            issues.append(f"Incomplete Arabic card content ({int(ar_content_ratio*100)}%)")
        else:
            issues.append(f"Most cards missing Arabic content ({int(ar_content_ratio*100)}%)")

        # Card type diversity (10 points)
        card_types = set(cards.values_list('card_type', flat=True))
        if len(card_types) >= 3:
            score += 10
        elif len(card_types) >= 2:
            score += 5
            issues.append("Limited card type diversity")
        else:
            issues.append("Only one card type used")
    else:
        issues.append("No active cards")

    # 6. Metadata (10 points)
    if course.learning_outcomes or course.what_you_learn:
        score += 5
    else:
        issues.append("Missing learning outcomes")

    if course.duration_hours > 0:
        score += 3
    else:
        issues.append("Duration not set")

    if course.category:
        score += 2
    else:
        issues.append("No category assigned")

    # 7. Publishing (10 points)
    if course.status == 'published':
        score += 5
    else:
        issues.append(f"Status: {course.status} (not published)")

    if course.published_at:
        score += 5
    else:
        issues.append("Published date not set")

    return min(score, 100), issues


def audit_courses():
    """Run quality audit on all courses"""
    courses = Course.objects.all().prefetch_related('cards')

    results = []
    stats = {
        'total': 0,
        'excellent': 0,  # 90-100
        'good': 0,       # 70-89
        'fair': 0,       # 50-69
        'poor': 0,       # <50
        'missing_thumbnail': 0,
        'missing_ar_title': 0,
        'missing_ar_desc': 0,
        'low_cards': 0,  # <10
    }

    for course in courses:
        stats['total'] += 1

        score, issues = calculate_quality_score(course)

        # Update stats
        if score >= 90:
            stats['excellent'] += 1
        elif score >= 70:
            stats['good'] += 1
        elif score >= 50:
            stats['fair'] += 1
        else:
            stats['poor'] += 1

        if not course.thumbnail:
            stats['missing_thumbnail'] += 1
        if not course.title_ar:
            stats['missing_ar_title'] += 1
        if not course.description_ar:
            stats['missing_ar_desc'] += 1

        card_count = course.cards.filter(is_active=True).count()
        if card_count < 10:
            stats['low_cards'] += 1

        results.append({
            'id': course.id,
            'title': course.title,
            'status': course.status,
            'score': score,
            'card_count': card_count,
            'has_thumbnail': 'Yes' if course.thumbnail else 'No',
            'has_ar_title': 'Yes' if course.title_ar else 'No',
            'has_ar_desc': 'Yes' if course.description_ar else 'No',
            'issues_count': len(issues),
            'issues': ' | '.join(issues) if issues else 'None',
        })

    # Sort by score (lowest first - needs attention)
    results.sort(key=lambda x: x['score'])

    return results, stats


def generate_report(results, stats):
    """Generate CSV report"""
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    report_path = f'course_quality_report_{timestamp}.csv'

    with open(report_path, 'w', newline='', encoding='utf-8') as csvfile:
        fieldnames = ['id', 'title', 'status', 'score', 'card_count',
                      'has_thumbnail', 'has_ar_title', 'has_ar_desc',
                      'issues_count', 'issues']
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)

        writer.writeheader()
        for row in results:
            writer.writerow(row)

    print(f"\n{'='*70}")
    print("COURSE QUALITY AUDIT REPORT")
    print(f"{'='*70}")
    print(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"\nTotal Courses: {stats['total']}")
    print(f"\nQuality Distribution:")
    print(f"  Excellent (90-100): {stats['excellent']} ({stats['excellent']/stats['total']*100:.1f}%)")
    print(f"  Good (70-89):       {stats['good']} ({stats['good']/stats['total']*100:.1f}%)")
    print(f"  Fair (50-69):       {stats['fair']} ({stats['fair']/stats['total']*100:.1f}%)")
    print(f"  Poor (<50):         {stats['poor']} ({stats['poor']/stats['total']*100:.1f}%)")
    print(f"\nCommon Issues:")
    print(f"  Missing Thumbnail:       {stats['missing_thumbnail']}")
    print(f"  Missing Arabic Title:    {stats['missing_ar_title']}")
    print(f"  Missing Arabic Desc:     {stats['missing_ar_desc']}")
    print(f"  Low Card Count (<10):    {stats['low_cards']}")
    print(f"\n{'='*70}")
    print(f"Full report saved to: {report_path}")
    print(f"{'='*70}\n")

    # Show top 10 courses needing attention
    print("\nTOP 10 COURSES NEEDING ATTENTION (Lowest Scores):")
    print(f"{'ID':<6} {'Score':<8} {'Cards':<8} {'Title':<50}")
    print("-" * 70)
    for result in results[:10]:
        print(f"{result['id']:<6} {result['score']:<8} {result['card_count']:<8} {result['title'][:47]}")

    return report_path


if __name__ == '__main__':
    print("Starting course quality audit...")
    results, stats = audit_courses()
    report_path = generate_report(results, stats)
    print(f"\nAudit complete! Report: {report_path}")
