#!/usr/bin/env python
"""
Fast bilingual content generator - translates entire courses in single API calls.
"""
import os, sys, json, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.dev")
import django; django.setup()

import boto3
from api.courses.models import Course, Card, CourseCategory

OUTPUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "bilingual_content.json")

def get_client():
    return boto3.client("bedrock-runtime", region_name=os.environ.get("AWS_BEDROCK_REGION","us-east-2"),
        aws_access_key_id=os.environ["AWS_ACCESS_KEY_ID"],
        aws_secret_access_key=os.environ["AWS_SECRET_ACCESS_KEY"])

def call_bedrock(client, prompt, max_tokens=8000):
    for attempt in range(3):
        try:
            resp = client.converse(
                modelId="amazon.nova-lite-v1:0",
                messages=[{"role":"user","content":[{"text":prompt}]}],
                inferenceConfig={"maxTokens":max_tokens,"temperature":0.2}
            )
            return resp["output"]["message"]["content"][0]["text"].strip()
        except Exception as e:
            if attempt < 2:
                print(f"    Retry {attempt+1}: {e}", flush=True)
                time.sleep(2 ** attempt)
            else:
                raise

def translate_course_batch(client, course):
    """Translate an entire course (metadata + all cards) in 2 API calls."""
    # Call 1: Course metadata
    prompt1 = f"""Translate the following course information to Arabic (Modern Standard Arabic فصحى).
Keep technical terms (API, SQL, Python, etc.) transliterated. Output ONLY valid JSON.

Input JSON:
{json.dumps({"title": course.title, "subtitle": course.subtitle or "", "description": course.description}, ensure_ascii=False)}

Output the same JSON keys with Arabic values: {{"title_ar": "...", "subtitle_ar": "...", "description_ar": "..."}}"""

    result1 = call_bedrock(client, prompt1, 2000)
    # Extract JSON from response
    try:
        course_ar = json.loads(result1)
    except json.JSONDecodeError:
        # Try to find JSON in response
        start = result1.find("{")
        end = result1.rfind("}") + 1
        course_ar = json.loads(result1[start:end])

    # Call 2+: Cards (batch 5 at a time to stay within token limits)
    cards = list(course.cards.filter(is_active=True).order_by("order"))
    cards_ar = {}

    for i in range(0, len(cards), 3):
        batch = cards[i:i+3]
        cards_input = []
        for card in batch:
            cards_input.append({
                "card_id": card.card_id,
                "title": card.title,
                "content": card.content,
                "details": card.details
            })

        prompt2 = f"""Translate the following course cards to Arabic (Modern Standard Arabic فصحى).
Course: {course.title}
Keep technical terms transliterated. Maintain JSON structure exactly.
Output ONLY a valid JSON array with the same structure but Arabic text values.
Keep keys in English. Only translate string values.
For "correctAnswer" (integer) keep as-is.

Input:
{json.dumps(cards_input, ensure_ascii=False, indent=1)}

Output (same structure, Arabic values):"""

        result2 = call_bedrock(client, prompt2, 6000)
        try:
            cards_batch_ar = json.loads(result2)
        except json.JSONDecodeError:
            start = result2.find("[")
            end = result2.rfind("]") + 1
            if start >= 0 and end > start:
                cards_batch_ar = json.loads(result2[start:end])
            else:
                print(f"    WARN: Failed to parse cards batch {i//3+1}, skipping", flush=True)
                continue

        for card_ar in cards_batch_ar:
            cid = card_ar.get("card_id", "")
            cards_ar[cid] = {
                "title_ar": card_ar.get("title", ""),
                "content_ar": card_ar.get("content", ""),
                "details_ar": card_ar.get("details", {})
            }

        time.sleep(1)  # Rate limit between batches

    return course_ar, cards_ar


def main():
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--start", type=int, default=1)
    parser.add_argument("--end", type=int, default=55)
    parser.add_argument("--batch", type=int, default=5)
    args = parser.parse_args()

    client = get_client()

    # Load existing
    if os.path.exists(OUTPUT):
        with open(OUTPUT, "r", encoding="utf-8") as f:
            output = json.load(f)
    else:
        output = {"courses": {}, "cards": {}, "categories": {}}

    # Categories (quick)
    if not output["categories"]:
        print("Translating categories...", flush=True)
        cats = list(CourseCategory.objects.all())
        cats_input = [{"slug": c.slug, "name": c.name, "description": c.description or ""} for c in cats]
        prompt = f"""Translate these category names and descriptions to Arabic. Output valid JSON array.
{json.dumps(cats_input, ensure_ascii=False)}
Output: [{{"slug":"...","name_ar":"...","description_ar":"..."}}]"""
        result = call_bedrock(client, prompt, 3000)
        try:
            cats_ar = json.loads(result)
        except:
            start = result.find("["); end = result.rfind("]")+1
            cats_ar = json.loads(result[start:end])
        for cat in cats_ar:
            output["categories"][cat["slug"]] = {"name_ar": cat.get("name_ar",""), "description_ar": cat.get("description_ar","")}
        with open(OUTPUT,"w",encoding="utf-8") as f:
            json.dump(output, f, ensure_ascii=False, indent=2)
        print(f"✓ {len(output['categories'])} categories", flush=True)

    # Courses
    courses = Course.objects.filter(status="published", id__gte=args.start, id__lte=args.end).order_by("id")
    done = 0
    for course in courses:
        if course.slug in output["courses"]:
            continue
        if done >= args.batch:
            break

        print(f"[{course.id}] {course.title}...", flush=True)
        try:
            course_ar, cards_ar = translate_course_batch(client, course)
            output["courses"][course.slug] = course_ar
            output["cards"][course.slug] = cards_ar
            done += 1

            with open(OUTPUT,"w",encoding="utf-8") as f:
                json.dump(output, f, ensure_ascii=False, indent=2)
            print(f"  ✓ {len(cards_ar)} cards", flush=True)
        except Exception as e:
            print(f"  ✗ Error: {e}", flush=True)

        time.sleep(1)

    total_courses = len(output["courses"])
    total_cards = sum(len(v) for v in output["cards"].values())
    print(f"\nDone: {total_courses} courses, {total_cards} cards in {OUTPUT}", flush=True)


if __name__ == "__main__":
    main()
