#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Simplified translation script - parses seed files as text instead of importing
"""

import os
import sys
import json
import time
import boto3
import re
from pathlib import Path

# Fix Windows encoding
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding='utf-8')

# STANDALONE SCRIPT NOTE: runs outside Django, no access to
# services/ai_service.py's ModelRouter. Env-overridable to stay in sync.
BEDROCK_MODEL_ID = os.getenv("EUSAM_TRANSLATE_MODEL_ID", "amazon.nova-lite-v1:0")

# AWS Bedrock
AWS_REGION = os.getenv("AWS_BEDROCK_REGION", "us-east-2")
bedrock = boto3.client(
    service_name='bedrock-runtime',
    region_name=AWS_REGION,
    aws_access_key_id=os.getenv("AWS_ACCESS_KEY_ID"),
    aws_secret_access_key=os.getenv("AWS_SECRET_ACCESS_KEY")
)

stats = {
    "courses": 0,
    "cards": 0,
    "cost": 0,
    "errors": [],
    "start": time.time()
}

def translate(text: str, ctx: str = "") -> str:
    """Translate using AWS Bedrock"""
    if not text or len(text.strip()) < 3:
        return text

    prompt = f"""Translate to professional Arabic. Keep technical terms (API, REST, Python, etc.). Preserve formatting.

{f'Context: {ctx}' if ctx else ''}

English: {text}

