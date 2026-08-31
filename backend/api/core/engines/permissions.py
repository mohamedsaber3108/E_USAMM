"""
Permissions Engine - Centralized role-based access control.

Uses real Django Groups for role resolution instead of a fictional
``user.role`` attribute.  The hierarchy maps group names to numeric
levels so that ``has_access`` can compare a user's highest group
against a feature's minimum requirement.
"""

import logging
from .registry import BaseEngine, EngineRegistry

logger = logging.getLogger('engines.permissions')

ROLE_HIERARCHY = {
    'Super Admin': 100,
    'admin': 80,
    'Instructor': 60,
    'Content Manager': 55,
    'Reviewer': 50,
    'Moderator': 40,
    'Analyst': 35,
    'Support': 30,
    'learner': 20,
    'guest': 0,
}

FEATURE_ACCESS = {
    'course.view': 'guest',
    'course.enroll': 'learner',
    'course.create': 'admin',
    'course.edit': 'Instructor',
    'simulation.play': 'learner',
    'simulation.create': 'admin',
    'assessment.take': 'learner',
    'assessment.create': 'Instructor',
    'certificate.view': 'learner',
    'certificate.issue': 'Instructor',
    'certificate.review': 'Reviewer',
    'analytics.view_own': 'learner',
    'analytics.view_all': 'Analyst',
    'content.translate': 'Content Manager',
    'content.publish': 'Content Manager',
    'notification.manage': 'Support',
    'user.manage': 'admin',
}


class PermissionsEngine(BaseEngine):

    name = 'permissions'
    description = 'Role-based access control for all platform features'
    version = '2.0.0'

    def __init__(self):
        self.role_hierarchy = ROLE_HIERARCHY.copy()
        self.feature_access = FEATURE_ACCESS.copy()

    def setup(self):
        EngineRegistry.register(self)

    def get_user_role(self, user) -> str:
        if not user or not user.is_authenticated:
            return 'guest'
        if user.is_superuser:
            return 'Super Admin'
        if user.is_staff:
            return 'admin'
        group_names = set(user.groups.values_list('name', flat=True))
        best_role = 'learner'
        best_level = self.role_hierarchy.get('learner', 0)
        for name in group_names:
            level = self.role_hierarchy.get(name, 0)
            if level > best_level:
                best_role = name
                best_level = level
        return best_role

    def has_access(self, user, feature: str) -> bool:
        user_role = self.get_user_role(user)
        required_role = self.feature_access.get(feature, 'admin')
        return self.role_hierarchy.get(user_role, 0) >= self.role_hierarchy.get(required_role, 100)

    def is_in_group(self, user, group_name: str) -> bool:
        if not user or not user.is_authenticated:
            return False
        return user.groups.filter(name=group_name).exists()

    def register_feature(self, feature: str, min_role: str):
        self.feature_access[feature] = min_role


permissions_engine = PermissionsEngine()
