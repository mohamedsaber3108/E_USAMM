"""P25-A0 scenario spec store (ADR-P25-001). Additive. Read only when SIM_DB_SPECS_ENABLED."""
import hashlib
import json

from django.db import models


def spec_checksum(spec):
    """sha256 of the canonical JSON of a spec."""
    return hashlib.sha256(json.dumps(spec, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


class ScenarioSpec(models.Model):
    DRAFT = 'draft'
    PUBLISHED = 'published'
    STATUS_CHOICES = [(DRAFT, 'Draft'), (PUBLISHED, 'Published')]

    scenario = models.CharField(max_length=64, db_index=True)
    version = models.PositiveIntegerField(default=1)
    status = models.CharField(max_length=12, choices=STATUS_CHOICES, default=DRAFT)
    kind = models.CharField(max_length=64, blank=True, default='')
    locale = models.CharField(max_length=8, blank=True, default='all')
    spec = models.JSONField()
    checksum = models.CharField(max_length=64, blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['scenario', '-version']
        constraints = [
            models.UniqueConstraint(fields=['scenario', 'version', 'locale'], name='uniq_scenariospec_ver_locale'),
        ]

    def save(self, *args, **kwargs):
        self.checksum = spec_checksum(self.spec)
        from .publish_gate import enforce_on_save  # P25-A5-T3; lazy: avoids an import cycle
        enforce_on_save(self)
        super().save(*args, **kwargs)

    def __str__(self):
        return f'{self.scenario} v{self.version} [{self.status}]'
