"""Decks API (P21-A1). Everything is behind DECKS_ENABLED (off by default).

Order of checks: sign-in and role first (401/403), then the flag (404 when off).
"""
from django.db import transaction
from django.http import Http404
from rest_framework import status as http
from rest_framework.permissions import IsAdminUser, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from api.core.audit import record
from api.courses.models import Card, CourseEnrollment
from api.programs.models import ProgramEnrollment
from services.card_public import public_card

from .flags import decks_enabled
from .models import Deck, DeckCard, DeckSettings
from .serializers import DeckCardsSerializer, DeckSerializer, DeckSettingsSerializer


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
        if request.query_params.get("status") in (Deck.STATUS_DRAFT, Deck.STATUS_PUBLISHED):
            qs = qs.filter(status=request.query_params["status"])
        return Response(DeckSerializer(qs[:200], many=True).data)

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
        with transaction.atomic():
            ser.save()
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
            deck.deck_cards.all().delete()
            DeckCard.objects.bulk_create([DeckCard(deck=deck, card=cards[i], order=n) for n, i in enumerate(ids)])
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


class DeckReadView(FlagGatedView):
    """Learner read: published and entitled only. Anything else is 404, so ids do not leak."""

    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        try:
            deck = _deck_qs().get(pk=pk)
        except Deck.DoesNotExist:
            raise Http404
        if not request.user.is_staff and deck.status != Deck.STATUS_PUBLISHED:
            raise Http404
        if not entitled(request.user, deck):
            raise Http404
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
