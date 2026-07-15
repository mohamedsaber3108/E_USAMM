"""
Marketing Models - Brand assets, landing page content, testimonials, and welcome messages
"""

from django.db import models


class BrandAsset(models.Model):
    """Admin-controlled brand assets (logo, favicon, etc.)"""

    ASSET_TYPE_CHOICES = [
        ("logo", "Logo"),
        ("favicon", "Favicon"),
        ("og_image", "Open Graph Image"),
        ("apple_touch_icon", "Apple Touch Icon"),
    ]

    name = models.CharField(max_length=100, help_text="Descriptive name for this asset")
    asset_type = models.CharField(
        max_length=20,
        choices=ASSET_TYPE_CHOICES,
        help_text="Type of brand asset",
    )
    file = models.ImageField(upload_to="brand_assets/", help_text="Upload the asset file")
    is_active = models.BooleanField(default=True, help_text="Only one active asset per type will be served")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["asset_type", "-created_at"]
        verbose_name = "Brand Asset"
        verbose_name_plural = "Brand Assets"
        indexes = [
            models.Index(fields=["asset_type"]),
            models.Index(fields=["is_active"]),
        ]

    def __str__(self):
        return f"{self.get_asset_type_display()} - {self.name}"

    def save(self, *args, **kwargs):
        # Ensure only one active asset per type
        if self.is_active:
            BrandAsset.objects.filter(
                asset_type=self.asset_type,
                is_active=True
            ).exclude(pk=self.pk).update(is_active=False)
        super().save(*args, **kwargs)


class LandingPageContent(models.Model):
    """Admin-controlled landing page content sections"""

    SECTION_CHOICES = [
        ("hero_title", "Hero Title"),
        ("hero_subtitle", "Hero Subtitle"),
        ("stats", "Statistics Section"),
        ("features", "Features Section"),
        ("cta_text", "Call to Action Text"),
        ("footer_text", "Footer Text"),
    ]

    section = models.CharField(
        max_length=50,
        choices=SECTION_CHOICES,
        unique=True,
        help_text="Content section identifier",
    )
    content_en = models.TextField(help_text="Content in English")
    content_ar = models.TextField(blank=True, default="", help_text="Content in Arabic")
    is_active = models.BooleanField(default=True, help_text="Whether this content is displayed")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["section"]
        verbose_name = "Landing Page Content"
        verbose_name_plural = "Landing Page Contents"

    def __str__(self):
        return self.get_section_display()


class Testimonial(models.Model):
    """User testimonials for landing page"""

    name = models.CharField(max_length=100, help_text="Testimonial author name (English)")
    name_ar = models.CharField(max_length=100, blank=True, default="", help_text="Author name in Arabic")
    role = models.CharField(max_length=100, blank=True, default="", help_text="Author role/title (English)")
    role_ar = models.CharField(max_length=100, blank=True, default="", help_text="Author role in Arabic")
    quote = models.TextField(help_text="Testimonial quote (English)")
    quote_ar = models.TextField(blank=True, default="", help_text="Testimonial quote in Arabic")
    avatar_url = models.URLField(blank=True, default="", help_text="URL to author's avatar image")
    is_featured = models.BooleanField(default=False, help_text="Featured testimonials are displayed prominently")
    order = models.PositiveIntegerField(default=0, help_text="Display order (lower = earlier)")
    is_active = models.BooleanField(default=True, help_text="Whether this testimonial is displayed")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["order", "-created_at"]
        verbose_name = "Testimonial"
        verbose_name_plural = "Testimonials"

    def __str__(self):
        return f"{self.name} - {self.quote[:50]}..."


class WelcomeMessage(models.Model):
    """Admin-controlled welcome messages for the assistant widget"""

    CATEGORY_CHOICES = [
        ("welcome", "Welcome"),
        ("funny", "Funny"),
        ("motivational", "Motivational"),
        ("achievement", "Achievement"),
        ("reminder", "Reminder"),
        ("recommendation", "Recommendation"),
        ("daily", "Daily"),
        ("weekend", "Weekend"),
        ("comeback", "Comeback"),
        ("inactive", "Inactive User"),
    ]

    AUDIENCE_CHOICES = [
        ("all", "All Users"),
        ("logged_in", "Logged In Users"),
        ("landing_only", "Landing Page Only"),
        ("new_users", "New Users"),
    ]

    message = models.TextField(help_text="Welcome message in English")
    message_ar = models.TextField(blank=True, help_text="Welcome message in Arabic")

    category = models.CharField(
        max_length=20,
        choices=CATEGORY_CHOICES,
        default="welcome",
        help_text="Type/category of the message",
    )

    audience_filter = models.CharField(
        max_length=20,
        choices=AUDIENCE_CHOICES,
        default="all",
        help_text="Target audience for this message",
    )

    is_enabled = models.BooleanField(default=True, help_text="Whether this message is active")

    display_frequency = models.PositiveIntegerField(
        default=24,
        help_text="Hours between showing this message to the same user",
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Welcome Message"
        verbose_name_plural = "Welcome Messages"
        indexes = [
            models.Index(fields=["category"]),
            models.Index(fields=["audience_filter"]),
            models.Index(fields=["is_enabled"]),
        ]

    def __str__(self):
        return f"[{self.get_category_display()}] {self.message[:50]}..."