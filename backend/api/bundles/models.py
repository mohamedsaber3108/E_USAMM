"""
Bundle Models - E-USAM Platform

Supports course bundles with simulations and career journeys.
"""

import logging
from django.db import models
from django.contrib.auth import get_user_model
from django.utils.text import slugify

User = get_user_model()


class Bundle(models.Model):
    """
    A bundle of courses, simulations, and career journeys.
    
    Bundles provide discounted packages for learners.
    """
    
    BUNDLE_TYPES = [
        ('course_pack', 'Course Pack'),
        ('simulation_pack', 'Simulation Pack'),
        ('career_bundle', 'Career Bundle'),
        ('complete_pack', 'Complete Pack'),
    ]
    
    PRICING_TYPES = [
        ('one_time', 'One-Time Purchase'),
        ('subscription', 'Subscription Only'),
        ('both', 'Purchase or Subscribe'),
    ]
    
    # Basic Information
    name = models.CharField(max_length=200)
    name_ar = models.CharField(max_length=200, blank=True)
    slug = models.SlugField(unique=True, max_length=200)
    description = models.TextField()
    description_ar = models.TextField(blank=True)
    thumbnail = models.ImageField(
        upload_to='bundles/thumbnails/',
        null=True,
        blank=True
    )
    
    # Classification
    bundle_type = models.CharField(
        max_length=20,
        choices=BUNDLE_TYPES,
        default='course_pack'
    )
    domain = models.ForeignKey(
        'courses.Domain',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='bundles'
    )
    
    # Content
    courses = models.ManyToManyField(
        'courses.Course',
        blank=True,
        related_name='bundle_packages',
        help_text='Courses included in this bundle'
    )
    simulations = models.ManyToManyField(
        'simulations.SimulationTemplate',
        blank=True,
        related_name='bundle_packages',
        help_text='Simulations included in this bundle'
    )
    career_journeys = models.ManyToManyField(
        'simulations.CareerJourney',
        blank=True,
        related_name='bundle_packages',
        help_text='Career journeys included in this bundle'
    )
    
    # Pricing
    pricing_type = models.CharField(
        max_length=20,
        choices=PRICING_TYPES,
        default='one_time'
    )
    price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0.00
    )
    original_price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0.00,
        help_text='Original price before discount'
    )
    discount_percentage = models.PositiveIntegerField(
        default=0,
        help_text='Discount percentage (0-100)'
    )
    currency = models.CharField(
        max_length=3,
        choices=[('EGP', 'Egyptian Pound'), ('USD', 'US Dollar')],
        default='EGP'
    )
    
    # Features
    features = models.JSONField(
        default=list,
        blank=True,
        help_text='List of bundle features'
    )
    
    # Status
    is_active = models.BooleanField(default=True)
    is_featured = models.BooleanField(default=False)
    is_popular = models.BooleanField(default=False)
    
    # Statistics
    total_courses = models.PositiveIntegerField(default=0)
    total_simulations = models.PositiveIntegerField(default=0)
    total_career_journeys = models.PositiveIntegerField(default=0)
    total_value = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0.00
    )
    purchase_count = models.PositiveIntegerField(default=0)
    
    # Timing
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-is_featured', '-is_popular', '-created_at']
        verbose_name = 'Bundle'
        verbose_name_plural = 'Bundles'
        indexes = [
            models.Index(fields=['slug']),
            models.Index(fields=['is_active', 'is_featured']),
            models.Index(fields=['domain', 'bundle_type']),
        ]
    
    def __str__(self):
        return self.name
    
    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        
        # Calculate totals
        self.total_courses = self.courses.count()
        self.total_simulations = self.simulations.count()
        self.total_career_journeys = self.career_journeys.count()
        
        # Calculate total value
        course_value = sum(c.price for c in self.courses.all())
        simulation_value = sum(s.xp_reward for s in self.simulations.all()) * 0.1  # Estimate
        self.total_value = course_value + simulation_value
        
        super().save(*args, **kwargs)
    
    def get_discounted_price(self):
        """Calculate the discounted price"""
        if self.discount_percentage > 0:
            return self.price * (1 - self.discount_percentage / 100)
        return self.price
    
    def get_savings(self):
        """Calculate the savings amount"""
        return self.total_value - self.get_discounted_price()
    
    def get_savings_percentage(self):
        """Calculate the savings percentage"""
        if self.total_value > 0:
            return int((self.get_savings() / self.total_value) * 100)
        return 0


