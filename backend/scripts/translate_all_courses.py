#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
E-USAM Complete Translation Script - AWS Bedrock
Translates all 50 courses to Arabic in one run
Cost: ~$45 | Time: ~30-45 minutes
"""

import os
import sys
import json
import time
import boto3
from pathlib import Path
import importlib.util

# Fix Windows encoding
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding='utf-8')

# STANDALONE SCRIPT NOTE: runs outside Django, no access to
# services/ai_service.py's ModelRouter. Env-overridable to stay in sync.
BEDROCK_MODEL_ID = os.getenv("EUSAM_TRANSLATE_MODEL_ID", "amazon.nova-lite-v1:0")

# AWS Bedrock configuration
AWS_REGION = os.getenv("AWS_BEDROCK_REGION", "us-east-2")
bedrock = boto3.client(
    service_name='bedrock-runtime',
    region_name=AWS_REGION,
    aws_access_key_id=os.getenv("AWS_ACCESS_KEY_ID"),
    aws_secret_access_key=os.getenv("AWS_SECRET_ACCESS_KEY")
)

# Statistics
stats = {
    "courses_processed": 0,
    "cards_translated": 0,
    "total_cost": 0,
    "start_time": time.time(),
    "errors": []
}

def translate_text(text: str, context: str = "") -> str:
    """Translate English to Arabic using AWS Bedrock"""

    prompt = f"""Translate this educational content from English to Arabic.

Context: E-learning platform for professional development.

Rules:
- Natural, professional Arabic
- Keep technical terms in English (API, REST, HTTP, Python, etc.)
- Preserve formatting (newlines, bullet points)
- Educational tone

{f'Context: {context}' if context else ''}

English:
{text}

