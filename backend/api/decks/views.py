"""Decks API (P21-A1). Everything is behind DECKS_ENABLED (off by default).

Order of checks: sign-in and role first (401/403), then the flag (404 when off).
"""
from django.db import transaction
from django.db.models import Q
from django.http import Http404, HttpResponse
from rest_framework import status as http
from rest_framework.permissions import BasePermission, IsAdminUser, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from api.core.audit import record
from api.courses.models import Card, CourseEnrollment
from api.core.permission_classes import HasPermission
from api.programs.models import Program, ProgramEnrollment
from services.card_public import public_card
from services.pack_flags import flag_on

from .flags import decks_enabled
from .handout import HandoutFontMissing, build_handout
from .throttles import DeckHandoutThrottle
from .models import Deck, DeckCard, DeckSettings, ProgramDeckSettings
from .serializers import (
    DeckCardsSerializer,
    DeckListSerializer,
    DeckNotesSerializer,
    DeckSerializer,
    DeckSettingsSerializer,
    ProgramDeckSettingsSerializer,
)


class FlagGatedView(APIView):
    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)
        if hasattr(self, request.method.lower()) and not decks_enabled():
            raise Http404


class StaffView(FlagGatedView):
    permission_classes = [IsAdminUser]


def _deck_qs():
    return Deck.objects.select_related("settings").prefetch_related("deck_cards")


def _audit(request, action, deck, changes=None):
    record(request.user, action, "Deck", str(deck.pk), str(deck), changes=changes or {}, request=request)


class AdminDeckListCreateView(StaffView):
    def get(self, request):
        qs = _deck_qs()
        params = request.query_params
        if params.get("status") in (Deck.STATUS_DRAFT, Deck.STATUS_PUBLISHED):
            qs = qs.filter(status=params["status"])
        # E6 filters (A8-T1). Bad values are ignored, never an error.
        p = params.get("program", "")
        if p.isascii() and p.isdigit() and len(p) <= 9:
            qs = qs.filter(program_id=int(p))
        if params.get("ai_generated") in ("1", "true"):
            qs = qs.filter(ai_generated=True)
        q = params.get("q", "").strip()[:100]
        if q:
            qs = qs.filter(Q(title__icontains=q) | Q(title_ar__icontains=q))
        return Response(DeckListSerializer(qs.select_related("program", "course")[:200], many=True).data)

    def post(self, request):
        ser = DeckSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        with transaction.atomic():
            deck = ser.save(owner=request.user, status=Deck.STATUS_DRAFT)
            DeckSettings.objects.create(deck=deck, languages=["en", "ar"])
            _audit(request, "deck.create", deck)
        return Response(DeckSerializer(_deck_qs().get(pk=deck.pk)).data, status=http.HTTP_201_CREATED)


class AdminDeckDetailView(StaffView):
    def _get(self, pk):
        try:
            return _deck_qs().get(pk=pk)
        except Deck.DoesNotExist:
            raise Http404

    def get(self, request, pk):
        return Response(DeckSerializer(self._get(pk)).data)

    def patch(self, request, pk):
        deck = self._get(pk)
        ser = DeckSerializer(deck, data=request.data, partial=True)
        ser.is_valid(raise_exception=True)
        new_status = ser.validated_data.get("status")
        if new_status == Deck.STATUS_PUBLISHED and not deck.deck_cards.exists():
            return Response({"code": "empty_deck", "detail": "Add cards before publishing."}, status=http.HTTP_400_BAD_REQUEST)
        if new_status == Deck.STATUS_PUBLISHED and deck.ai_generated and not deck.approved_by_id:
            return Response({"code": "needs_approval", "detail": "An AI deck is published through the approve route."}, status=http.HTTP_400_BAD_REQUEST)
        extra = {}
        if new_status == Deck.STATUS_DRAFT and deck.ai_generated:
            # Unpublishing an AI deck drops its approval: publishing again goes through the approve route.
            extra = {"approved_by": None, "approved_at": None}
        with transaction.atomic():
            ser.save(**extra)
            _audit(request, "deck.update", deck, {"fields": sorted(ser.validated_data)})
        return Response(DeckSerializer(self._get(pk)).data)

    def delete(self, request, pk):
        deck = self._get(pk)
        if deck.status == Deck.STATUS_PUBLISHED:
            return Response({"code": "published", "detail": "Unpublish the deck first."}, status=http.HTTP_409_CONFLICT)
        with transaction.atomic():
            _audit(request, "deck.delete", deck)
            deck.delete()
        return Response(status=http.HTTP_204_NO_CONTENT)


