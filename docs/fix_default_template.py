#!/usr/bin/env python
"""
Fix Default Certificate Template

Sets the first active template as default if none is set.
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.production')
import django
django.setup()

from api.courses.models import CertificateTemplate

print("=" * 80)
print("FIXING DEFAULT CERTIFICATE TEMPLATE")
print("=" * 80)
print()

# Check current state
all_templates = CertificateTemplate.objects.all()
default_template = CertificateTemplate.objects.filter(is_default=True).first()

print(f"Total templates: {all_templates.count()}")
print(f"Current default: {default_template.name if default_template else 'NONE'}")
print()

if not default_template:
    # Find the best candidate for default
    # Priority: "Default USAM Certificate" > "E-USAM Professional" > any active template

    preferred_names = [
        "Default USAM Certificate",
        "E-USAM Professional Certificate",
        "Modern Minimal",
        "Professional Business"
    ]

    candidate = None
    for name in preferred_names:
        candidate = CertificateTemplate.objects.filter(name=name, is_active=True).first()
        if candidate:
            break

    if not candidate:
        # Just use first active template
        candidate = CertificateTemplate.objects.filter(is_active=True).first()

    if candidate:
        print(f"Setting default template: {candidate.name}")
        candidate.is_default = True
        candidate.save()
        print(f"✅ Default template set: {candidate.name}")
    else:
        print("❌ No active templates found to set as default")
        print("   Run: python init_certificate_template.py")
else:
    print(f"✅ Default template already set: {default_template.name}")

print()
print("=" * 80)
print("VERIFICATION")
print("=" * 80)
print()

# Verify
default_check = CertificateTemplate.objects.filter(is_default=True).first()
print(f"Default template: {default_check.name if default_check else '❌ NONE'}")

if default_check:
    print(f"  ID: {default_check.id}")
    print(f"  Active: {default_check.is_active}")
    print(f"  Orientation: {default_check.orientation}")
    print(f"  Colors: {default_check.primary_color} / {default_check.secondary_color}")
    print()
    print("✅ Certificate system ready!")
else:
    print()
    print("❌ Still no default template")
    print("   This needs to be fixed manually in admin panel")

print()
print("=" * 80)
