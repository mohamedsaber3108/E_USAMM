"""
Script to create simulation tables directly in SQLite database.
Run with: POSTGRES_DB="" python create_simulation_tables.py
"""

import os
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.dev')
os.environ['POSTGRES_DB'] = ''  # Force SQLite
django.setup()

from django.db import connection

# Create tables
with connection.schema_editor() as schema_editor:
    from api.simulations.models import (
        SimulationAIConfig,
        SimulationTemplate,
        SimulationPhase,
        SimulationSession,
        SimulationResult
    )

    print("Creating SimulationAIConfig table...")
    schema_editor.create_model(SimulationAIConfig)

    print("Creating SimulationTemplate table...")
    schema_editor.create_model(SimulationTemplate)

    print("Creating SimulationPhase table...")
    schema_editor.create_model(SimulationPhase)

    print("Creating SimulationSession table...")
    schema_editor.create_model(SimulationSession)

    print("Creating SimulationResult table...")
    schema_editor.create_model(SimulationResult)

print("\n✅ All simulation tables created successfully!")
print("Next: Run seed_simulation_data.py to add initial AI configs")