class AdminDeckCardsView(StaffView):
    """Replace the ordered card list. Cards must exist and, when the deck has a course, belong to it."""

    def put(self, request, pk):
        try:
            deck = Deck.objects.get(pk=pk)
        except Deck.DoesNotExist:
            raise Http404
        ser = DeckCardsSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        ids = ser.validated_data["card_ids"]
        cards = {c.pk: c for c in Card.objects.filter(pk__in=ids)}
        missing = [i for i in ids if i not in cards]
        if missing:
            return Response({"code": "unknown_card", "detail": f"Unknown cards: {missing}"}, status=http.HTTP_400_BAD_REQUEST)
        if deck.course_id:
            wrong = [i for i in ids if cards[i].course_id != deck.course_id]
            if wrong:
                return Response({"code": "wrong_course", "detail": f"Cards of another course: {wrong}"}, status=http.HTTP_400_BAD_REQUEST)
        if deck.status == Deck.STATUS_PUBLISHED and not ids:
            return Response({"code": "empty_deck", "detail": "A published deck needs cards."}, status=http.HTTP_400_BAD_REQUEST)
        with transaction.atomic():
            deck = Deck.objects.select_for_update().get(pk=pk)  # same lock as approve and the AI tools
            if deck.ai_generated:
                # Edited cards were not reviewed: clear the approval, and take a live AI deck back to draft.
                Deck.objects.filter(pk=pk).update(approved_by=None, approved_at=None, status=Deck.STATUS_DRAFT)
            # Keep the speaker notes of cards that stay in the deck.
            kept = {dc.card_id: dc for dc in deck.deck_cards.all()}
            deck.deck_cards.all().delete()
            DeckCard.objects.bulk_create([
                DeckCard(
                    deck=deck, card=cards[i], order=n,
                    speaker_notes=kept[i].speaker_notes if i in kept else "",
                    speaker_notes_ar=kept[i].speaker_notes_ar if i in kept else "",
                )
                for n, i in enumerate(ids)
            ])
            _audit(request, "deck.cards", deck, {"count": len(ids)})
        return Response(DeckSerializer(_deck_qs().get(pk=pk)).data)


class AdminDeckSettingsView(StaffView):
    def _get(self, pk):
        try:
            return Deck.objects.get(pk=pk)
        except Deck.DoesNotExist:
            raise Http404

    def get(self, request, pk):
        s, _ = DeckSettings.objects.get_or_create(deck=self._get(pk), defaults={"languages": ["en", "ar"]})
        return Response(DeckSettingsSerializer(s).data)

    def put(self, request, pk):
        deck = self._get(pk)
        s, _ = DeckSettings.objects.get_or_create(deck=deck, defaults={"languages": ["en", "ar"]})
        ser = DeckSettingsSerializer(s, data=request.data, partial=True)
        ser.is_valid(raise_exception=True)
        with transaction.atomic():
            ser.save()
            _audit(request, "deck.settings", deck, {"fields": sorted(ser.validated_data)})
        return Response(DeckSettingsSerializer(s).data)


PROGRAM_SETTINGS_CODE = "programs.program.configure"  # already in permission_catalogue (role-only)


