"""Lesson discussions API (P03 A4b). Every route answers 404 while the flag is off.

Learners see a display name only: no user id, username or email part.
"""
from django.db import transaction
from django.db.models import Count, Q
from django.http import Http404
from django.utils import timezone
from rest_framework import status
from rest_framework.permissions import IsAdminUser, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from api.core.throttles import DiscussionWriteThrottle
from api.courses.models import CardProgress, CourseEnrollment, Lesson
from api.gamification.leaderboard_privacy import display_name, request_language

from .flags import discussions_enabled
from .models import Post, Reaction, Report, Thread

MAX_TITLE = 200
MAX_BODY = 4000
EXCERPT = 200


class FlagGatedView(APIView):
    permission_classes = [IsAuthenticated]

    def initial(self, request, *args, **kwargs):
        # Auth first (401), then the flag (404), so a method the view lacks is still 405.
        super().initial(request, *args, **kwargs)
        if hasattr(self, request.method.lower()) and not discussions_enabled():
            raise Http404

    def get_throttles(self):
        if self.request.method in ("GET", "HEAD", "OPTIONS"):
            return []
        return [DiscussionWriteThrottle()]


class Namer:
    """Display name per author. The fallback number is the order of first appearance."""

    def __init__(self, request):
        self.lang = request_language(request)
        self.order = {}

    def __call__(self, user):
        n = self.order.setdefault(user.pk, len(self.order) + 1)
        return display_name(user, n, self.lang)


def _text(data, key, limit, required=True):
    value = data.get(key, "")
    if not isinstance(value, str):
        return None
    value = value.strip()
    if (required and not value) or len(value) > limit:
        return None
    return value


def _bad(field):
    return Response({"detail": "invalid_" + field}, status=status.HTTP_400_BAD_REQUEST)


def thread_payload(t, request, namer, post_count=None):
    return {
        "id": t.id,
        "scope": t.scope,
        "lesson_id": t.lesson_id,
        "prompt_card_id": t.prompt_card_id,
        "type": t.type,
        "title": t.title,
        "body": t.body,
        "author_name": namer(t.author),
        "is_mine": t.author_id == request.user.id,
        "status": t.status,
        "pinned": t.pinned,
        "post_count": post_count if post_count is not None else getattr(t, "post_count", 0),
        "created_at": t.created_at,
    }


def post_payload(p, request, namer, counts, mine):
    return {
        "id": p.id,
        "parent_id": p.parent_id,
        "kind": p.kind,
        "body": p.body,
        "author_name": namer(p.author),
        "is_mine": p.author_id == request.user.id,
        "is_accepted": p.is_accepted,
        "reactions": counts.get(p.id, {"like": 0, "helpful": 0}),
        "my_reactions": sorted(mine.get(p.id, [])),
        "created_at": p.created_at,
    }


def _lesson_for(request, lesson_id):
    """The lesson, if the user is enrolled in its course (or is staff). Else 404."""
    try:
        lesson = Lesson.objects.select_related("module__course").get(pk=lesson_id, active=True)
    except Lesson.DoesNotExist:
        raise Http404
    if not request.user.is_staff:
        ok = CourseEnrollment.objects.filter(
            user=request.user, course_id=lesson.module.course_id
        ).exclude(status="dropped").exists()
        if not ok:
            raise Http404
    return lesson


def _thread_for(request, pk, write=False):
    try:
        t = Thread.objects.select_related("author", "lesson__module").get(pk=pk)
    except Thread.DoesNotExist:
        raise Http404
    if t.status == Thread.STATUS_HIDDEN and not request.user.is_staff:
        raise Http404
    if t.lesson_id:
        _lesson_for(request, t.lesson_id)
    return t


def has_submitted_own(user, lesson):
    """True once the learner completed a card of this lesson (their own submission exists)."""
    return CardProgress.objects.filter(
        enrollment__user=user, enrollment__course_id=lesson.module.course_id,
        card__lesson=lesson, is_completed=True,
    ).exists()


