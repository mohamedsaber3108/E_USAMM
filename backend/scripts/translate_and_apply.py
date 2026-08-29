#!/usr/bin/env python3
"""
Translate all courses to Arabic using AWS Bedrock and apply directly to database.
"""
import os
import sys
import json
import time
import django

sys.stdout.reconfigure(encoding='utf-8')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

# Setup Django
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
django.setup()

import boto3
from api.courses.models import Course, Card, Domain, CourseCategory
from services.ai_service import ModelRouter, TaskType

AWS_REGION = os.getenv("AWS_BEDROCK_REGION", "us-east-2")
bedrock = boto3.client(
    service_name='bedrock-runtime',
    region_name=AWS_REGION,
    aws_access_key_id=os.getenv("AWS_ACCESS_KEY_ID"),
    aws_secret_access_key=os.getenv("AWS_SECRET_ACCESS_KEY")
)

stats = {"translated": 0, "errors": 0, "cost": 0.0}


def translate_text(text, max_retries=2):
    """Translate English text to Arabic using AWS Bedrock."""
    if not text or len(text.strip()) < 3:
        return ""

    prompt = f"""You are a professional English-to-Arabic translator for an educational platform.

RULES:
- Translate ONLY to Arabic
- Keep technical terms in English (Python, API, REST, JavaScript, React, etc.)
- Keep proper nouns in English
- Output ONLY the Arabic translation, nothing else
- No explanations, no labels, no "Arabic:" prefix

TEXT TO TRANSLATE:
{text}"""

    for attempt in range(max_retries + 1):
        try:
            _translation_model = ModelRouter.get_model_for_task(TaskType.COURSE_ENHANCEMENT)
            resp = bedrock.invoke_model(
                modelId=_translation_model.model_id,
                body=json.dumps({
                    "messages": [{"role": "user", "content": [{"text": prompt}]}],
                    "inferenceConfig": {"temperature": 0.2, "maxTokens": 3000}
                })
            )
            result = json.loads(resp['body'].read())
            arabic = result['output']['message']['content'][0]['text'].strip()

            # Clean any prefix artifacts
            for prefix in ["Arabic:", "الترجمة:", "Translation:", "النص المترجم:"]:
                if arabic.startswith(prefix):
                    arabic = arabic[len(prefix):].strip()

            stats["cost"] += (len(prompt) + len(arabic)) * 0.0000003
            return arabic

        except Exception as e:
            if attempt < max_retries:
                time.sleep(2)
            else:
                stats["errors"] += 1
                print(f"  ERROR translating: {str(e)[:80]}")
                return ""
    return ""


def translate_course(course):
    """Translate a single course's translatable fields."""
    print(f"\n{'='*60}")
    print(f"Course {course.id}: {course.title}")
    print(f"{'='*60}")

    # Translate course fields
    if not course.title_ar:
        course.title_ar = translate_text(course.title)
        print(f"  title_ar: {course.title_ar[:50]}")
        time.sleep(0.5)

    if not course.subtitle_ar and course.subtitle:
        course.subtitle_ar = translate_text(course.subtitle)
        print(f"  subtitle_ar: {course.subtitle_ar[:50]}")
        time.sleep(0.5)

    if not course.description_ar and course.description:
        course.description_ar = translate_text(course.description)
        print(f"  description_ar: {course.description_ar[:50]}")
        time.sleep(0.5)

    course.save()
    stats["translated"] += 1

    # Translate cards
    cards = Card.objects.filter(course=course)
    for i, card in enumerate(cards):
        if card.title_ar:
            continue

        card.title_ar = translate_text(card.title)

        if card.content and not card.content_ar:
            card.content_ar = translate_text(card.content)

        card.save()

        if (i + 1) % 5 == 0:
            print(f"  Cards translated: {i+1}/{cards.count()}")
            time.sleep(0.3)

    print(f"  Done! {cards.count()} cards translated")


def translate_domains_and_categories():
    """Translate domains and categories."""
    print("\n--- Translating Domains ---")
    for domain in Domain.objects.all():
        if not domain.name_ar:
            domain.name_ar = translate_text(domain.name)
            if domain.description and not domain.description_ar:
                domain.description_ar = translate_text(domain.description)
            domain.save()
            print(f"  Domain: {domain.name} -> {domain.name_ar}")
            time.sleep(0.5)

    print("\n--- Translating Categories ---")
    for cat in CourseCategory.objects.all():
        if not cat.name_ar:
            cat.name_ar = translate_text(cat.name)
            if cat.description and not cat.description_ar:
                cat.description_ar = translate_text(cat.description)
            cat.save()
            print(f"  Category: {cat.name} -> {cat.name_ar}")
            time.sleep(0.5)


def main():
    print("=" * 60)
    print("E-USAM Arabic Translation")
    print("=" * 60)
    print(f"Courses to translate: {Course.objects.count()}")
    print(f"Cards to translate: {Card.objects.filter(title_ar='').count()}")
    print()

    start = time.time()

    # Translate domains and categories first
    translate_domains_and_categories()

    # Translate all courses
    courses = Course.objects.all().order_by('id')
    total = courses.count()

    for i, course in enumerate(courses):
        translate_course(course)
        elapsed = time.time() - start
        rate = (i + 1) / (elapsed / 60) if elapsed > 0 else 0
        print(f"\n  Progress: {i+1}/{total} | Elapsed: {elapsed/60:.1f}min | Rate: {rate:.1f} courses/min")
        print(f"  Cost estimate: ${stats['cost']:.4f}")

    elapsed = time.time() - start
    print("\n" + "=" * 60)
    print("TRANSLATION COMPLETE!")
    print(f"  Courses translated: {stats['translated']}")
    print(f"  Errors: {stats['errors']}")
    print(f"  Total time: {elapsed/60:.1f} minutes")
    print(f"  Estimated cost: ${stats['cost']:.4f}")
    print("=" * 60)


if __name__ == "__main__":
    main()
