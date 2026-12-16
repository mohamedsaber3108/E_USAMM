import uuid

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class AIProbeDay(models.Model):
    """Real AI probe calls made on one UTC day. Keeps the daily cap across cache flushes."""

    day = models.DateField(unique=True)
    calls = models.PositiveIntegerField(default=0)

    class Meta:
        app_label = "admin_ai"

    def __str__(self):
        return f"{self.day}: {self.calls}"


class AIUsageDay(models.Model):
    """Real AI model calls on one UTC day. user_id 0 = all users; other rows are per user (T-05c)."""

    day = models.DateField()
    user_id = models.PositiveBigIntegerField(default=0)
    calls = models.PositiveIntegerField(default=0)

    class Meta:
        app_label = "admin_ai"
        constraints = [models.UniqueConstraint(fields=["day", "user_id"], name="ai_usage_day_user_uniq")]

    def __str__(self):
        return f"{self.day} user {self.user_id}: {self.calls}"


class BackupRecord(models.Model):
    """T-11a: one backup or one restore test, entered by a superuser. Holds no secrets."""

    KIND_BACKUP = "backup"
    KIND_RESTORE_TEST = "restore_test"
    KIND_CHOICES = [(KIND_BACKUP, "Backup"), (KIND_RESTORE_TEST, "Restore test")]

    kind = models.CharField(max_length=20, choices=KIND_CHOICES)
    happened_at = models.DateTimeField()
    ok = models.BooleanField(default=True)
    note = models.CharField(
        max_length=200, blank=True, help_text="Short plain note. Never put passwords, keys or paths to secrets here."
    )
    recorded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        app_label = "admin_ai"
        ordering = ["-happened_at"]
        indexes = [models.Index(fields=["kind", "-happened_at"], name="admin_ai_backup_kind_at")]

    def __str__(self):
        return f"{self.kind} {self.happened_at:%Y-%m-%d} ok={self.ok}"


class FeatureFlag(models.Model):
    """T-11c: on or off for one module, set by a superuser with a reason. Missing row = default."""

    key = models.CharField(max_length=50, unique=True)
    enabled = models.BooleanField(default=True)
    reason = models.CharField(max_length=200, blank=True)
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    updated_at = models.DateTimeField(auto_now=True)
    # P06 task 5: additive rollout controls. Defaults keep old rows behaving as before.
    description = models.CharField(max_length=300, blank=True, default="")
    rollout_pct = models.PositiveSmallIntegerField(
        default=100, validators=[MinValueValidator(0), MaxValueValidator(100)]
    )
    environment = models.CharField(max_length=30, blank=True, default="")  # blank = all
    expires_at = models.DateTimeField(null=True, blank=True)
    kill_switch = models.BooleanField(default=False)
    # Only rows with client_visible=True are sent to the browser (GET /api/v1/flags/).
    client_visible = models.BooleanField(default=False)

    class Meta:
        app_label = "admin_ai"
        ordering = ["key"]

    def __str__(self):
        return f"{self.key} enabled={self.enabled}"


class UserNote(models.Model):
    """EDU-ADM-22: a staff note on a learner's account. Append-only (no edit, no delete)."""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="admin_notes")
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="+",
    )
    text = models.CharField(max_length=2000)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["user", "-created_at"])]

    def __str__(self):
        return f"note {self.pk} on user {self.user_id}"


class FeatureGrantQuerySet(models.QuerySet):
    def active(self, now=None):
        """Not revoked and not expired at `now` (checked at call time, never cached)."""
        from django.utils import timezone

        return self.filter(revoked_at__isnull=True, expires_at__gt=now or timezone.now())


def user_has_grant(user, key, now=None):
    """The one check a feature must call when grants are enforced (EDU-ADM-22 part 2).

    It re-reads the database and re-checks expiry on every call, so an expired or revoked
    grant stops working at once.
    """
    if not getattr(user, "is_authenticated", False) or not getattr(user, "is_active", False):
        return False  # anonymous or suspended: no grant counts
    return FeatureGrant.objects.filter(user=user, key=key).active(now).exists()


