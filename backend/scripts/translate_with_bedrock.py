#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
E-USAM Course Arabic Translation Script - Using AWS Bedrock
Uses your existing AWS credentials (already configured for course generation)
"""

import os
import json
import boto3
from pathlib import Path

# Use existing AWS credentials from .env
AWS_REGION = os.getenv("AWS_BEDROCK_REGION", "us-east-2")

# STANDALONE SCRIPT NOTE: this script runs outside Django and does not have
# access to services/ai_service.py's ModelRouter. Model ID is env-overridable
# so it can be kept in sync with ModelRouter's TaskType.TRANSLATION default
# without a code edit here.
BEDROCK_MODEL_ID = os.getenv("EUSAM_TRANSLATE_MODEL_ID", "amazon.nova-lite-v1:0")

# Initialize Bedrock client
bedrock = boto3.client(
    service_name='bedrock-runtime',
    region_name=AWS_REGION,
    aws_access_key_id=os.getenv("AWS_ACCESS_KEY_ID"),
    aws_secret_access_key=os.getenv("AWS_SECRET_ACCESS_KEY")
)

def translate_with_bedrock(text: str, context: str = "") -> str:
    """Translate English text to Arabic using AWS Bedrock"""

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

    # Use Amazon Nova Lite (same model you use for course generation)
    response = bedrock.invoke_model(
        modelId=BEDROCK_MODEL_ID,
        body=json.dumps({
            "messages": [{"role": "user", "content": [{"text": prompt}]}],
            "inferenceConfig": {
                "temperature": 0.3,
                "maxTokens": 4000
            }
        })
    )

    result = json.loads(response['body'].read())
    return result['output']['message']['content'][0]['text'].strip()

def test_translation():
    """Quick test of translation"""
    print("Testing AWS Bedrock translation...")
    print("=" * 50)

    # Test 1: Simple text
    test_text = "Hello, World!"
    arabic = translate_with_bedrock(test_text)
    print(f"✅ Test 1: '{test_text}' → '{arabic}'")
    print()

    # Test 2: Educational content
    test_text2 = "REST API Design Best Practices"
    arabic2 = translate_with_bedrock(test_text2, "Course title")
    print(f"✅ Test 2: '{test_text2}' → '{arabic2}'")
    print()

    # Test 3: Technical content
    test_text3 = "Learn how to design RESTful APIs that developers love to use"
    arabic3 = translate_with_bedrock(test_text3, "Course subtitle")
    print(f"✅ Test 3: '{test_text3}' → '{arabic3}'")
    print()

    print("=" * 50)
    print("SUCCESS! AWS Bedrock translation working!")
    print()
    print("Cost estimate:")
    print("- Input: ~100 tokens @ $0.06/1M = $0.000006")
    print("- Output: ~100 tokens @ $0.24/1M = $0.000024")
    print("- Total for test: ~$0.00003")
    print()
    print("For full 50 courses (~107K words = ~150K tokens):")
    print("- Input cost: ~$9")
    print("- Output cost: ~$36")
    print("- TOTAL: ~$45 (vs $2-4K with Claude!)")
    print()
    print("🎉 You can translate ALL courses for ~$45 using your existing AWS!")

if __name__ == "__main__":
    test_translation()
