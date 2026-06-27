from django.db import models
import secrets
import string


class TimeStampedModel(models.Model):
    """
    Abstract model that adds created_at and updated_at fields
    """

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class GmailAccount(TimeStampedModel):
    """
    Model for managing multiple Gmail OAuth2 accounts.
    Supports account rotation for sending emails.
    """

    name = models.CharField(
        max_length=100,
        help_text="Friendly name for this email account"
    )
    email = models.EmailField(
        unique=True,
        help_text="Gmail address for sending emails"
    )
    credentials_file = models.CharField(
        max_length=255,
        default="gmail_credentials.json",
        help_text="Path to OAuth2 credentials JSON file"
    )
    is_active = models.BooleanField(
        default=True,
        help_text="Whether this account is active for sending"
    )
    is_primary = models.BooleanField(
        default=False,
        help_text="Primary account used by default"
    )
    daily_send_limit = models.PositiveIntegerField(
        default=500,
        help_text="Maximum emails per day (Gmail limit)"
    )
    sent_today = models.PositiveIntegerField(
        default=0,
        help_text="Number of emails sent today"
    )
    last_sent_date = models.DateField(
        null=True,
        blank=True,
        help_text="Date of last email sent (for reset)"
    )
    last_used = models.DateTimeField(
        null=True,
        blank=True,
        help_text="When this account was last used"
    )
    notes = models.TextField(
        blank=True,
        help_text="Admin notes for this account"
    )

    class Meta:
        ordering = ["-is_primary", "-is_active", "name"]
        verbose_name = "Gmail Account"
        verbose_name_plural = "Gmail Accounts"

    def __str__(self):
        status = "✓" if self.is_active else "✗"
        primary = " (Primary)" if self.is_primary else ""
        return f"{status} {self.name} <{self.email}>{primary}"

    def can_send(self) -> bool:
        """Check if this account can send emails today."""
        if not self.is_active:
            return False
        
        # Reset counter if it's a new day
        from django.utils import timezone
        today = timezone.now().date()
        if self.last_sent_date != today:
            self.sent_today = 0
            self.last_sent_date = today
            self.save(update_fields=["sent_today", "last_sent_date"])
        
        return self.sent_today < self.daily_send_limit

    def increment_sent(self):
        """Increment the sent counter after sending an email."""
        from django.utils import timezone
        now = timezone.now()
        today = now.date()
        
        if self.last_sent_date != today:
            self.sent_today = 1
            self.last_sent_date = today
        else:
            self.sent_today += 1
        
        self.last_used = now
        self.save(update_fields=["sent_today", "last_sent_date", "last_used"])

    @classmethod
    def get_available_account(cls):
        """
        Get the next available account for sending.
        Uses round-robin rotation among active accounts.
        """
        from django.utils import timezone
        
        # Get all active accounts that can send
        accounts = cls.objects.filter(is_active=True)
        
        # Find accounts that haven't hit their daily limit
        available = [acc for acc in accounts if acc.can_send()]
        
        if not available:
            return None
        
        # Prefer primary account first, then round-robin by last_used
        primary = next((a for a in available if a.is_primary), None)
        if primary and primary.can_send():
            return primary
        
        # Otherwise return least recently used
        return min(available, key=lambda x: x.last_used or x.created_at)

    @classmethod
    def reset_daily_counters(cls):
        """Reset all daily sent counters (call via cron job at midnight)."""
        from django.utils import timezone
        today = timezone.now().date()
        cls.objects.filter(last_sent_date__lt=today).update(
            sent_today=0,
            last_sent_date=today
        )
