import os
import django
import random

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.base')
django.setup()

from api.simulations.models import SimulationTemplate
from api.courses.models import Domain

print("\n🎯 RANDOM SIMULATION SAMPLE FOR QUALITY AUDIT\n")

all_simulations = []

for domain in Domain.objects.all()[:10]:
    sims = list(SimulationTemplate.objects.filter(domain=domain, is_active=True))
    sample = random.sample(sims, min(3, len(sims)))
    
    print(f"\n{'='*70}")
    print(f"{domain.name.upper()}")
    print(f"{'='*70}")
    
    for sim in sample:
        all_simulations.append(sim)
        print(f"\nSimulation ID: {sim.id}")
        print(f"Title: {sim.title}")
        print(f"Slug: {sim.slug}")
        print(f"Difficulty: {sim.difficulty}")
        print(f"Type: {sim.experience_type}")
        print(f"Estimated Minutes: {sim.estimated_minutes}")
        print(f"Description: {sim.description[:200]}...")

print(f"\n{'='*70}")
print(f"TOTAL SIMULATIONS SELECTED: {len(all_simulations)}")
print(f"{'='*70}")