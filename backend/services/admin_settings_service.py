"""
Admin Settings Service - Manage Admin AI Preferences

Stores admin preferences like:
- Auto/Manual publishing mode
- Default difficulty levels
- Auto-generate roadmap courses
- Bundle synchronization settings
"""

from typing import Dict, Optional
from django.core.cache import cache
import logging

logger = logging.getLogger(__name__)


class AdminSettingsService:
    """Service for managing admin AI settings."""

    CACHE_PREFIX = "admin_ai_settings:"
    CACHE_TIMEOUT = 86400  # 24 hours

    DEFAULT_SETTINGS = {
        "publish_mode": "manual",  # "manual" or "auto"
        "default_difficulty": "beginner",
        "auto_generate_roadmap_courses": False,
        "auto_sync_bundles": False,
        "min_cards_per_course": 35,
        "default_card_count": 35,
    }

    def get_settings(self, user_id: int = None) -> Dict:
        """
        Get admin settings for a user.

        Args:
            user_id: Optional user ID (defaults to global settings)

        Returns:
            Dict of settings
        """
        cache_key = f"{self.CACHE_PREFIX}{user_id or 'global'}"

        settings = cache.get(cache_key)

        if settings is None:
            # Load from database or use defaults
            settings = self._load_settings_from_db(user_id)
            if settings is None:
                settings = self.DEFAULT_SETTINGS.copy()

            cache.set(cache_key, settings, self.CACHE_TIMEOUT)

        return settings

    def update_setting(self, key: str, value, user_id: int = None) -> bool:
        """
        Update a single setting.

        Args:
            key: Setting key
            value: New value
            user_id: Optional user ID

        Returns:
            True if successful
        """
        settings = self.get_settings(user_id)
        settings[key] = value

        cache_key = f"{self.CACHE_PREFIX}{user_id or 'global'}"
        cache.set(cache_key, settings, self.CACHE_TIMEOUT)

        # Persist to database
        self._save_settings_to_db(settings, user_id)

        logger.info(f"Updated setting {key}={value} for user {user_id or 'global'}")

        return True

    def get_publish_mode(self, user_id: int = None) -> str:
        """Get publish mode (auto/manual)."""
        settings = self.get_settings(user_id)
        return settings.get("publish_mode", "manual")

    def set_publish_mode(self, mode: str, user_id: int = None) -> bool:
        """Set publish mode."""
        if mode not in ["auto", "manual"]:
            raise ValueError("Publish mode must be 'auto' or 'manual'")

        return self.update_setting("publish_mode", mode, user_id)

    def is_auto_publish(self, user_id: int = None) -> bool:
        """Check if auto-publish is enabled."""
        return self.get_publish_mode(user_id) == "auto"

    def _load_settings_from_db(self, user_id: int = None) -> Optional[Dict]:
        """Load settings from PlatformSettings model."""
        try:
            from api.core.models import PlatformSettings
            ps = PlatformSettings.objects.first()
            if ps is None:
                return None
            return {
                "publish_mode": "auto" if ps.auto_publish else "manual",
                "default_difficulty": "beginner",
                "auto_generate_roadmap_courses": ps.course_generation_mode == "automatic",
                "auto_sync_bundles": False,
                "min_cards_per_course": 35,
                "default_card_count": 35,
            }
        except Exception as e:
            logger.warning(f"Failed to load settings from DB: {e}")
            return None

    def _save_settings_to_db(self, settings: Dict, user_id: int = None):
        """Save settings to PlatformSettings model."""
        try:
            from api.core.models import PlatformSettings
            ps, _ = PlatformSettings.objects.get_or_create(pk=1)
            ps.auto_publish = settings.get("publish_mode") == "auto"
            if settings.get("auto_generate_roadmap_courses"):
                ps.course_generation_mode = "automatic"
            else:
                ps.course_generation_mode = "manual"
            ps.save()
        except Exception as e:
            logger.warning(f"Failed to save settings to DB: {e}")


# Singleton
_admin_settings_service = None


def get_admin_settings_service() -> AdminSettingsService:
    """Get singleton instance of Admin Settings Service."""
    global _admin_settings_service
    if _admin_settings_service is None:
        _admin_settings_service = AdminSettingsService()
    return _admin_settings_service
