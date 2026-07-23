"""
Check available models on AWS Bedrock and their pricing.
"""

import boto3
import json

bedrock = boto3.client('bedrock', region_name='us-east-2')

print("Fetching available foundation models from AWS Bedrock...\n")

try:
    response = bedrock.list_foundation_models()

    # Group by provider
    by_provider = {}
    for model in response['modelSummaries']:
        provider = model['providerName']
        if provider not in by_provider:
            by_provider[provider] = []
        by_provider[provider].append(model)

    # Focus on relevant providers for our use case
    relevant_providers = ['Meta', 'Mistral AI', 'Cohere', 'AI21 Labs', 'Amazon']

    for provider in relevant_providers:
        if provider in by_provider:
            print(f"\n{'='*60}")
            print(f"{provider} Models")
            print('='*60)
            for model in by_provider[provider]:
                if 'INFERENCE' in model.get('outputModalities', []) or 'TEXT' in model.get('outputModalities', []):
                    print(f"\nModel ID: {model['modelId']}")
                    print(f"Name: {model['modelName']}")
                    print(f"Input: {', '.join(model.get('inputModalities', []))}")
                    print(f"Output: {', '.join(model.get('outputModalities', []))}")

                    # Note: Pricing not in API, must check console

    print("\n\nTo check actual pricing, visit:")
    print("https://aws.amazon.com/bedrock/pricing/")

    print("\n\nRECOMMENDATION:")
    print("="*60)
    print("For cheapest effective option, consider:")
    print("1. Llama 3.3 70B Instruct - Good balance of quality/price")
    print("2. Use DeepSeek v3 for EVERYTHING (simplest architecture)")
    print("3. Mistral 7B for simple hints (very cheap)")

except Exception as e:
    print(f"Error: {e}")
    print("\nManual recommendation based on typical Bedrock pricing:")
    print("\nCHEAPER OPTIONS:")
    print("-" * 60)
    print("1. Meta Llama 3.3 70B Instruct")
    print("   - Typical: ~$0.30/$0.60 per 1M tokens")
    print("   - Good for: Everything (single model)")
    print("   - Quality: High")
    print()
    print("2. Meta Llama 3.1 8B Instruct")
    print("   - Typical: ~$0.15/$0.20 per 1M tokens")
    print("   - Good for: Hints, simple tasks")
    print("   - Quality: Medium-High")
    print()
    print("3. Mistral 7B Instruct")
    print("   - Typical: ~$0.15/$0.20 per 1M tokens")
    print("   - Good for: Hints, simple narration")
    print("   - Quality: Medium")
    print()
    print("4. Use DeepSeek v3 for EVERYTHING")
    print("   - Current: $0.62/$1.85 per 1M tokens")
    print("   - Already cheap for quality")
    print("   - Simplest architecture (no routing)")
    print()
    print("RECOMMENDATION: Try Llama 3.3 70B for all tasks")
    print("Expected cost per simulation: $0.01-0.03 (50% savings)")
