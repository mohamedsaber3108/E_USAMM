#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Test AWS Bedrock for translation - Simple version"""

import os
import sys
import json
import boto3

# Fix Windows encoding
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding='utf-8')

# STANDALONE SCRIPT NOTE: runs outside Django, no access to
# services/ai_service.py's ModelRouter. Env-overridable to stay in sync.
BEDROCK_MODEL_ID = os.getenv("EUSAM_TRANSLATE_MODEL_ID", "amazon.nova-lite-v1:0")

print("AWS Bedrock Translation Test")
print("=" * 50)

# Check AWS credentials
print("\nStep 1: Checking AWS credentials...")
aws_key = os.getenv("AWS_ACCESS_KEY_ID")
aws_secret = os.getenv("AWS_SECRET_ACCESS_KEY")
aws_region = os.getenv("AWS_BEDROCK_REGION", "us-east-2")

if not aws_key or not aws_secret:
    print("ERROR: AWS credentials not found in environment")
    print("Check your .env file")
    sys.exit(1)

print(f"OK - AWS Key: {aws_key[:10]}...")
print(f"OK - Region: {aws_region}")

# Initialize Bedrock
print("\nStep 2: Connecting to AWS Bedrock...")
try:
    bedrock = boto3.client(
        service_name='bedrock-runtime',
        region_name=aws_region,
        aws_access_key_id=aws_key,
        aws_secret_access_key=aws_secret
    )
    print("OK - Connected to Bedrock")
except Exception as e:
    print(f"ERROR: {e}")
    sys.exit(1)

# Test translation
print("\nStep 3: Testing translation...")
test_text = "REST API Design Best Practices"

try:
    response = bedrock.invoke_model(
        modelId=BEDROCK_MODEL_ID,
        body=json.dumps({
            "messages": [{
                "role": "user",
                "content": [{
                    "text": f"Translate this to Arabic: {test_text}\nReply with ONLY the Arabic translation."
                }]
            }],
            "inferenceConfig": {
                "temperature": 0.3,
                "maxTokens": 100
            }
        })
    )

    result = json.loads(response['body'].read())
    arabic = result['output']['message']['content'][0]['text'].strip()

    print(f"English: {test_text}")
    print(f"Arabic:  {arabic}")
    print("\nOK - Translation working!")

except Exception as e:
    print(f"ERROR: {e}")
    sys.exit(1)

# Cost estimate
print("\n" + "=" * 50)
print("SUCCESS! You can translate with AWS Bedrock!")
print("\nCost estimate for ALL 50 courses:")
print("- ~107,000 words = ~150,000 tokens")
print("- Input cost:  ~$9 (150K tokens @ $0.06/1M)")
print("- Output cost: ~$36 (150K tokens @ $0.24/1M)")
print("- TOTAL: ~$45")
print("\nThis is 98% cheaper than Claude API ($2,000)!")
print("\nNext step: Run full translation script")
