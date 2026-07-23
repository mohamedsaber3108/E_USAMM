#!/usr/bin/env python
"""
Link missing AI configs to templates.
Run: python manage.py shell < link_missing_ai_configs.py
"""

from api.simulations.models import SimulationTemplate, SimulationAIConfig

# Mapping of domain slugs to AI config domain names
mappings = {
    'business': 'business',
    'marketing': 'marketing',
    'project-management': 'project_management',
    'human-resources': 'human_resources',
    'ux-ui-design': 'ux_ui_design',
}

templates = SimulationTemplate.objects.filter(simulation_mode='dynamic', ai_config__isnull=True)
print(f"Found {templates.count()} templates without AI config\n")

for template in templates:
    domain_slug = template.domain.slug if template.domain else None

    if not domain_slug:
        print(f"✗ {template.title}: No domain")
        continue

    # Try direct mapping first
    ai_domain = mappings.get(domain_slug, domain_slug.replace('-', '_'))

    config = SimulationAIConfig.objects.filter(domain=ai_domain).first()

    if not config:
        # Try other variations
        for attempt in [domain_slug, domain_slug.replace('-', '_'), domain_slug.split('-')[0]]:
            config = SimulationAIConfig.objects.filter(domain=attempt).first()
            if config:
                break

    if config:
        template.ai_config = config
        template.save()
        print(f"✓ {template.title} → {config.domain}")
    else:
        print(f"✗ {template.title}: No AI config found for '{domain_slug}'")

print("\nDone!")
