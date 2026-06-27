#!/usr/bin/env python
"""
Generate bilingual content JSON for all courses.
Uses AWS Bedrock (Amazon Nova) to translate content to Arabic.
Processes in batches to avoid rate limits.

Usage:
    DJANGO_SETTINGS_MODULE=config.settings.dev python scripts/generate_bilingual.py [--batch N] [--start COURSE_ID]
"""

import os
import sys
import json
import time
import argparse

# Setup Django
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.dev")

import django
django.setup()

import boto3
from api.courses.models import Course, Card, CourseCategory


def get_bedrock_client():
    return boto3.client(
        "bedrock-runtime",
        region_name=os.environ.get("AWS_BEDROCK_REGION", "us-east-2"),
        aws_access_key_id=os.environ.get("AWS_ACCESS_KEY_ID"),
        aws_secret_access_key=os.environ.get("AWS_SECRET_ACCESS_KEY"),
    )


def translate_with_bedrock(client, text, context=""):
    """Translate English text to Arabic using Amazon Nova."""
    if not text or not text.strip():
        return ""

    prompt = f"""Translate the following educational content from English to Arabic.
Requirements:
- Use Modern Standard Arabic (فصحى)
- Keep technical terms transliterated when commonly used in Arabic (e.g., API, SQL, Python)
- Maintain the same tone: professional, concise, engaging
- Keep formatting (numbered lists, line breaks) intact
- Do NOT add explanations — only output the Arabic translation

Context: {context}

Text to translate:
{text}"""

    response = client.converse(
        modelId="amazon.nova-lite-v1:0",
        messages=[{"role": "user", "content": [{"text": prompt}]}],
        inferenceConfig={"maxTokens": 4096, "temperature": 0.3},
    )
    return response["output"]["message"]["content"][0]["text"].strip()


def translate_details(client, details, card_type, course_title):
    """Translate card details dict to Arabic."""
    if not details:
        return {}

    details_ar = {}
    context = f"Card type: {card_type}, Course: {course_title}"

    for key, value in details.items():
        if isinstance(value, str) and value.strip():
            details_ar[key] = translate_with_bedrock(client, value, context)
            time.sleep(0.5)  # Rate limit
        elif isinstance(value, list):
            # For quiz options etc.
            translated_list = []
            for item in value:
                if isinstance(item, str):
                    translated_list.append(translate_with_bedrock(client, item, context))
                    time.sleep(0.3)
                elif isinstance(item, dict):
                    translated_item = {}
                    for k, v in item.items():
                        if isinstance(v, str) and v.strip():
                            translated_item[k] = translate_with_bedrock(client, v, context)
                            time.sleep(0.3)
                        else:
                            translated_item[k] = v
                    translated_list.append(translated_item)
                else:
                    translated_list.append(item)
            details_ar[key] = translated_list
        else:
            details_ar[key] = value

    return details_ar


def process_course(client, course, output):
    """Process a single course and its cards."""
    print(f"  Processing: {course.title} (ID: {course.id})")

    # Translate course-level fields
    course_data = {}
    if course.title:
        course_data["title_ar"] = translate_with_bedrock(
            client, course.title, "Course title"
        )
        time.sleep(0.5)
    if course.subtitle:
        course_data["subtitle_ar"] = translate_with_bedrock(
            client, course.subtitle, "Course subtitle"
        )
        time.sleep(0.5)
    if course.description:
        course_data["description_ar"] = translate_with_bedrock(
            client, course.description, f"Course description for: {course.title}"
        )
        time.sleep(0.5)

    output["courses"][course.slug] = course_data

    # Translate cards
    cards = course.cards.filter(is_active=True).order_by("order")
    output["cards"][course.slug] = {}

    for card in cards:
        print(f"    Card {card.card_id}: {card.title[:40]}...")
        card_data = {}

        card_data["title_ar"] = translate_with_bedrock(
            client, card.title, f"Card title in course: {course.title}"
        )
        time.sleep(0.5)

        card_data["content_ar"] = translate_with_bedrock(
            client, card.content, f"Card content ({card.card_type}) in: {course.title}"
        )
        time.sleep(0.5)

        if card.details:
            card_data["details_ar"] = translate_details(
                client, card.details, card.card_type, course.title
            )

        output["cards"][course.slug][card.card_id] = card_data

    print(f"  ✓ Done: {course.title} ({cards.count()} cards)")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--batch", type=int, default=5, help="Courses per batch")
    parser.add_argument("--start", type=int, default=1, help="Start from course ID")
    parser.add_argument("--end", type=int, default=999, help="End at course ID")
    parser.add_argument("--output", type=str, default="bilingual_content.json")
    args = parser.parse_args()

    client = get_bedrock_client()

    # Load existing output if resuming
    output_path = args.output
    if os.path.exists(output_path):
        with open(output_path, "r", encoding="utf-8") as f:
            output = json.load(f)
        print(f"Resuming from existing file: {len(output.get('courses', {}))} courses done")
    else:
        output = {"courses": {}, "cards": {}, "categories": {}}

    # Translate categories first (if not done)
    if not output["categories"]:
        print("Translating categories...")
        for cat in CourseCategory.objects.all():
            output["categories"][cat.slug] = {
                "name_ar": translate_with_bedrock(client, cat.name, "Category name"),
                "description_ar": translate_with_bedrock(
                    client, cat.description, "Category description"
                ) if cat.description else "",
            }
            time.sleep(0.5)
        # Save checkpoint
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(output, f, ensure_ascii=False, indent=2)
        print(f"✓ Categories done: {len(output['categories'])}")

    # Process courses
    courses = Course.objects.filter(
        status="published", id__gte=args.start, id__lte=args.end
    ).order_by("id")

    batch_count = 0
    for course in courses:
        if course.slug in output["courses"]:
            print(f"  Skipping (already done): {course.title}")
            continue

        process_course(client, course, output)
        batch_count += 1

        # Save checkpoint after each course
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(output, f, ensure_ascii=False, indent=2)

        if batch_count >= args.batch:
            print(f"\nBatch of {args.batch} complete. Saved to {output_path}")
            print(f"Total: {len(output['courses'])} courses processed")
            break

    print(f"\nDone! {len(output['courses'])} courses in {output_path}")
    print(f"Run `python manage.py populate_bilingual {output_path}` to apply.")


if __name__ == "__main__":
    main()