class UserBundle(models.Model):
    """
    A user's purchased bundle with progress tracking.
    """
    
    STATUS_CHOICES = [
        ('active', 'Active'),
        ('completed', 'Completed'),
        ('expired', 'Expired'),
        ('cancelled', 'Cancelled'),
    ]
    
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='bundles'
    )
    bundle = models.ForeignKey(
        Bundle,
        on_delete=models.CASCADE,
        related_name='user_bundles'
    )
    
    # Purchase Information
    purchase_date = models.DateTimeField(auto_now_add=True)
    expiry_date = models.DateTimeField(
        null=True,
        blank=True,
        help_text='Subscription expiry date'
    )
    payment_reference = models.CharField(
        max_length=200,
        blank=True,
        help_text='Payment reference ID'
    )
    
    # RQ-104c r2: set only when staff grant the bundle (admin or staff API). Learner-made rows keep it empty.
    granted_by = models.ForeignKey(
        User,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='+',
        help_text='Staff member who granted this bundle by hand'
    )

    # Progress
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='active'
    )
    progress_percentage = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=0.00
    )
    
    # Completed content tracking
    completed_courses = models.JSONField(
        default=list,
        blank=True,
        help_text='[{"course_id": 1, "completed_at": "2024-01-15"}]'
    )
    completed_simulations = models.JSONField(
        default=list,
        blank=True,
        help_text='[{"simulation_id": 1, "completed_at": "2024-01-15", "score": 85}]'
    )
    completed_journeys = models.JSONField(
        default=list,
        blank=True,
        help_text='[{"journey_id": 1, "completed_at": "2024-01-15"}]'
    )
    
    # XP and Rewards
    total_xp_earned = models.PositiveIntegerField(default=0)
    badges_earned = models.JSONField(default=list, blank=True)
    
    # Timing
    started_at = models.DateTimeField(auto_now_add=True)
    last_activity_at = models.DateTimeField(auto_now=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        ordering = ['-purchase_date']
        verbose_name = 'User Bundle'
        verbose_name_plural = 'User Bundles'
        unique_together = ['user', 'bundle']
        indexes = [
            models.Index(fields=['user', 'status']),
            models.Index(fields=['bundle', 'status']),
        ]
    
    def __str__(self):
        return f"{self.user.email} - {self.bundle.name}"
    
    def update_progress(self):
        """Recalculate progress based on completed content"""
        total_items = (
            self.bundle.total_courses +
            self.bundle.total_simulations +
            self.bundle.total_career_journeys
        )
        
        if total_items == 0:
            self.progress_percentage = 0
            self.save(update_fields=['progress_percentage'])
            return
        
        completed_count = (
            len(self.completed_courses) +
            len(self.completed_simulations) +
            len(self.completed_journeys)
        )
        
        self.progress_percentage = (completed_count / total_items) * 100

        was_completed = self.status == 'completed'
        if self.progress_percentage >= 100 and self.status != 'completed':
            self.status = 'completed'
            self.completed_at = models.functions.Now()

        self.save(update_fields=['progress_percentage', 'status', 'completed_at'])

        # Emit event if just completed
        if not was_completed and self.status == 'completed':
            try:
                from api.core.engines.event_bus import EventBus
                EventBus.emit('bundle.completed', event_type='bundle.completed', user=self.user, bundle=self.bundle, user_bundle=self, bundle_title=self.bundle.title, bundle_type='curated')
            except Exception:
                logging.getLogger(__name__).debug("ignored error", exc_info=True)  # EDU-SEC-11: was a silent pass
    
    def mark_course_completed(self, course_id: int):
        """Mark a course as completed"""
        from django.utils import timezone
        
        completed = self.completed_courses.copy()
        if not any(c.get('course_id') == course_id for c in completed):
            completed.append({
                'course_id': course_id,
                'completed_at': timezone.now().isoformat()
            })
            self.completed_courses = completed
            self.total_xp_earned += 100  # XP for course completion
            self.update_progress()
    
    def mark_simulation_completed(self, simulation_id: int, score: int):
        """Mark a simulation as completed"""
        from django.utils import timezone
        
        completed = self.completed_simulations.copy()
        if not any(s.get('simulation_id') == simulation_id for s in completed):
            completed.append({
                'simulation_id': simulation_id,
                'completed_at': timezone.now().isoformat(),
                'score': score
            })
            self.completed_simulations = completed
            self.total_xp_earned += int(score * 0.1)  # 10% of score as XP
            self.update_progress()
    
    def mark_journey_completed(self, journey_id: int):
        """Mark a career journey as completed"""
        from django.utils import timezone
        
        completed = self.completed_journeys.copy()
        if not any(j.get('journey_id') == journey_id for j in completed):
            completed.append({
                'journey_id': journey_id,
                'completed_at': timezone.now().isoformat()
            })
            self.completed_journeys = completed
            self.total_xp_earned += 500  # XP for journey completion
            self.update_progress()


class BundleFeature(models.Model):
    """
    Features included in a bundle.
    """
    
    bundle = models.ForeignKey(
        Bundle,
        on_delete=models.CASCADE,
        related_name='features_list'
    )
    
    title = models.CharField(max_length=100)
    title_ar = models.CharField(max_length=100, blank=True)
    description = models.TextField(blank=True)
    description_ar = models.TextField(blank=True)
    icon = models.CharField(max_length=50, blank=True)
    
    order = models.PositiveSmallIntegerField(default=0)
    
    class Meta:
        ordering = ['order']
        verbose_name = 'Bundle Feature'
        verbose_name_plural = 'Bundle Features'
    
    def __str__(self):
        return f"{self.bundle.name} - {self.title}"


class BundlePromotion(models.Model):
    """
    Promotional discounts for bundles.
    """
    
    PROMOTION_TYPES = [
        ('percentage', 'Percentage Discount'),
        ('fixed', 'Fixed Amount Discount'),
        ('buy_one_get_one', 'Buy One Get One'),
    ]
    
    BUNDLE_TYPES = [
        ('all', 'All Bundles'),
        ('specific', 'Specific Bundles'),
    ]
    
    name = models.CharField(max_length=200)
    name_ar = models.CharField(max_length=200, blank=True)
    
    # Promotion Type
    promotion_type = models.CharField(
        max_length=20,
        choices=PROMOTION_TYPES,
        default='percentage'
    )
    discount_value = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=0.00,
        help_text='Percentage (10) or fixed amount (100)'
    )
    
    # Scope
    bundle_type = models.CharField(
        max_length=20,
        choices=BUNDLE_TYPES,
        default='all'
    )
    specific_bundles = models.ManyToManyField(
        Bundle,
        blank=True,
        related_name='promotions',
        help_text='Specific bundles for this promotion'
    )
    
    # Timing
    start_date = models.DateTimeField()
    end_date = models.DateTimeField()
    
    # Usage Limits
    max_uses = models.PositiveIntegerField(
        null=True,
        blank=True,
        help_text='Maximum number of uses (null = unlimited)'
    )
    uses_count = models.PositiveIntegerField(default=0)
    
    # Status
    is_active = models.BooleanField(default=True)
    
    # Code (for coupon-style promotions)
    code = models.CharField(
        max_length=50,
        blank=True,
        unique=True,
        help_text='Promo code for this promotion'
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-start_date']
        verbose_name = 'Bundle Promotion'
        verbose_name_plural = 'Bundle Promotions'
        indexes = [
            models.Index(fields=['is_active', 'start_date', 'end_date']),
            models.Index(fields=['code']),
        ]
    
    def __str__(self):
        return f"{self.name} ({self.get_promotion_type_display()})"
    
    def is_valid(self):
        """Check if the promotion is currently valid"""
        from django.utils import timezone
        
        if not self.is_active:
            return False
        
        now = timezone.now()
        if now < self.start_date or now > self.end_date:
            return False
        
        if self.max_uses and self.uses_count >= self.max_uses:
            return False
        
        return True
    
    # Counting is done only by api.bundles.redemption (one atomic UPDATE when
    # the order is paid). There is deliberately no read-then-save counter here.


class PromotionRedemption(models.Model):
    """
    One counted use of a promotion by one user, tied to the paid order.
    Unique (user, promotion): a user can use a code once. `reversed` is set when
    the order is refunded; the row stays as the audit trail and still blocks reuse.
    """

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='promotion_redemptions')
    promotion = models.ForeignKey(BundlePromotion, on_delete=models.CASCADE, related_name='redemptions')
    order = models.OneToOneField(
        'payments.Order',
        on_delete=models.CASCADE,
        related_name='promotion_redemption',
    )
    reversed = models.BooleanField(default=False)
    reversed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Promotion Redemption'
        verbose_name_plural = 'Promotion Redemptions'
        constraints = [
            models.UniqueConstraint(fields=['user', 'promotion'], name='uniq_promotion_redemption_user_promo'),
        ]

    def __str__(self):
        return f"{self.user_id} used promotion {self.promotion_id} (order {self.order_id})"