class AdminProgramDeckSettingsView(FlagGatedView):
    """GET or PUT the deck defaults of one program. Needs the catalogue code; 401 anon, 403 without it, 404 flag off."""

    permission_classes = [IsAuthenticated, HasPermission.for_code(PROGRAM_SETTINGS_CODE)]

    def _program(self, pk):
        try:
            return Program.objects.get(pk=pk)
        except Program.DoesNotExist:
            raise Http404

    def get(self, request, pk):
        program = self._program(pk)
        row = ProgramDeckSettings.objects.filter(program=program).first()
        # No row yet: show the defaults, write nothing.
        row = row or ProgramDeckSettings(program=program, languages=["en", "ar"])
        return Response(ProgramDeckSettingsSerializer(row).data)

    def put(self, request, pk):
        program = self._program(pk)
        with transaction.atomic():
            row, _ = ProgramDeckSettings.objects.select_for_update().get_or_create(
                program=program, defaults={"languages": ["en", "ar"]}
            )
            ser = ProgramDeckSettingsSerializer(row, data=request.data, partial=True)
            ser.is_valid(raise_exception=True)
            ser.save(updated_by=request.user)
            record(
                request.user, "program_deck_settings.update", "ProgramDeckSettings", str(program.pk),
                str(row), changes={"fields": sorted(ser.validated_data)}, request=request,
            )
        return Response(ProgramDeckSettingsSerializer(row).data)


NOTE_MAX = 5000


class AdminDeckNotesView(StaffView):
    """Speaker notes per card (presenter only). PUT sends a list of {card_id, speaker_notes, speaker_notes_ar}."""

    def _get(self, pk):
        try:
            return Deck.objects.get(pk=pk)
        except Deck.DoesNotExist:
            raise Http404

    def get(self, request, pk):
        deck = self._get(pk)
        return Response({"notes": [
            {"card_id": dc.card_id, "speaker_notes": dc.speaker_notes, "speaker_notes_ar": dc.speaker_notes_ar}
            for dc in deck.deck_cards.all()
        ]})

    def put(self, request, pk):
        deck = self._get(pk)
        ser = DeckNotesSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        rows = {dc.card_id: dc for dc in deck.deck_cards.all()}
        items = ser.validated_data["notes"]
        unknown = [n["card_id"] for n in items if n["card_id"] not in rows]
        if unknown:
            return Response({"code": "unknown_card", "detail": f"Not in this deck: {unknown}"}, status=http.HTTP_400_BAD_REQUEST)
        with transaction.atomic():
            for n in items:
                dc = rows[n["card_id"]]
                for f in ("speaker_notes", "speaker_notes_ar"):
                    if f in n:
                        setattr(dc, f, n[f])
                dc.save(update_fields=["speaker_notes", "speaker_notes_ar"])
            _audit(request, "deck.notes", deck, {"count": len(items)})
        return self.get(request, pk)


class IsDeckPresenter(BasePermission):
    """Signed in, and the deck owner, staff, or an instructor of a cohort that has a program material for it."""

    def has_permission(self, request, view):
        user = request.user
        if not (user and user.is_authenticated):
            return False
        if user.is_staff:
            return True
        pk = view.kwargs.get("pk")
        # A missing deck is 403 for non-staff too, so ids do not leak.
        if Deck.objects.filter(pk=pk, owner_id=user.pk).exists():
            return True
        from api.programs.materials import instructor_can_present

        return instructor_can_present(user, pk)


class DeckPresentView(FlagGatedView):
    """Presenter and console payload: the same cards a learner sees, plus speaker notes and the plan.

    Deck owner or staff only (403 for others), 404 while DECKS_ENABLED is off. Works on a draft too, so a
    presenter can rehearse before publishing.
    """

    permission_classes = [IsAuthenticated, IsDeckPresenter]

    def get(self, request, pk):
        try:
            deck = _deck_qs().get(pk=pk)
        except Deck.DoesNotExist:
            raise Http404
        rows = list(deck.deck_cards.select_related("card", "card__experience"))
        settings_row = getattr(deck, "settings", None)
        return Response({
            "id": deck.pk,
            "title": deck.title,
            "title_ar": deck.title_ar,
            "status": deck.status,
            "settings": DeckSettingsSerializer(settings_row).data if settings_row else None,
            "cards": [
                {**public_card(dc.card), "speaker_notes": dc.speaker_notes, "speaker_notes_ar": dc.speaker_notes_ar}
                for dc in rows
            ],
        })


