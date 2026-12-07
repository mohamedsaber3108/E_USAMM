"""P03 A4b: discussions. Threads and posts on a lesson, with reports for moderation.

shortcut: only the lesson scope has a target FK in this slice. Module, course,
simulation and program_session scopes are in the choices but need their own FK
(additive migration) before the API accepts them.
"""
from django.conf import settings
from django.db import models
from django.db.models import Q


class Thread(models.Model):
    SCOPE_LESSON = "lesson"
    SCOPE_CHOICES = [
        (SCOPE_LESSON, "Lesson"),
        ("module", "Module"),
        ("course", "Course"),
        ("simulation", "Simulation"),
        ("program_session", "Program session"),
    ]
    TYPE_QUESTION = "question"
    TYPE_DISCUSSION = "discussion"
    TYPE_CHOICES = [(TYPE_QUESTION, "Question"), (TYPE_DISCUSSION, "Discussion")]
    STATUS_OPEN = "open"
    STATUS_LOCKED = "locked"
    STATUS_HIDDEN = "hidden"
    STATUS_CHOICES = [(STATUS_OPEN, "Open"), (STATUS_LOCKED, "Locked"), (STATUS_HIDDEN, "Hidden")]

    scope = models.CharField(max_length=20, choices=SCOPE_CHOICES, default=SCOPE_LESSON)
    lesson = models.ForeignKey(
        "courses.Lesson", null=True, blank=True, on_delete=models.CASCADE, related_name="discussion_threads"
    )
    prompt_card = models.ForeignKey(
        "courses.Card", null=True, blank=True, on_delete=models.SET_NULL, related_name="discussion_threads"
    )
    objective = models.ForeignKey(
        "courses.LearningObjective", null=True, blank=True, on_delete=models.SET_NULL,
        related_name="discussion_threads",
    )
    type = models.CharField(max_length=12, choices=TYPE_CHOICES, default=TYPE_DISCUSSION)
    title = models.CharField(max_length=200)
    body = models.TextField(max_length=4000, blank=True, default="")
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="discussion_threads")
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default=STATUS_OPEN)
    pinned = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-pinned", "-created_at", "-id"]
        indexes = [models.Index(fields=["scope", "lesson", "status"])]
        constraints = [
            models.CheckConstraint(
                check=~Q(scope="lesson") | Q(lesson__isnull=False), name="discussions_thread_lesson_scope_has_lesson"
            ),
        ]

    def __str__(self):
        return self.title


class Post(models.Model):
    KIND_REPLY = "reply"
    KIND_SOLUTION = "solution"
    KIND_CHOICES = [(KIND_REPLY, "Reply"), (KIND_SOLUTION, "Shared solution")]
    STATUS_VISIBLE = "visible"
    STATUS_HIDDEN = "hidden"
    STATUS_CHOICES = [(STATUS_VISIBLE, "Visible"), (STATUS_HIDDEN, "Hidden")]

    thread = models.ForeignKey(Thread, on_delete=models.CASCADE, related_name="posts")
    parent = models.ForeignKey("self", null=True, blank=True, on_delete=models.CASCADE, related_name="children")
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="discussion_posts")
    body = models.TextField(max_length=4000)
    kind = models.CharField(max_length=10, choices=KIND_CHOICES, default=KIND_REPLY)
    is_accepted = models.BooleanField(default=False)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default=STATUS_VISIBLE)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["created_at", "id"]
        constraints = [
            models.UniqueConstraint(
                fields=["thread"], condition=Q(is_accepted=True), name="discussions_one_accepted_post_per_thread"
            ),
        ]

    def __str__(self):
        return f"post {self.pk} on thread {self.thread_id}"


class Reaction(models.Model):
    KIND_CHOICES = [("like", "Like"), ("helpful", "Helpful")]

    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name="reactions")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="discussion_reactions")
    kind = models.CharField(max_length=10, choices=KIND_CHOICES)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["post", "user", "kind"], name="discussions_reaction_once"),
        ]


class Report(models.Model):
    REASON_CHOICES = [("spam", "Spam"), ("abuse", "Abuse"), ("off_topic", "Off topic"), ("other", "Other")]
    STATUS_OPEN = "open"
    STATUS_ACTIONED = "actioned"
    STATUS_DISMISSED = "dismissed"
    STATUS_CHOICES = [(STATUS_OPEN, "Open"), (STATUS_ACTIONED, "Hidden"), (STATUS_DISMISSED, "Dismissed")]

    reporter = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="discussion_reports")
    thread = models.ForeignKey(Thread, null=True, blank=True, on_delete=models.CASCADE, related_name="reports")
    post = models.ForeignKey(Post, null=True, blank=True, on_delete=models.CASCADE, related_name="reports")
    reason = models.CharField(max_length=12, choices=REASON_CHOICES, default="other")
    note = models.CharField(max_length=300, blank=True, default="")
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default=STATUS_OPEN)
    handled_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    handled_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        constraints = [
            models.CheckConstraint(
                check=(Q(thread__isnull=False) & Q(post__isnull=True)) | (Q(thread__isnull=True) & Q(post__isnull=False)),
                name="discussions_report_one_target",
            ),
        ]