Arabic:"""

    try:
        resp = bedrock.invoke_model(
            modelId=BEDROCK_MODEL_ID,
            body=json.dumps({
                "messages": [{"role": "user", "content": [{"text": prompt}]}],
                "inferenceConfig": {"temperature": 0.3, "maxTokens": 3000}
            })
        )
        result = json.loads(resp['body'].read())
        arabic = result['output']['message']['content'][0]['text'].strip()

        # Cost estimate
        stats["cost"] += (len(prompt) + len(arabic)) * 0.0000003  # rough estimate
        return arabic

    except Exception as e:
        stats["errors"].append(f"Translation error: {str(e)[:100]}")
        return text  # Return original on error

def extract_dict_from_file(filepath: Path, var_name: str) -> dict:
    """Extract COURSE or CARDS dict from seed file by parsing text"""
    try:
        content = filepath.read_text(encoding='utf-8')

        # Find the variable assignment
        pattern = rf'{var_name}\s*=\s*(\{{[\s\S]*?\n\}})'
        match = re.search(pattern, content)

        if not match:
            # Try list format for CARDS
            pattern = rf'{var_name}\s*=\s*(\[[\s\S]*?\n\])'
            match = re.search(pattern, content)

        if match:
            dict_str = match.group(1)
            # Use eval (safe here since we control the files)
            return eval(dict_str)

        return None

    except Exception as e:
        stats["errors"].append(f"{filepath.name} - {var_name}: {str(e)[:100]}")
        return None

def process_course(filepath: Path):
    """Process one seed file"""
    print(f"\n{'='*60}\n{filepath.name}")

    # Extract COURSE and CARDS
    course = extract_dict_from_file(filepath, 'COURSE')
    cards = extract_dict_from_file(filepath, 'CARDS')

    if not course:
        print("  ERROR: Could not extract COURSE")
        return

    if not cards:
        print("  ERROR: Could not extract CARDS")
        return

    print(f"  Course: {course.get('title', 'Unknown')}")
    print(f"  Cards: {len(cards)}")

    # Translate course
    translated_course = course.copy()

    if 'title' in course:
        translated_course['title_ar'] = translate(course['title'], "course title")
        print(f"    title_ar")

    if 'subtitle' in course:
        translated_course['subtitle_ar'] = translate(course['subtitle'], "subtitle")
        print(f"    subtitle_ar")

    if 'description' in course:
        translated_course['description_ar'] = translate(course['description'], "description")
        print(f"    description_ar")

    if 'learning_outcomes' in course and course['learning_outcomes']:
        outcomes_text = "\n".join(f"{i+1}. {o}" for i, o in enumerate(course['learning_outcomes']))
        translated_text = translate(outcomes_text, "learning outcomes list")
        translated_course['learning_outcomes_ar'] = [
            line.split('. ', 1)[1] if '. ' in line else line.strip()
            for line in translated_text.split('\n')
            if line.strip()
        ][:len(course['learning_outcomes'])]
        print(f"    learning_outcomes_ar ({len(translated_course['learning_outcomes_ar'])})")

    # Translate cards
    print(f"\n  Translating {len(cards)} cards...")
    translated_cards = []

    for i, card in enumerate(cards):
        card_type = card.get('card_type', 'unknown')
        translated_card = card.copy()

        # Title
        if 'title' in card:
            translated_card['title_ar'] = translate(card['title'], f"{card_type} title")

        # Content
        if 'content' in card:
            translated_card['content_ar'] = translate(card['content'], f"{card_type} content")

        # Details (simplified - just translate string values)
        if 'details' in card and isinstance(card['details'], dict):
            details_ar = {}
            for key, value in card['details'].items():
                if isinstance(value, str) and len(value) > 5:
                    details_ar[key] = translate(value, f"{card_type} {key}")
                elif isinstance(value, list) and value and isinstance(value[0], str):
                    details_ar[key] = [translate(v, f"{card_type} option") for v in value]

            if details_ar:
                translated_card['details_ar'] = details_ar

        translated_cards.append(translated_card)
        stats["cards"] += 1

        if (i + 1) % 5 == 0:
            print(f"    {i+1}/{len(cards)} cards done")

    # Save
    output_file = filepath.parent / f"{filepath.stem}_ar.json"
    output = {
        "source": filepath.name,
        "course": translated_course,
        "cards": translated_cards,
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S")
    }

    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(output, f, ensure_ascii=False, indent=2)

    print(f"\n  Saved: {output_file.name}")
    stats["courses"] += 1

def main():
    print("="*70)
    print("E-USAM Arabic Translation - Simplified Version")
    print("="*70)
    print("\nProcessing all seed files...")
    print("Cost: ~$0.50 per course, ~$25 total")
    print("\nStarting in 3 seconds...\n")
    time.sleep(3)

    # Find seed files
    commands_dir = Path(__file__).parent.parent / "api" / "courses" / "management" / "commands"
    seed_files = sorted([f for f in commands_dir.glob("seed_c*.py") if f.stem != 'seed_courses'])

    print(f"Found {len(seed_files)} courses\n")

    for i, f in enumerate(seed_files, 1):
        print(f"\n[{i}/{len(seed_files)}]", end='')
        process_course(f)

        elapsed = (time.time() - stats["start"]) / 60
        remaining = (elapsed / i) * (len(seed_files) - i)
        print(f"\nProgress: {i}/{len(seed_files)} | Cost: ${stats['cost']:.2f} | {elapsed:.1f}min elapsed, {remaining:.1f}min remaining")

    # Summary
    print("\n" + "="*70)
    print("COMPLETE!")
    print("="*70)
    print(f"\nCourses: {stats['courses']}")
    print(f"Cards: {stats['cards']}")
    print(f"Cost: ${stats['cost']:.2f}")
    print(f"Time: {(time.time() - stats['start'])/60:.1f} minutes")
    print(f"Errors: {len(stats['errors'])}")

    if stats['errors']:
        print("\nFirst 5 errors:")
        for err in stats['errors'][:5]:
            print(f"  - {err}")

    print(f"\nOutput: {commands_dir / 'seed_c*_ar.json'}")
    print("\nNext: Review quality, hire Arabic reviewer")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print(f"\n\nCancelled. Processed {stats['courses']} courses, ${stats['cost']:.2f}")
    except Exception as e:
        print(f"\n\nERROR: {e}")
        import traceback
        traceback.print_exc()