class FeatureGrant(models.Model):
    """EDU-ADM-22: a time-limited grant of one module (flags.MODULES key) to one user, with a reason.

    A grant never changes is_staff, is_superuser or groups. Like the module switches (T-11c),
    no feature reads grants yet: they are recorded and shown under "why access".
    """

    MAX_DAYS = 90
    # Rule: at most one active grant per user and module. A second one is refused (409);
    # to change the end date, revoke the active grant and grant again.

    objects = FeatureGrantQuerySet.as_manager()

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="feature_grants")
    key = models.CharField(max_length=50)
    reason = models.CharField(max_length=300)
    expires_at = models.DateTimeField()
    granted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="+",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    revoked_at = models.DateTimeField(null=True, blank=True)
    revoked_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="+",
    )

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["user", "expires_at"])]

    def is_active(self, now=None):
        from django.utils import timezone

        now = now or timezone.now()
        return self.revoked_at is None and self.expires_at > now

    def __str__(self):
        return f"grant {self.key} to user {self.user_id}"


class ServerError(models.Model):
    """P09 A3 (ADR-P09-006): one group of unhandled server errors.

    Holds the route, status, exception class name and a hash of the traceback
    frames. Never holds request bodies, headers, cookies, query strings, user
    ids or exception messages (messages can contain personal data).
    """

    fingerprint = models.CharField(max_length=64, unique=True)
    route = models.CharField(max_length=255)
    method = models.CharField(max_length=10)
    status_code = models.PositiveSmallIntegerField(default=500)
    exception_type = models.CharField(max_length=120)
    traceback_hash = models.CharField(max_length=64)
    count = models.PositiveIntegerField(default=1)
    first_seen = models.DateTimeField(auto_now_add=True)
    last_seen = models.DateTimeField()

    class Meta:
        app_label = "admin_ai"
        ordering = ["-last_seen"]

    def __str__(self):
        return f"{self.exception_type} {self.route} x{self.count}"


