#!/usr/bin/env python
"""
Certificate Template Initialization Script

Creates a beautiful default certificate template for the platform.
- Professional design with modern aesthetics
- Bilingual support (EN + AR)
- Fast generation (<5 seconds)
- No AI model required
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.production')
import django
django.setup()

from api.courses.models import CertificateTemplate
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

print("=" * 80)
print("CERTIFICATE TEMPLATE INITIALIZATION")
print("Creates professional certificate templates")
print("=" * 80)
print()

# Check existing templates
existing = CertificateTemplate.objects.all()
print(f"📊 Existing templates: {existing.count()}")

if existing.exists():
    print()
    print("Existing templates:")
    for template in existing:
        print(f"  - {template.name} (Default: {template.is_default}, Active: {template.is_active})")
    print()

# Create default template if none exists
default_template = CertificateTemplate.get_default()

if not default_template:
    print("📝 Creating default certificate template...")
    print()

    template = CertificateTemplate.objects.create(
        name="E-USAM Professional Certificate",
        description="Official E-USAM platform certificate for course completion. Modern, professional design with bilingual support.",
        is_active=True,
        is_default=True,

        # Design Settings
        orientation="landscape",

        # Colors (Modern purple/blue gradient theme matching platform)
        primary_color="#7C3AED",  # Purple
        secondary_color="#2563EB",  # Blue
        text_color="#1F2937",  # Dark gray

        # Typography
        title_font_size=36,
        name_font_size=42,
        body_font_size=16,

        # Text Content
        title_text="Certificate of Completion",
        congratulations_message="This certifies that",
        footer_text="This certificate validates the successful completion of the course on the E-USAM learning platform.",

        # Signature
        signature_name="E-USAM Platform",
        signature_title="Official Certificate",

        # Visual Elements
        show_qr_code=True,
        show_trophy=True,
        show_badge=True,
        show_seal=False,

        # Metadata
        usage_count=0,
    )

    print(f"✅ Created template: {template.name}")
    print(f"   ID: {template.id}")
    print(f"   Orientation: {template.orientation}")
    print(f"   Primary Color: {template.primary_color}")
    print(f"   Secondary Color: {template.secondary_color}")
    print()
    print("✅ Template is set as DEFAULT")
    print()
else:
    print(f"✅ Default template already exists: {default_template.name}")
    print(f"   ID: {default_template.id}")
    print(f"   Usage Count: {default_template.usage_count}")
    print()

# Create additional modern template
print("=" * 80)
print("CREATING ADDITIONAL TEMPLATES")
print("=" * 80)
print()

# Modern Minimal Template
if not CertificateTemplate.objects.filter(name="Modern Minimal").exists():
    print("📝 Creating 'Modern Minimal' template...")

    minimal = CertificateTemplate.objects.create(
        name="Modern Minimal",
        description="Clean, minimalist certificate design with focus on content.",
        is_active=True,
        is_default=False,

        orientation="landscape",

        # Colors (Minimal grayscale with accent)
        primary_color="#111827",  # Almost black
        secondary_color="#6366F1",  # Indigo accent
        text_color="#374151",  # Medium gray

        title_font_size=32,
        name_font_size=38,
        body_font_size=14,

        title_text="Certificate of Achievement",
        congratulations_message="Awarded to",
        footer_text="E-USAM Platform • Professional Learning Excellence",

        signature_name="E-USAM",
        signature_title="Learning Platform",

        show_qr_code=True,
        show_trophy=False,
        show_badge=False,
        show_seal=True,

        usage_count=0,
    )

    print(f"✅ Created: {minimal.name}")
    print()

# Professional Business Template
if not CertificateTemplate.objects.filter(name="Professional Business").exists():
    print("📝 Creating 'Professional Business' template...")

    business = CertificateTemplate.objects.create(
        name="Professional Business",
        description="Formal business certificate with traditional styling.",
        is_active=True,
        is_default=False,

        orientation="landscape",

        # Colors (Traditional blue and gold)
        primary_color="#1E40AF",  # Dark blue
        secondary_color="#D97706",  # Gold
        text_color="#1F2937",

        title_font_size=38,
        name_font_size=44,
        body_font_size=16,

        title_text="Certificate of Completion",
        congratulations_message="This is to certify that",
        footer_text="This certificate is awarded in recognition of successful course completion and demonstrates professional competency.",

        signature_name="E-USAM Education",
        signature_title="Director of Learning",

        show_qr_code=True,
        show_trophy=True,
        show_badge=True,
        show_seal=True,

        usage_count=0,
    )

    print(f"✅ Created: {business.name}")
    print()

# Final Summary
print("=" * 80)
print("INITIALIZATION COMPLETE")
print("=" * 80)
print()

all_templates = CertificateTemplate.objects.all()
print(f"✅ Total templates: {all_templates.count()}")
print()

print("Available templates:")
for template in all_templates:
    status = "✅ DEFAULT" if template.is_default else "  Available"
    print(f"{status} - {template.name}")
    print(f"         {template.description}")
    print(f"         Color: {template.primary_color} | Orient: {template.orientation} | Used: {template.usage_count}x")
    print()

print("=" * 80)
print("CERTIFICATE SYSTEM READY")
print("=" * 80)
print()
print("✅ Certificate templates configured")
print("✅ Default template active")
print("✅ Fast generation (<5 seconds)")
print("✅ No AI model required")
print("✅ Professional designs available")
print()
print("Next steps:")
print("  1. Test certificate generation in admin panel")
print("  2. Customize colors/text if needed")
print("  3. Upload logo and signature images (optional)")
print("  4. Verify QR codes work correctly")
print()
print("=" * 80)
