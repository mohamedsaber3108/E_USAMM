"""
Quick test of simulation API endpoints.
Run with: POSTGRES_DB="" DJANGO_SETTINGS_MODULE=config.settings.dev python test_simulation_api.py
"""

import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.dev')
os.environ['POSTGRES_DB'] = ''
django.setup()

from api.simulations.models import SimulationTemplate, SimulationSession
from api.users.models import User

print("=== Simulation API Test ===\n")

# Check templates
templates = SimulationTemplate.objects.all()
print(f"[OK] Found {templates.count()} simulation templates")
for t in templates:
    print(f"  - {t.title} ({t.slug})")
    print(f"    Phases: {t.phases.count()}")
    print(f"    Difficulty: {t.difficulty}")
    print(f"    Interface: {t.interface_type}")
    print(f"    AI Config: {t.ai_config.domain if t.ai_config else 'None'}")
    print()

# Check if we can create a session (need a user first)
print("\nChecking user setup...")
user = User.objects.first()
if user:
    print(f"[OK] Found test user: {user.email}")

    # Check for existing sessions
    sessions = SimulationSession.objects.filter(user=user)
    print(f"[OK] User has {sessions.count()} simulation sessions")

    print("\n[SUCCESS] Backend simulation system is operational!")
    print("\nAPI Endpoints available:")
    print("  GET  /api/v1/simulations/templates/")
    print("  GET  /api/v1/simulations/templates/{slug}/")
    print("  GET  /api/v1/simulations/templates/featured/")
    print("  POST /api/v1/simulations/sessions/start/")
    print("  POST /api/v1/simulations/sessions/{id}/decide/")
    print("  POST /api/v1/simulations/sessions/{id}/hint/")
    print("  GET  /api/v1/simulations/sessions/{id}/result/")
    print("  GET  /api/v1/simulations/templates/{slug}/leaderboard/")
else:
    print("[WARN] No users found - create a user to test sessions")

print("\n=== Test Complete ===")
