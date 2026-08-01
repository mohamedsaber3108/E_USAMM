#!/usr/bin/env python3
"""
E-USAM Course Arabic Translation Script
Uses Claude API to translate all course content to Arabic
"""

import os
import re
import ast
import anthropic
from pathlib import Path
from typing import Dict, List, Any

# Configure API (set environment variable: ANTHROPIC_API_KEY)
client = anthropic.Anthropic(api_key=os.environ.get("ANTHROPIC_API_KEY"))

def translate_text(text: str, context: str = "") -> str:
    """Translate English text to Arabic using Claude"""
    prompt = f"""Translate the following educational content from English to Arabic.

Context: This is for an e-learning platform called E-USAM (مركز التطوير المهني).

Instructions:
- Translate naturally and professionally for Arabic speakers
- Maintain educational tone
- Keep technical terms that are commonly used in English (API, REST, React, etc.)
- Preserve formatting (newlines, bullet points)
- Cultural adaptation where appropriate

{f'Additional context: {context}' if context else ''}

English text:
{text}

Arabic translation:"""

    message = client.messages.create(
        model="claude-3-5-sonnet-20241022",
        max_tokens=4000,
        messages=[{"role": "user", "content": prompt}]
    )

    return message.content[0].text.strip()

def translate_course_metadata(course: Dict[str, Any]) -> Dict[str, Any]:
    """Translate course-level metadata"""
    translated = course.copy()

    print(f"  Translating course: {course.get('title', 'Unknown')}")

    # Translate title
    if 'title' in course:
        translated['title_ar'] = translate_text(course['title'], "Course title")
        print(f"    ✓ title_ar")

    # Translate subtitle
    if 'subtitle' in course:
        translated['subtitle_ar'] = translate_text(course['subtitle'], "Course subtitle")
        print(f"    ✓ subtitle_ar")

    # Translate description
    if 'description' in course:
        translated['description_ar'] = translate_text(course['description'], "Course description")
        print(f"    ✓ description_ar")

    # Translate learning outcomes
    if 'learning_outcomes' in course and isinstance(course['learning_outcomes'], list):
        outcomes_text = "\n".join(f"{i+1}. {outcome}" for i, outcome in enumerate(course['learning_outcomes']))
        translated_outcomes = translate_text(outcomes_text, "Learning outcomes - one per line")
        translated['learning_outcomes_ar'] = [
            line.split('. ', 1)[1] if '. ' in line else line
            for line in translated_outcomes.split('\n')
            if line.strip()
        ]
        print(f"    ✓ learning_outcomes_ar ({len(translated['learning_outcomes_ar'])} items)")

    return translated

def translate_card(card: Dict[str, Any], course_context: str = "") -> Dict[str, Any]:
    """Translate a single card"""
    translated = card.copy()

    card_id = card.get('card_id', 'unknown')
    card_type = card.get('card_type', 'unknown')

    print(f"    Translating card: {card_id} ({card_type})")

    # Translate title
    if 'title' in card:
        translated['title_ar'] = translate_text(card['title'], f"Card title - {card_type} card")
        print(f"      ✓ title_ar")

    # Translate content
    if 'content' in card:
        translated['content_ar'] = translate_text(card['content'], f"Card content - {card_type} card")
        print(f"      ✓ content_ar")

    # Translate details (structure depends on card type)
    if 'details' in card and isinstance(card['details'], dict):
        details_ar = {}

        for key, value in card['details'].items():
            if isinstance(value, str):
                details_ar[key] = translate_text(value, f"Card detail field: {key}")
                print(f"      ✓ details_ar.{key}")
            elif isinstance(value, list) and key == 'options':
                # Translate quiz options
                options_text = "\n".join(f"{i+1}. {opt}" for i, opt in enumerate(value))
                translated_options = translate_text(options_text, "Quiz options")
                details_ar[key] = [
                    line.split('. ', 1)[1] if '. ' in line else line
                    for line in translated_options.split('\n')
                    if line.strip()
                ]
                print(f"      ✓ details_ar.options ({len(details_ar[key])} options)")
            else:
                # Copy non-string values as-is (like correctAnswer)
                details_ar[key] = value

        translated['details_ar'] = details_ar

    return translated