Arabic translation:"""

    try:
        response = bedrock.invoke_model(
            modelId=BEDROCK_MODEL_ID,
            body=json.dumps({
                "messages": [{
                    "role": "user",
                    "content": [{"text": prompt}]
                }],
                "inferenceConfig": {
                    "temperature": 0.3,
                    "maxTokens": 4000
                }
            })
        )

        result = json.loads(response['body'].read())
        translation = result['output']['message']['content'][0]['text'].strip()

        # Cost calculation (approximate)
        input_tokens = len(prompt.split()) * 1.3  # rough estimate
        output_tokens = len(translation.split()) * 1.3
        cost = (input_tokens * 0.06 / 1_000_000) + (output_tokens * 0.24 / 1_000_000)
        stats["total_cost"] += cost

        return translation

    except Exception as e:
        stats["errors"].append(f"Translation error: {str(e)}")
        return f"[TRANSLATION ERROR: {str(e)}]"

def translate_course(course_data: dict) -> dict:
    """Translate course metadata"""
    translated = course_data.copy()

    print(f"  Course: {course_data.get('title', 'Unknown')}")

    # Title
    if 'title' in course_data:
        translated['title_ar'] = translate_text(course_data['title'], "Course title")
        print(f"    - title_ar")

    # Subtitle
    if 'subtitle' in course_data:
        translated['subtitle_ar'] = translate_text(course_data['subtitle'], "Course subtitle")
        print(f"    - subtitle_ar")

    # Description
    if 'description' in course_data:
        translated['description_ar'] = translate_text(course_data['description'], "Course description")
        print(f"    - description_ar")

    # Learning outcomes
    if 'learning_outcomes' in course_data:
        outcomes = course_data['learning_outcomes']
        if outcomes:
            outcomes_text = "\n".join(f"{i+1}. {o}" for i, o in enumerate(outcomes))
            translated_text = translate_text(outcomes_text, "Learning outcomes")
            translated['learning_outcomes_ar'] = [
                line.split('. ', 1)[1] if '. ' in line else line.strip()
                for line in translated_text.split('\n')
                if line.strip() and not line.strip().startswith('#')
            ][:len(outcomes)]  # Ensure same count
            print(f"    - learning_outcomes_ar ({len(translated['learning_outcomes_ar'])} items)")

    return translated

def translate_card(card: dict, card_type: str) -> dict:
    """Translate a single card"""
    translated = card.copy()
    card_id = card.get('card_id', 'unknown')

    print(f"    Card {card_id} ({card_type})")

    # Title
    if 'title' in card:
        translated['title_ar'] = translate_text(card['title'], f"{card_type} card title")
        print(f"      - title_ar")

    # Content
    if 'content' in card:
        translated['content_ar'] = translate_text(card['content'], f"{card_type} card content")
        print(f"      - content_ar")

    # Details (varies by card type)
    if 'details' in card and isinstance(card['details'], dict):
        details_ar = {}

        if card_type == 'knowledge':
            # Knowledge cards: explanation, example, whyItMatters
            if 'explanation' in card['details']:
                details_ar['explanation'] = translate_text(card['details']['explanation'], "Explanation")
            if 'example' in card['details']:
                details_ar['example'] = translate_text(card['details']['example'], "Example")
            if 'whyItMatters' in card['details']:
                details_ar['whyItMatters'] = translate_text(card['details']['whyItMatters'], "Why it matters")

        elif card_type == 'quiz':
            # Quiz cards: options, explanation
            if 'options' in card['details']:
                details_ar['options'] = [
                    translate_text(opt, "Quiz option") for opt in card['details']['options']
                ]
            if 'explanation' in card['details']:
                details_ar['explanation'] = translate_text(card['details']['explanation'], "Quiz explanation")

        elif card_type == 'action':
            # Action cards: expectedOutput, instructorTip
            if 'expectedOutput' in card['details']:
                details_ar['expectedOutput'] = translate_text(card['details']['expectedOutput'], "Expected output")
            if 'instructorTip' in card['details']:
                details_ar['instructorTip'] = translate_text(card['details']['instructorTip'], "Instructor tip")

        elif card_type == 'discussion':
            # Discussion cards: discussionGoal, followUp
            if 'discussionGoal' in card['details']:
                details_ar['discussionGoal'] = translate_text(card['details']['discussionGoal'], "Discussion goal")
            if 'followUp' in card['details']:
                details_ar['followUp'] = translate_text(card['details']['followUp'], "Follow up")

        elif card_type == 'power':
            # Power cards: usageRule, learningEffect
            if 'usageRule' in card['details']:
                details_ar['usageRule'] = translate_text(card['details']['usageRule'], "Usage rule")
            if 'learningEffect' in card['details']:
                details_ar['learningEffect'] = translate_text(card['details']['learningEffect'], "Learning effect")

        if details_ar:
            translated['details_ar'] = details_ar
            print(f"      - details_ar ({len(details_ar)} fields)")

    stats["cards_translated"] += 1
    return translated

def process_seed_file(filepath: Path):
    """Process a single seed file"""
    print(f"\nProcessing: {filepath.name}")
    print("-" * 50)

    try:
        # Load the seed file as a module
        spec = importlib.util.spec_from_file_location("seed_module", filepath)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)

        # Get COURSE and CARDS
        if not hasattr(module, 'COURSE') or not hasattr(module, 'CARDS'):
            print(f"  ERROR: {filepath.name} missing COURSE or CARDS")
            stats["errors"].append(f"{filepath.name}: Missing COURSE or CARDS")
            return

        course = module.COURSE
        cards = module.CARDS

        # Translate course
        translated_course = translate_course(course)

        # Translate cards
        print(f"\n  Translating {len(cards)} cards...")
        translated_cards = []
        for card in cards:
            card_type = card.get('card_type', 'unknown')
            translated_card = translate_card(card, card_type)
            translated_cards.append(translated_card)

        # Save to JSON
        output_file = filepath.parent / f"{filepath.stem}_translated.json"
        output_data = {
            "course": translated_course,
            "cards": translated_cards,
            "metadata": {
                "source_file": filepath.name,
                "translated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
                "card_count": len(translated_cards)
            }
        }

        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(output_data, f, ensure_ascii=False, indent=2)

        print(f"\n  Saved: {output_file.name}")
        stats["courses_processed"] += 1

    except Exception as e:
        error_msg = f"{filepath.name}: {str(e)}"
        print(f"  ERROR: {error_msg}")
        stats["errors"].append(error_msg)

def main():
    """Main execution"""
    print("=" * 70)
    print("E-USAM Arabic Translation - AWS Bedrock")
    print("=" * 70)
    print()
    print("This will translate all 50 courses to Arabic")
    print("Estimated cost: ~$45")
    print("Estimated time: ~30-45 minutes")
    print()
    print("Press Ctrl+C to cancel")
    print()

    # Wait 5 seconds
    for i in range(5, 0, -1):
        print(f"Starting in {i}...", end='\r')
        time.sleep(1)
    print("\nStarting translation...\n")

    # Find all seed files
    commands_dir = Path(__file__).parent.parent / "api" / "courses" / "management" / "commands"
    seed_files = sorted(commands_dir.glob("seed_c*.py"))

    print(f"Found {len(seed_files)} course files\n")

    # Process each file
    for i, filepath in enumerate(seed_files, 1):
        print(f"\n[{i}/{len(seed_files)}] " + "=" * 60)
        process_seed_file(filepath)

        # Show progress
        elapsed = time.time() - stats["start_time"]
        avg_time = elapsed / i
        remaining = avg_time * (len(seed_files) - i)

        print(f"\nProgress: {i}/{len(seed_files)} courses")
        print(f"Cost so far: ${stats['total_cost']:.2f}")
        print(f"Time elapsed: {elapsed/60:.1f}min")
        print(f"Estimated remaining: {remaining/60:.1f}min")

    # Final report
    print("\n" + "=" * 70)
    print("TRANSLATION COMPLETE!")
    print("=" * 70)
    print(f"\nCourses processed: {stats['courses_processed']}/{len(seed_files)}")
    print(f"Cards translated: {stats['cards_translated']}")
    print(f"Total cost: ${stats['total_cost']:.2f}")
    print(f"Total time: {(time.time() - stats['start_time'])/60:.1f} minutes")

    if stats['errors']:
        print(f"\nErrors encountered: {len(stats['errors'])}")
        for error in stats['errors'][:10]:  # Show first 10
            print(f"  - {error}")
    else:
        print("\nNo errors!")

    print("\nOutput files saved to:")
    print(f"  {commands_dir / 'seed_c*_translated.json'}")
    print("\nNext step: Review quality and hire Arabic reviewer")
    print("See: LAUNCH_WITH_AWS.md")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nTranslation cancelled by user")
        print(f"Processed {stats['courses_processed']} courses")
        print(f"Cost so far: ${stats['total_cost']:.2f}")
        sys.exit(0)
    except Exception as e:
        print(f"\n\nFATAL ERROR: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