class AgentPlan(models.Model):
    """P08 T5: one plan proposed by the admin agent. Status only moves forward (see advance()).

    Only written when settings.AGENT_PLANS_DB is on. Steps and assumptions are redacted
    by agent_plans.redact before they are stored. Never holds a secret.
    """

    STATUS_PROPOSED = "proposed"
    STATUS_APPROVED = "approved"
    STATUS_RUNNING = "running"
    STATUS_DONE = "done"
    STATUS_FAILED = "failed"
    STATUS_CANCELLED = "cancelled"
    STATUS_EXPIRED = "expired"
    STATUS_CHOICES = [
        (STATUS_PROPOSED, "Proposed"),
        (STATUS_APPROVED, "Approved"),
        (STATUS_RUNNING, "Running"),
        (STATUS_DONE, "Done"),
        (STATUS_FAILED, "Failed"),
        (STATUS_CANCELLED, "Cancelled"),
        (STATUS_EXPIRED, "Expired"),
    ]
    # Allowed moves. done, failed, cancelled and expired are final.
    # approved -> proposed is the one way back: agent_plans.revise_plan uses it when a change voids approval.
    # running -> expired: a running plan past its expiry stops (agent_plans.expire_if_due).
    TRANSITIONS = {
        STATUS_PROPOSED: {STATUS_APPROVED, STATUS_CANCELLED, STATUS_EXPIRED},
        STATUS_APPROVED: {STATUS_PROPOSED, STATUS_RUNNING, STATUS_CANCELLED, STATUS_EXPIRED},
        STATUS_RUNNING: {STATUS_DONE, STATUS_FAILED, STATUS_EXPIRED},
        STATUS_DONE: set(),
        STATUS_FAILED: set(),
        STATUS_CANCELLED: set(),
        STATUS_EXPIRED: set(),
    }

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    admin = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="agent_plans")
    page = models.CharField(max_length=60, blank=True)
    status = models.CharField(max_length=12, choices=STATUS_CHOICES, default=STATUS_PROPOSED)
    steps = models.JSONField(default=list, blank=True)
    assumptions = models.JSONField(default=list, blank=True)
    risks = models.JSONField(default=list, blank=True)
    cost_estimate = models.DecimalField(
        max_digits=10, decimal_places=4, null=True, blank=True, validators=[MinValueValidator(0)]
    )
    rollback_note = models.TextField(blank=True)
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="approved_agent_plans"
    )
    verified_at = models.DateTimeField(null=True, blank=True)
    # I1a: autonomy, expiry and approval fields. All have safe defaults (suggest_only never runs).
    AUTONOMY_SUGGEST_ONLY = "suggest_only"
    AUTONOMY_PLAN_APPROVAL = "plan_approval"
    AUTONOMY_STEP_APPROVAL = "step_approval"
    AUTONOMY_AUTO_DRAFTS = "auto_drafts"
    AUTONOMY_CHOICES = [
        (AUTONOMY_SUGGEST_ONLY, "Suggest only"),
        (AUTONOMY_PLAN_APPROVAL, "Plan approval"),
        (AUTONOMY_STEP_APPROVAL, "Step approval"),
        (AUTONOMY_AUTO_DRAFTS, "Auto drafts"),
    ]
    # Least to most permissive. A tool level may never be above the plan level.
    AUTONOMY_ORDER = [AUTONOMY_SUGGEST_ONLY, AUTONOMY_STEP_APPROVAL, AUTONOMY_PLAN_APPROVAL, AUTONOMY_AUTO_DRAFTS]
    autonomy = models.CharField(max_length=14, choices=AUTONOMY_CHOICES, default=AUTONOMY_SUGGEST_ONLY, db_default=AUTONOMY_SUGGEST_ONLY)
    tool_autonomy = models.JSONField(default=dict, db_default={}, blank=True)  # tool name -> level, never above `autonomy`
    expires_at = models.DateTimeField(null=True, blank=True)
    plan_hash = models.CharField(max_length=64, blank=True, db_default="")  # sha256 of the steps and autonomy
    approved_at = models.DateTimeField(null=True, blank=True)
    approved_hash = models.CharField(max_length=64, blank=True, db_default="")  # plan_hash at the time of approval
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        app_label = "admin_ai"
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["admin", "-created_at"], name="admin_ai_plan_admin_at")]

    def advance(self, new_status, approver=None):
        """Move to new_status. Raises ValueError for a backward, repeated or unknown move.

        Moving to approved needs an approver who is active staff and is not the plan's creator.
        """
        if new_status not in self.TRANSITIONS.get(self.status, set()):
            raise ValueError(f"Plan cannot move from {self.status} to {new_status}.")
        fields = ["status", "updated_at"]
        if new_status == self.STATUS_APPROVED:
            if approver is None or not getattr(approver, "pk", None):
                raise ValueError("Approving a plan needs an approver.")
            if approver.pk == self.admin_id:
                raise ValueError("The creator of a plan cannot approve it.")
            if not (approver.is_active and approver.is_staff):
                raise ValueError("The approver must be active staff.")
            self.approved_by = approver
            fields.append("approved_by")
        self.status = new_status
        self.save(update_fields=fields)

    def __str__(self):
        return f"plan {self.id} {self.status}"