def translate_seed_file(file_path: Path, dry_run: bool = True) -> None:
    """Translate an entire seed file"""
    print(f"\n{'='*80}")
    print(f"Processing: {file_path.name}")
    print(f"{'='*80}")

    # Read file
    with open(file_path, 'r', encoding='utf-8') as f:
        original_content = f.read()

    # Parse to extract COURSE and CARDS
    try:
        tree = ast.parse(original_content)
    except SyntaxError as e:
        print(f"  ✗ Syntax error, skipping: {e}")
        return

    course_data = None
    cards_data = None

    for node in ast.walk(tree):
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name):
                    if target.id in ['COURSE', 'COURSE_INFO', 'COURSE_3', 'COURSE_4']:
                        try:
                            course_data = ast.literal_eval(node.value)
                        except:
                            pass
                    elif target.id in ['CARDS', 'CARDS_COURSE_3', 'CARDS_COURSE_4']:
                        try:
                            cards_data = ast.literal_eval(node.value)
                        except:
                            pass

    if not course_data or not cards_data:
        print(f"  ✗ Could not extract COURSE/CARDS, skipping")
        return

    # Translate course metadata
    print(f"\n📚 Course Metadata")
    translated_course = translate_course_metadata(course_data)

    # Translate cards
    print(f"\n🎴 Cards ({len(cards_data)} total)")
    translated_cards = []
    for i, card in enumerate(cards_data, 1):
        print(f"  Card {i}/{len(cards_data)}")
        translated_card = translate_card(card, course_data.get('title', ''))
        translated_cards.append(translated_card)

    # Generate updated file content
    if not dry_run:
        # This would require more sophisticated code rewriting
        # For now, output JSON that can be manually integrated
        import json
        output_path = file_path.parent / f"{file_path.stem}_translated.json"
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump({
                'course': translated_course,
                'cards': translated_cards
            }, f, indent=2, ensure_ascii=False)
        print(f"\n✓ Saved to: {output_path}")
    else:
        print(f"\n✓ Translation complete (dry run - not saved)")

def main():
    """Main translation process"""
    import argparse

    parser = argparse.ArgumentParser(description='Translate E-USAM courses to Arabic')
    parser.add_argument('--file', type=str, help='Specific seed file to translate')
    parser.add_argument('--all', action='store_true', help='Translate all seed files')
    parser.add_argument('--dry-run', action='store_true', default=True, help='Dry run (default)')
    parser.add_argument('--execute', action='store_true', help='Actually perform translations (costs API tokens)')

    args = parser.parse_args()

    if not os.environ.get('ANTHROPIC_API_KEY'):
        print("❌ Error: ANTHROPIC_API_KEY environment variable not set")
        print("Set it with: export ANTHROPIC_API_KEY='your-api-key'")
        return

    seed_dir = Path(__file__).parent.parent / "api" / "courses" / "management" / "commands"

    if args.file:
        file_path = seed_dir / args.file
        if not file_path.exists():
            print(f"❌ File not found: {file_path}")
            return
        translate_seed_file(file_path, dry_run=not args.execute)

    elif args.all:
        seed_files = sorted(seed_dir.glob("seed*.py"))
        print(f"Found {len(seed_files)} seed files")

        if args.execute:
            confirm = input(f"\n⚠️  This will translate {len(seed_files)} files using Claude API.\n"
                          f"Estimated cost: $20-50 in API tokens.\n"
                          f"Type 'TRANSLATE' to confirm: ")
            if confirm != 'TRANSLATE':
                print("Cancelled.")
                return

        for seed_file in seed_files:
            translate_seed_file(seed_file, dry_run=not args.execute)

    else:
        print("Usage:")
        print("  python translate_courses_to_arabic.py --file seed_c26.py --dry-run")
        print("  python translate_courses_to_arabic.py --file seed_c26.py --execute")
        print("  python translate_courses_to_arabic.py --all --execute")

if __name__ == "__main__":
    main()
