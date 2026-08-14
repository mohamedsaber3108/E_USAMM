# Generated data migration to clean up orphaned simulation records

from django.db import migrations


def cleanup_orphaned_records(apps, schema_editor):
    """
    Clean up orphaned SimulationWorld, SimulationTask, and SimulationResult records
    that reference non-existent SimulationSession records.

    This fixes foreign key constraint violations that occur when sessions are deleted
    but related records remain due to missing CASCADE deletes or transaction issues.
    """
    SimulationWorld = apps.get_model('simulations', 'SimulationWorld')
    SimulationTask = apps.get_model('simulations', 'SimulationTask')
    SimulationResult = apps.get_model('simulations', 'SimulationResult')
    SimulationSession = apps.get_model('simulations', 'SimulationSession')

    # Get all valid session IDs
    valid_session_ids = set(SimulationSession.objects.values_list('id', flat=True))

    # Count and delete orphaned worlds
    orphaned_worlds = SimulationWorld.objects.exclude(session_id__in=valid_session_ids)
    world_count = orphaned_worlds.count()
    if world_count > 0:
        print(f"  Deleting {world_count} orphaned SimulationWorld records...")
        orphaned_worlds.delete()

    # Count and delete orphaned tasks
    orphaned_tasks = SimulationTask.objects.exclude(session_id__in=valid_session_ids)
    task_count = orphaned_tasks.count()
    if task_count > 0:
        print(f"  Deleting {task_count} orphaned SimulationTask records...")
        orphaned_tasks.delete()

    # Count and delete orphaned results
    orphaned_results = SimulationResult.objects.exclude(session_id__in=valid_session_ids)
    result_count = orphaned_results.count()
    if result_count > 0:
        print(f"  Deleting {result_count} orphaned SimulationResult records...")
        orphaned_results.delete()

    print(f"  ✓ Cleanup complete: {world_count} worlds, {task_count} tasks, {result_count} results removed")


def reverse_cleanup(apps, schema_editor):
    """Cannot reverse data deletion."""
    pass


class Migration(migrations.Migration):

    dependencies = [
        ('simulations', '0007_rename_sim_feed_resolved_idx_simulations_simulat_ad3cde_idx_and_more'),
    ]

    operations = [
        migrations.RunPython(cleanup_orphaned_records, reverse_cleanup),
    ]
