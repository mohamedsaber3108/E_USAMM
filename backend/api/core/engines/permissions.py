"""
Permissions Engine - Centralized role-based access control.

Provides a unified permission checking system that all features use.
Extends Django's permission framework with feature-level access rules.
"""

import logging
from .registry import BaseEngine, EngineRegistry
from .event_bus import EventBus

logger = logging.getLogger('engines.permissions')

ROLE_HIERARCHY = {
    'superadmin': 100,
    'admin': 80,
    'instructor': 60,
    'moderator': 40,
    'learner': 20,
    'guest': 0,
}

FEATURE_ACCESS = {
    'course.view': 'guest',
    'course.enroll': 'learner',
    'course.create': 'admin',
    'course.edit': 'instructor',
    'simulation.play': 'learner',
    'simulation.create': 'admin',
    'assessment.take': 'learner',
    'assessment.create': 'instructor',
    'certificate.view': 'learner',
    'certificate.issue': 'instructor',
    'analytics.view_own': 'learner',
    'analytics.view_all': 'admin',
    'content.translate': 'admin',
    'content.publish': 'admin',
    'user.manage': 'admin',
}


class PermissionsEngine(BaseEngine):
    """
    Centralized permission checking for all features.
    """

    name = 'permissions'
    description = 'Role-based access control for all platform features'
    version = '1.0.0'

    def __init__(self):
        self.role_hierarchy = ROLE_HIERARCHY.copy()
        self.feature_access = FEATURE_ACCESS.copy()

    def setup(self):
        EngineRegistry.register(self)

    def get_user_role(self, user) -> str:
        if not user or not user.is_authenticated:
            return 'guest'
        if user.is_superuser:
            return 'superadmin'
        if user.is_staff:
            return 'admin'
        role = getattr(user, 'role', None)
        if role and role in self.role_hierarchy:
            return role
        return 'learner'

    def has_access(self, user, feature: str) -> bool:
        user_role = self.get_user_role(user)
        required_role = self.feature_access.get(feature, 'admin')
        return self.role_hierarchy.get(user_role, 0) >= self.role_hierarchy.get(required_role, 100)

    def register_feature(self, feature: str, min_role: str):
        self.feature_access[feature] = min_role


permissions_engine = PermissionsEngine()