class LessonThreadsView(FlagGatedView):
    def get(self, request, lesson_id):
        lesson = _lesson_for(request, lesson_id)
        qs = (
            Thread.objects.filter(scope=Thread.SCOPE_LESSON, lesson=lesson)
            .exclude(status=Thread.STATUS_HIDDEN)
            .select_related("author")
            .annotate(post_count=Count("posts", filter=Q(posts__status=Post.STATUS_VISIBLE)))
        )
        namer = Namer(request)
        return Response({
            "results": [thread_payload(t, request, namer) for t in qs[:100]],
            "can_share_solution": has_submitted_own(request.user, lesson),
        })

    def post(self, request, lesson_id):
        lesson = _lesson_for(request, lesson_id)
        title = _text(request.data, "title", MAX_TITLE)
        if title is None:
            return _bad("title")
        body = _text(request.data, "body", MAX_BODY, required=False)
        if body is None:
            return _bad("body")
        kind = request.data.get("type", Thread.TYPE_DISCUSSION)
        if kind not in (Thread.TYPE_QUESTION, Thread.TYPE_DISCUSSION):
            return _bad("type")
        t = Thread.objects.create(
            scope=Thread.SCOPE_LESSON, lesson=lesson, type=kind, title=title, body=body, author=request.user
        )
        return Response(thread_payload(t, request, Namer(request), post_count=0), status=status.HTTP_201_CREATED)


class ThreadDetailView(FlagGatedView):
    def get(self, request, pk):
        t = _thread_for(request, pk)
        namer = Namer(request)
        head = thread_payload(t, request, namer, post_count=0)
        posts = list(t.posts.filter(status=Post.STATUS_VISIBLE).select_related("author"))
        counts, mine = {}, {}
        for kind, post_id, user_id in Reaction.objects.filter(post__in=posts).values_list("kind", "post_id", "user_id"):
            counts.setdefault(post_id, {"like": 0, "helpful": 0})[kind] += 1
            if user_id == request.user.id:
                mine.setdefault(post_id, []).append(kind)
        head["post_count"] = len(posts)
        return Response({
            "thread": head,
            "posts": [post_payload(p, request, namer, counts, mine) for p in posts],
        })

    def patch(self, request, pk):
        t = _thread_for(request, pk)
        if t.author_id != request.user.id:
            return Response({"detail": "forbidden"}, status=status.HTTP_403_FORBIDDEN)
        if t.status != Thread.STATUS_OPEN:
            return Response({"detail": "thread_closed"}, status=status.HTTP_409_CONFLICT)
        if "title" in request.data:
            title = _text(request.data, "title", MAX_TITLE)
            if title is None:
                return _bad("title")
            t.title = title
        if "body" in request.data:
            body = _text(request.data, "body", MAX_BODY, required=False)
            if body is None:
                return _bad("body")
            t.body = body
        t.save()
        return Response(thread_payload(t, request, Namer(request)))


class ThreadPostsView(FlagGatedView):
    def post(self, request, pk):
        t = _thread_for(request, pk)
        if t.status != Thread.STATUS_OPEN:
            return Response({"detail": "thread_closed"}, status=status.HTTP_409_CONFLICT)
        body = _text(request.data, "body", MAX_BODY)
        if body is None:
            return _bad("body")
        kind = request.data.get("kind", Post.KIND_REPLY)
        if kind not in (Post.KIND_REPLY, Post.KIND_SOLUTION):
            return _bad("kind")
        if kind == Post.KIND_SOLUTION and not (t.lesson_id and has_submitted_own(request.user, t.lesson)):
            return Response({"detail": "submit_your_own_first"}, status=status.HTTP_403_FORBIDDEN)
        parent = None
        if request.data.get("parent_id") is not None:
            try:
                parent = t.posts.get(pk=request.data.get("parent_id"), status=Post.STATUS_VISIBLE)
            except (Post.DoesNotExist, ValueError, TypeError):
                return _bad("parent_id")
        p = Post.objects.create(thread=t, parent=parent, author=request.user, body=body, kind=kind)
        return Response(post_payload(p, request, Namer(request), {}, {}), status=status.HTTP_201_CREATED)


def _post_for(request, pk):
    try:
        p = Post.objects.select_related("thread", "author").get(pk=pk)
    except Post.DoesNotExist:
        raise Http404
    if p.status == Post.STATUS_HIDDEN and not request.user.is_staff:
        raise Http404
    _thread_for(request, p.thread_id)
    return p


class PostDetailView(FlagGatedView):
    def patch(self, request, pk):
        p = _post_for(request, pk)
        if p.author_id != request.user.id:
            return Response({"detail": "forbidden"}, status=status.HTTP_403_FORBIDDEN)
        if p.thread.status != Thread.STATUS_OPEN or p.status != Post.STATUS_VISIBLE:
            return Response({"detail": "thread_closed"}, status=status.HTTP_409_CONFLICT)
        body = _text(request.data, "body", MAX_BODY)
        if body is None:
            return _bad("body")
        p.body = body
        p.save()
        return Response(post_payload(p, request, Namer(request), {}, {}))


