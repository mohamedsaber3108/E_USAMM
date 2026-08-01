#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Quick test script to verify translation setup
Run this BEFORE the full translation to verify everything works
"""

import os
import sys

# Fix Windows console encoding
if sys.platform == "win32":
    import codecs
    sys.stdout.reconfigure(encoding='utf-8')

# Check if API key is set
api_key = os.environ.get("ANTHROPIC_API_KEY")

print("E-USAM Translation Test")
print("=" * 50)
print()

# Step 1: Check API key
print("✓ Step 1: Checking Anthropic API key...")
if not api_key:
    print("❌ ANTHROPIC_API_KEY not found in environment")
    print()
    print("To set it:")
    print("  Windows: setx ANTHROPIC_API_KEY \"sk-ant-your-key-here\"")
    print("  Mac/Linux: export ANTHROPIC_API_KEY=\"sk-ant-your-key-here\"")
    print()
    print("Get your key from: https://console.anthropic.com/")
    sys.exit(1)
elif api_key == "placeholder-replace-with-real-key":
    print("❌ API key is still the placeholder value")
    print()
    print("Please get a real API key from: https://console.anthropic.com/")
    sys.exit(1)
else:
    print(f"✅ API key found: {api_key[:15]}...")

print()

# Step 2: Check anthropic package
print("✓ Step 2: Checking anthropic package...")
try:
    import anthropic
    print(f"✅ anthropic package installed (version {anthropic.__version__ if hasattr(anthropic, '__version__') else 'unknown'})")
except ImportError:
    print("❌ anthropic package not installed")
    print()
    print("To install:")
    print("  pip install anthropic")
    sys.exit(1)

print()

# Step 3: Test API connection
print("✓ Step 3: Testing API connection...")
try:
    client = anthropic.Anthropic(api_key=api_key)

    # Simple test message
    message = client.messages.create(
        model="claude-3-5-sonnet-20241022",
        max_tokens=100,
        messages=[{
            "role": "user",
            "content": "Translate 'Hello, World!' to Arabic. Reply with ONLY the Arabic translation, nothing else."
        }]
    )

    arabic_text = message.content[0].text.strip()
    print(f"✅ API connection successful!")
    print(f"   Test translation: 'Hello, World!' → '{arabic_text}'")

except Exception as e:
    print(f"❌ API connection failed: {e}")
    sys.exit(1)

print()

# Step 4: Check course files
print("✓ Step 4: Checking course files...")
course_dir = os.path.join(os.path.dirname(__file__), "..", "api", "courses", "management", "commands")
seed_files = [f for f in os.listdir(course_dir) if f.startswith("seed_c") and f.endswith(".py")]
print(f"✅ Found {len(seed_files)} course files")

print()

# Step 5: Test translation script
print("✓ Step 5: Checking main translation script...")
translate_script = os.path.join(os.path.dirname(__file__), "translate_courses_to_arabic.py")
if os.path.exists(translate_script):
    print(f"✅ Translation script found at: {translate_script}")
else:
    print(f"❌ Translation script not found at: {translate_script}")
    sys.exit(1)

print()
print("=" * 50)
print("SUCCESS! ALL CHECKS PASSED!")
print()
print("You're ready to translate. Next steps:")
print()
print("1. Test on one course (5 minutes):")
print("   python scripts/translate_courses_to_arabic.py --file seed_c26.py")
print()
print("2. If quality looks good, translate all 50 courses:")
print("   python scripts/translate_courses_to_arabic.py --all --execute")
print()
print("⚠️  WARNING: Step 2 will cost $2-4K in API credits")
print("    Only run after approval!")
print()
