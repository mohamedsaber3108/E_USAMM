"""
Create the platform's standard Django Groups with sensible permission
assignments.  Safe to run repeatedly — existing groups are updated, never
duplicated.

Usage::

    python manage.py setup_groups          # create/update all groups
    python manage.py setup_groups --dry-run  # preview only
"""

from django.core.management.base import BaseCommand
from django.contrib.auth.models import Group, Permission
from django.contrib.contenttypes.models import ContentType


# Maps group name → list of (app_label, codename) permissions.
# Permissions are additive; staff/superuser flags are NOT touched.
GROUP_PERMISSIONS = {
    'Super Admin': [
        # Full access — relies on is_superuser, permissions are symbolic
    ],
    'Instructor': [
        ('courses', 'view_course'),
        ('courses', 'change_course'),
        ('courses', 'add_course'),
        ('courses', 'view_card'),
        ('courses', 'add_card'),
        ('courses', 'change_card'),
        ('courses', 'view_courseenrollment'),
        ('courses', 'view_coursereview'),
        ('simulations', 'view_simulationtemplate'),
    ],
    'Content Manager': [
        ('courses', 'view_course'),
        ('courses', 'change_course'),
        ('courses', 'add_course'),
        ('courses', 'delete_course'),
        ('courses', 'view_card'),
        ('courses', 'add_card'),
        ('courses', 'change_card'),
        ('courses', 'delete_card'),
        ('courses', 'view_coursecategory'),
        ('courses', 'change_coursecategory'),
        ('translation', 'view_translationglossary'),
        ('translation', 'add_translationglossary'),
        ('translation', 'change_translationglossary'),
        ('translation', 'delete_translationglossary'),
    ],
    'Reviewer': [
        ('courses', 'view_course'),
        ('courses', 'view_certificate'),
        ('courses', 'change_certificate'),
        ('courses', 'view_courseenrollment'),
        ('courses', 'view_coursereview'),
    ],
    'Support': [
        ('notifications', 'view_notification'),
        ('notifications', 'add_notification'),
        ('notifications', 'change_notification'),
        ('notifications', 'view_emaillog'),
        ('courses', 'view_courseenrollment'),
        ('users', 'view_user'),
    ],
    'Analyst': [
        ('courses', 'view_course'),
        ('courses', 'view_courseenrollment'),
        ('courses', 'view_coursereview'),
        ('simulations', 'view_simulationtemplate'),
        ('simulations', 'view_simulationsession'),
        ('users', 'view_user'),
    ],
    'Moderator': [
        ('courses', 'view_course'),
        ('courses', 'view_coursereview'),
        ('courses', 'change_coursereview'),
        ('courses', 'delete_coursereview'),
    ],
}


class Command(BaseCommand):
    help = 'Create or update platform groups with standard permission assignments.'

    def add_arguments(self, parser):
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Preview changes without writing to the database.',
        )

    def handle(self, *args, **options):
        dry_run = options['dry_run']
        prefix = '[DRY RUN] ' if dry_run else ''

        for group_name, perm_specs in GROUP_PERMISSIONS.items():
            if dry_run:
                self.stdout.write(f'{prefix}Would create/update group: {group_name}')
            else:
                group, created = Group.objects.get_or_create(name=group_name)
                verb = 'Created' if created else 'Updated'
                self.stdout.write(f'{prefix}{verb} group: {group_name}')

            perms_to_assign = []
            for app_label, codename in perm_specs:
                try:
                    perm = Permission.objects.get(
                        content_type__app_label=app_label,
                        codename=codename,
                    )
                    perms_to_assign.append(perm)
                    if dry_run:
                        self.stdout.write(f'  {prefix}  + {app_label}.{codename}')
                except Permission.DoesNotExist:
                    self.stderr.write(
                        self.style.WARNING(f'  {prefix}  ? {app_label}.{codename} — permission not found, skipping')
                    )

            if not dry_run:
                group.permissions.set(perms_to_assign)
                self.stdout.write(f'  Assigned {len(perms_to_assign)} permissions')

        self.stdout.write(self.style.SUCCESS(
            f'\n{prefix}Done. {len(GROUP_PERMISSIONS)} groups processed.'
        ))