def entitled(user, deck):
    """Staff, or an enrolled learner of the deck's course or program (and cohort when set)."""
    if user.is_staff:
        return True
    if deck.course_id and CourseEnrollment.objects.filter(
        user=user, course_id=deck.course_id, status__in=("active", "completed")
    ).exists():
        return True
    if deck.program_id:
        qs = ProgramEnrollment.objects.filter(user=user, program_id=deck.program_id).exclude(
            status=ProgramEnrollment.STATUS_DROPPED
        )
        if deck.cohort_id:
            qs = qs.filter(cohort_id=deck.cohort_id)
        return qs.exists()
    return False


def readable_deck(request, pk):
    """The deck a learner may read: published and entitled (staff any). Anything else is 404, so ids do not leak."""
    try:
        deck = _deck_qs().get(pk=pk)
    except Deck.DoesNotExist:
        raise Http404
    if not request.user.is_staff and deck.status != Deck.STATUS_PUBLISHED:
        raise Http404
    if not entitled(request.user, deck):
        raise Http404
    if deck.course_id and not deck.program_id:
        # RQ-104b: a deck tied to a course follows the course access rule (flag off: no-op).
        # A deck that also belongs to a program keeps the program rule, so cohorts are not locked out.
        from api.courses import access_gate

        access_gate.require_course_access(request, deck.course)
    return deck


class DeckHandoutView(FlagGatedView):
    """E5: PDF handout. Order: sign-in (401), both flags (404), throttle (429), same access as the learner read.

    ?lang=en (default) or ar. Staff and enrolled learners get published decks; no speaker notes, no answer keys.
    """

    permission_classes = [IsAuthenticated]
    throttle_classes = [DeckHandoutThrottle]

    def get_throttles(self):
        # Flag off: no throttle runs, so a 404 request never spends a token. Auth still runs first.
        if not (decks_enabled() and flag_on("DECK_HANDOUT_ENABLED")):
            return []
        return super().get_throttles()

    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)
        if not flag_on("DECK_HANDOUT_ENABLED"):
            raise Http404

    def get(self, request, pk):
        lang = request.query_params.get("lang", "en")
        if lang not in ("en", "ar"):
            return Response({"code": "bad_lang", "detail": "lang must be en or ar.", "detail_ar": "يجب أن تكون اللغة en أو ar."},
                            status=http.HTTP_400_BAD_REQUEST)
        deck = readable_deck(request, pk)
        cards = [public_card(dc.card) for dc in deck.deck_cards.select_related("card", "card__experience")]
        title = (deck.title_ar if lang == "ar" else "") or deck.title
        try:
            pdf = build_handout(title, cards, lang)
        except HandoutFontMissing:
            return Response({"code": "font_missing", "detail": "The handout cannot be made in Arabic: no Arabic font on the server.",
                             "detail_ar": "تعذر إنشاء الملزمة بالعربية: لا يوجد خط عربي على الخادم."},
                            status=http.HTTP_503_SERVICE_UNAVAILABLE)
        resp = HttpResponse(pdf, content_type="application/pdf")
        resp["Content-Disposition"] = f'attachment; filename="deck-{deck.pk}-{lang}.pdf"'
        resp["Cache-Control"] = "private, no-store"
        return resp


class DeckReadView(FlagGatedView):
    """Learner read: published and entitled only. Anything else is 404, so ids do not leak."""

    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        deck = readable_deck(request, pk)
        cards = [dc.card for dc in deck.deck_cards.select_related("card", "card__experience")]
        settings_row = getattr(deck, "settings", None)
        return Response({
            "id": deck.pk,
            "title": deck.title,
            "title_ar": deck.title_ar,
            "course": deck.course_id,
            "lesson": deck.lesson_id,
            "settings": DeckSettingsSerializer(settings_row).data if settings_row else None,
            "cards": [public_card(c) for c in cards],
        })