class AgentStepApproval(models.Model):
    """I1a: one approval of one step of an AgentPlan. Rows are never deleted: a changed plan sets voided_at.

    plan_hash is the plan version that was approved. step_up_verified_at is the second-factor
    time used for a high-risk step. The same time is never accepted twice on one plan.
    """

    plan = models.ForeignKey(AgentPlan, on_delete=models.CASCADE, related_name="step_approvals")
    step_index = models.PositiveIntegerField()
    approver = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="agent_step_approvals")
    plan_hash = models.CharField(max_length=64)
    high_risk = models.BooleanField(default=False)
    step_up_verified_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    voided_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        app_label = "admin_ai"
        ordering = ["plan_id", "step_index", "id"]
        indexes = [models.Index(fields=["plan", "step_index"], name="admin_ai_stepappr_plan_step")]

    def __str__(self):
        return f"approval plan {self.plan_id} step {self.step_index}"


class AgentToolCall(models.Model):
    """P08 T5: one tool call made while running an AgentPlan. args are redacted before saving."""

    STATUS_PENDING = "pending"
    STATUS_OK = "ok"
    STATUS_FAILED = "failed"
    STATUS_CHOICES = [(STATUS_PENDING, "Pending"), (STATUS_OK, "OK"), (STATUS_FAILED, "Failed")]

    plan = models.ForeignKey(AgentPlan, on_delete=models.CASCADE, related_name="tool_calls")
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="agent_tool_calls")
    tool = models.CharField(max_length=80)
    args = models.JSONField(default=dict, blank=True)
    result_summary = models.CharField(max_length=500, blank=True)
    ids = models.JSONField(default=list, blank=True)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default=STATUS_PENDING)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        app_label = "admin_ai"
        ordering = ["created_at", "id"]

    def __str__(self):
        return f"{self.tool} {self.status}"


