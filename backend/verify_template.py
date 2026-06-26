#!/usr/bin/env python
"""Verify default certificate template exists."""

import os
import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.dev")
django.setup()

from api.courses.models import CertificateTemplate

template = CertificateTemplate.objects.filter(is_default=True).first()
if template:
    print(f"✓ Default template found: {template.name}")
    print(f"  - is_active: {template.is_active}")
    print(f"  - orientation: {template.orientation}")
    print(f"  - primary_color: {template.primary_color}")
else:
    print("✗ No default template found!")
    # Try to create one
    template, created = CertificateTemplate.objects.get_or_create(
        name="Default E-USAM Certificate",
        defaults={
            "is_default": True,
            "is_active": True,
            "orientation": "landscape",
            "primary_color": "#1a365d",
            "secondary_color": "#2c5282",
            "accent_color": "#ed8936",
            "text_color": "#1a202c",
            "title_text": "Certificate of Completion",
            "subtitle_text": "This is to certify that",
            "completion_text": "has successfully completed the course",
            "signature_text": "E-USAM Team",
        },
    )
    if created:
        print(f"✓ Created default template: {template.name}")
    else:
        print(f"✓ Template exists: {template.name}")