class PostAcceptView(FlagGatedView):
    def post(self, request, pk):
        p = _post_for(request, pk)
        if not (p.thread.author_id == request.user.id or request.user.is_staff):
            return Response({"detail": "forbidden"}, status=status.HTTP_403_FORBIDDEN)
        with transaction.atomic():
            if p.is_accepted:
                p.is_accepted = False
                p.save(update_fields=["is_accepted", "updated_at"])
            else:
                p.thread.posts.filter(is_accepted=True).update(is_accepted=False)
                p.is_accepted = True
                p.save(update_fields=["is_accepted", "updated_at"])
        return Response({"id": p.id, "is_accepted": p.is_accepted})


class PostReactView(FlagGatedView):
    def post(self, request, pk):
        p = _post_for(request, pk)
        kind = request.data.get("kind")
        if kind not in dict(Reaction.KIND_CHOICES):
            return _bad("kind")
        row, created = Reaction.objects.get_or_create(post=p, user=request.user, kind=kind)
        if not created:
            row.delete()
        return Response({"kind": kind, "active": created, "count": p.reactions.filter(kind=kind).count()})


def _report(request, thread=None, post=None):
    reason = request.data.get("reason", "other")
    if reason not in dict(Report.REASON_CHOICES):
        return _bad("reason")
    note = _text(request.data, "note", 300, required=False)
    if note is None:
        return _bad("note")
    author_id = (thread or post).author_id
    if author_id == request.user.id:
        return Response({"detail": "own_content"}, status=status.HTTP_400_BAD_REQUEST)
    r, created = Report.objects.get_or_create(
        reporter=request.user, thread=thread, post=post, status=Report.STATUS_OPEN,
        defaults={"reason": reason, "note": note},
    )
    return Response({"id": r.id, "status": r.status}, status=status.HTTP_201_CREATED if created else status.HTTP_200_OK)


class ThreadReportView(FlagGatedView):
    def post(self, request, pk):
        return _report(request, thread=_thread_for(request, pk))


class PostReportView(FlagGatedView):
    def post(self, request, pk):
        return _report(request, post=_post_for(request, pk))


# ---- moderation (staff only) ----

class ModerationBase(FlagGatedView):
    permission_classes = [IsAuthenticated, IsAdminUser]


def report_payload(r, namer):
    target = r.thread or r.post
    thread = r.thread or r.post.thread
    return {
        "id": r.id,
        "target": "thread" if r.thread_id else "post",
        "thread_id": thread.id,
        "lesson_id": thread.lesson_id,
        "excerpt": (target.title if r.thread_id else target.body)[:EXCERPT],
        "target_author_name": namer(target.author),
        "target_hidden": target.status == "hidden",
        "reporter_name": namer(r.reporter),
        "reason": r.reason,
        "note": r.note,
        "status": r.status,
        "created_at": r.created_at,
    }


class ModerationReportsView(ModerationBase):
    def get(self, request):
        wanted = request.query_params.get("status", Report.STATUS_OPEN)
        if wanted not in dict(Report.STATUS_CHOICES):
            return _bad("status")
        qs = (
            Report.objects.filter(status=wanted)
            .select_related("reporter", "thread__author", "post__author", "post__thread")
        )
        namer = Namer(request)
        return Response({"results": [report_payload(r, namer) for r in qs[:200]]})


class ModerationActionView(ModerationBase):
    action = None

    def post(self, request, pk):
        try:
            r = Report.objects.select_related("thread", "post").get(pk=pk)
        except Report.DoesNotExist:
            raise Http404
        now = timezone.now()
        with transaction.atomic():
            if self.action == "hide":
                target = r.thread or r.post
                target.status = "hidden"
                target.save(update_fields=["status", "updated_at"])
                same = Report.objects.filter(thread=r.thread, post=r.post, status=Report.STATUS_OPEN)
                same.update(status=Report.STATUS_ACTIONED, handled_by=request.user, handled_at=now)
            else:
                r.status = Report.STATUS_DISMISSED
                r.handled_by = request.user
                r.handled_at = now
                r.save(update_fields=["status", "handled_by", "handled_at"])
        r.refresh_from_db()
        return Response({"id": r.id, "status": r.status})


class ModerationHideView(ModerationActionView):
    action = "hide"


class ModerationDismissView(ModerationActionView):
    action = "dismiss"