class AIProviderCredential(models.Model):
    """P18 vault: one provider credential, encrypted at rest (ADR-P18-001). Not wired to runtime yet.

    The plain secret is never stored, shown, or put in __str__/__repr__. Read it only with get_secret().
    """

    provider = models.CharField(max_length=40)
    label = models.CharField(max_length=80)
    region = models.CharField(max_length=40, blank=True)
    encrypted_secret = models.TextField(blank=True)
    fingerprint = models.CharField(max_length=40, blank=True)
    version = models.PositiveIntegerField(default=1)
    is_active = models.BooleanField(default=False)
    # P18-S2-T08: the resolver tries the primary first. At most one per provider.
    is_primary = models.BooleanField(default=False)
    # P18-S2-T08: when staff plan to rotate this key. A reminder only; nothing acts on it.
    rotation_due_at = models.DateTimeField(null=True, blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    rotated_at = models.DateTimeField(null=True, blank=True)
    last_tested_at = models.DateTimeField(null=True, blank=True)
    last_test_ok = models.BooleanField(null=True, blank=True)

    def clean(self):
        from django.core.exceptions import ValidationError

        from services import ai_providers

        if not ai_providers.is_known(self.provider):
            raise ValidationError({"provider": "Unknown provider."})

    class Meta:
        app_label = "admin_ai"
        ordering = ["provider", "label"]
        constraints = [
            models.UniqueConstraint(
                fields=["provider"], condition=models.Q(is_primary=True), name="aicred_one_primary_per_provider"
            )
        ]

    def set_secret(self, plain):
        """Encrypt and store `plain` (JSON text or dict, per the provider registry).

        Raises ValidationError if it does not fit the provider, and SecretBoxUnavailable
        if the master key is missing or bad.
        """
        import json

        from django.core.exceptions import ValidationError
        from django.utils import timezone

        from services import ai_providers, secret_box

        errors = ai_providers.validate_secret(self.provider, plain)
        if errors:
            raise ValidationError(errors)
        if isinstance(plain, dict):
            plain = json.dumps(plain)
        token = secret_box.encrypt(plain)  # fails closed before any field changes
        if self.encrypted_secret:
            self.version += 1
            self.rotated_at = timezone.now()
        self.encrypted_secret = token
        self.fingerprint = secret_box.fingerprint(plain)

    def get_secret(self):
        from services import secret_box

        if not self.encrypted_secret:
            return ""
        return secret_box.decrypt(self.encrypted_secret)

    def __str__(self):
        return f"{self.provider}/{self.label} v{self.version} {self.fingerprint}"

    def __repr__(self):
        return f"<AIProviderCredential {self.pk} {self.provider}/{self.label} v{self.version}>"


class AITaskRoute(models.Model):
    """P18: which model answers one AI task key, with fallbacks. Not wired to runtime yet."""

    task = models.CharField(max_length=60, unique=True)
    provider = models.CharField(max_length=40, default="bedrock")  # ADR-P18-005; fallback entries stay model ids
    model_id = models.CharField(max_length=200)
    fallback = models.JSONField(default=list, blank=True)
    enabled = models.BooleanField(default=True)
    # P18-S2-T08: paused = the route is skipped and the code chain answers. Stored for the router.
    paused = models.BooleanField(default=False)
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    updated_at = models.DateTimeField(auto_now=True)

    def clean(self):
        from django.core.exceptions import ValidationError

        from services import ai_providers

        if not ai_providers.is_known(self.provider):
            raise ValidationError({"provider": "Unknown provider."})

    class Meta:
        app_label = "admin_ai"
        ordering = ["task"]

    def __str__(self):
        return f"{self.task} -> {self.model_id}"


def _clear_route_cache(sender, **kwargs):
    # T11: a saved, changed or deleted route takes effect now in this process.
    from services.ai_service import ModelRouter

    ModelRouter.invalidate_route_cache()


models.signals.post_save.connect(_clear_route_cache, sender=AITaskRoute, dispatch_uid="aitaskroute_cache_save")
models.signals.post_delete.connect(_clear_route_cache, sender=AITaskRoute, dispatch_uid="aitaskroute_cache_delete")


class AIBudget(models.Model):
    """P18: a spending or usage cap for one scope and period. Null limit = no limit. Not wired yet."""

    PERIOD_DAILY = "daily"
    PERIOD_MONTHLY = "monthly"
    PERIOD_CHOICES = [(PERIOD_DAILY, "Daily"), (PERIOD_MONTHLY, "Monthly")]

    scope = models.CharField(max_length=60)
    period = models.CharField(max_length=10, choices=PERIOD_CHOICES)
    max_calls = models.PositiveIntegerField(null=True, blank=True)
    max_tokens = models.PositiveBigIntegerField(null=True, blank=True)
    max_usd = models.DecimalField(
        max_digits=10, decimal_places=2, null=True, blank=True, validators=[MinValueValidator(0)]
    )
    alert_pct = models.PositiveSmallIntegerField(default=80, validators=[MaxValueValidator(100)])
    enabled = models.BooleanField(default=True)

    class Meta:
        app_label = "admin_ai"
        ordering = ["scope", "period"]
        constraints = [
            models.UniqueConstraint(fields=["scope", "period"], name="ai_budget_scope_period_uniq"),
            models.CheckConstraint(
                condition=models.Q(max_usd__isnull=True) | models.Q(max_usd__gte=0), name="ai_budget_max_usd_gte_0"
            ),
            models.CheckConstraint(condition=models.Q(alert_pct__gte=0, alert_pct__lte=100), name="ai_budget_alert_pct_0_100"),
        ]

    def __str__(self):
        return f"{self.scope} {self.period}"


class AIFeatureGroup(models.Model):
    """AI cost control: an editable group of AI features. Seeded from the TaskType values.

    patterns are matched against AIUsageLog.feature (the full text, e.g. "evaluation:translation").
    A pattern ending in * is a prefix match; any other pattern is an exact match. First group (by
    sort_order) that matches wins; a feature that matches none is in the built-in group "other".
    enabled=False switches the group off: its calls are refused with the "switched off" text.
    """

    key = models.SlugField(max_length=40, unique=True)
    name_en = models.CharField(max_length=80)
    name_ar = models.CharField(max_length=80, blank=True, default="")
    patterns = models.JSONField(default=list, blank=True)
    enabled = models.BooleanField(default=True)
    sort_order = models.PositiveIntegerField(default=0)

    class Meta:
        app_label = "admin_ai"
        ordering = ["sort_order", "key"]

    def __str__(self):
        return self.key


class AILimit(models.Model):
    """AI cost control: one limit. Many can apply to one call; the strictest wins (services.ai_limits).

    level/target: global (no target) | feature (a group key) | package (Package.code, per user of
    that package) | user (user id) | cohort (cohort id) | program (program id) | org (reserved, not
    enforced: AIUsageLog has no org id yet). feature_group narrows any level to one feature group.
    override_type is only for level user: raise, lower (normal limits that replace the user's package
    limit for the same metric), block (amount 0, hard stop) and unlimited (staff users only).
    """

    LEVELS = [(x, x) for x in ("global", "feature", "package", "user", "cohort", "program", "org")]
    METRICS = [("cost_usd", "Cost (USD)"), ("tokens", "Tokens"), ("messages", "Messages")]
    PERIODS = [("day", "Day"), ("month", "Month"), ("custom", "Custom")]
    ACTIONS = [("hard_stop", "Hard stop"), ("fallback_cheaper", "Cheaper model"), ("alert_only", "Alert only")]
    OVERRIDES = [("", "None"), ("raise", "Raise"), ("lower", "Lower"), ("block", "Block"), ("unlimited", "Unlimited")]

    level = models.CharField(max_length=10, choices=LEVELS)
    target = models.CharField(max_length=80, blank=True, default="")
    feature_group = models.CharField(max_length=40, blank=True, default="")
    metric = models.CharField(max_length=10, choices=METRICS)
    amount = models.DecimalField(max_digits=16, decimal_places=4, validators=[MinValueValidator(0)])
    period = models.CharField(max_length=10, choices=PERIODS)
    period_start = models.DateTimeField(null=True, blank=True)
    period_end = models.DateTimeField(null=True, blank=True)
    thresholds = models.JSONField(default=list, blank=True)  # percentages, e.g. [50, 80]; 100 is always added
    action_at_100 = models.CharField(max_length=20, choices=ACTIONS, default="hard_stop")
    active_from = models.DateTimeField(null=True, blank=True)
    active_to = models.DateTimeField(null=True, blank=True)
    override_type = models.CharField(max_length=10, choices=OVERRIDES, blank=True, default="")
    enabled = models.BooleanField(default=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        app_label = "admin_ai"
        ordering = ["level", "target", "metric", "period", "id"]
        constraints = [
            models.UniqueConstraint(
                fields=["level", "target", "feature_group", "metric", "period"],
                condition=~models.Q(period="custom"),
                name="ai_limit_uniq_non_custom",
            ),
            models.CheckConstraint(condition=models.Q(amount__gte=0), name="ai_limit_amount_gte_0"),
        ]
        indexes = [models.Index(fields=["level", "target"])]

    def __str__(self):
        return f"{self.level}:{self.target} {self.metric}/{self.period}"


class AILimitAlert(models.Model):
    """One row per (limit, period_key, threshold): proof that the alert was sent, so it fires once per period."""

    limit = models.ForeignKey(AILimit, null=True, blank=True, on_delete=models.CASCADE, related_name="alerts")
    # Set instead of limit for the env floors (AI_DAILY_CALL_MAX, AI_USER_DAILY_CALL_MAX).
    floor = models.CharField(max_length=40, blank=True, default="")
    period_key = models.CharField(max_length=40)
    threshold = models.PositiveSmallIntegerField()
    subject = models.CharField(max_length=40, blank=True, default="")  # user id for per-user limits
    used = models.DecimalField(max_digits=18, decimal_places=4, default=0)
    fired_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        app_label = "admin_ai"
        ordering = ["-fired_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["limit", "period_key", "threshold", "subject"], name="ai_limit_alert_once"
            ),
            models.UniqueConstraint(
                fields=["floor", "period_key", "threshold", "subject"],
                condition=~models.Q(floor=""),
                name="ai_floor_alert_once",
            ),
        ]


class AICostControl(models.Model):
    """AI cost control: the single settings row (pk=1). Read live, never cached, for the pause switch."""

    paused = models.BooleanField(default=False)
    paused_reason = models.CharField(max_length=500, blank=True, default="")
    paused_at = models.DateTimeField(null=True, blank=True)
    paused_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    # FX setting: show EGP next to USD when payments.ExchangeRate has an active USD rate.
    show_egp = models.BooleanField(default=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        app_label = "admin_ai"

    @classmethod
    def get(cls):
        row, _ = cls.objects.get_or_create(pk=1)
        return row


class SearchQueryDay(models.Model):
    """P08-S2-T11: how often one cleaned search text was used on one UTC day.

    No user id, no IP, no session. Only written when settings.SEARCH_QUERY_LOG is on.
    """

    day = models.DateField()
    query = models.CharField(max_length=80)
    count = models.PositiveIntegerField(default=0)

    class Meta:
        app_label = "admin_ai"
        ordering = ["-day", "-count"]
        constraints = [models.UniqueConstraint(fields=["day", "query"], name="search_query_day_uniq")]

    def __str__(self):
        return f"{self.day} {self.query} x{self.count}"


class CourseHealthReport(models.Model):
    """P08-S2-T13: one health check of one published course on one UTC day.

    A report only describes. Nothing in the course is changed by the job.
    """

    course = models.ForeignKey("courses.Course", on_delete=models.CASCADE, related_name="health_reports")
    day = models.DateField()
    issues = models.JSONField(default=list, blank=True)  # codes: stale, weak_completion, bad_questions
    stale_days = models.PositiveIntegerField(default=0)
    enrolled = models.PositiveIntegerField(default=0)
    completed = models.PositiveIntegerField(default=0)
    bad_card_ids = models.JSONField(default=list, blank=True)  # at most 20 Card ids
    # P27-05 doer KPI. Null ratio = not measured (flag off, or no learner activity yet).
    doer_ratio = models.FloatField(null=True, blank=True)
    doer_low = models.BooleanField(default=False, db_default=False)
    doer_self_reported_n = models.PositiveIntegerField(default=0, db_default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        app_label = "admin_ai"
        ordering = ["-day", "course_id"]
        constraints = [models.UniqueConstraint(fields=["course", "day"], name="course_health_course_day_uniq")]

    def __str__(self):
        return f"course {self.course_id} {self.day}: {','.join(self.issues) or 'ok'}"


class AdminNotification(models.Model):
    """P06 S2 T04: one inbox row for staff. Repeats of an open dedup_key bump `count`."""

    SEVERITY_CHOICES = [("info", "Info"), ("warning", "Warning"), ("critical", "Critical")]
    STATUS_CHOICES = [("open", "Open"), ("acked", "Acknowledged")]

    severity = models.CharField(max_length=10, choices=SEVERITY_CHOICES, default="info")
    category = models.CharField(max_length=40)
    title = models.CharField(max_length=200)
    body = models.CharField(max_length=1000, blank=True)
    dedup_key = models.CharField(max_length=120)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default="open")
    count = models.PositiveIntegerField(default=1)
    created_at = models.DateTimeField(auto_now_add=True)
    last_seen_at = models.DateTimeField()
    acked_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    acked_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        app_label = "admin_ai"
        ordering = ["-last_seen_at", "-id"]
        indexes = [models.Index(fields=["status", "dedup_key"], name="adminnotif_status_dedup")]

    def __str__(self):
        return f"{self.severity}:{self.category}:{self.title}"[:200]
