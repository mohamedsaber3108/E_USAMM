"""P21-A7 API: AI deck builder, instructor tools, approve. Behind DECKS_ENABLED (off by default).

Order of checks: sign-in and role (401/403), then the flag (404 when off), then the work.
Build and tools: the deck owner or staff (a learner or another instructor gets 403). Approve: staff only.
"""
from django.db import transaction
from django.http import Http404
from django.utils import timezone
from rest_framework import status as http
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from . import ai_builder, instructor_tools
from .ai_builder import DeckAIError
from .models import Deck
from .views import FlagGatedView, IsDeckPresenter, StaffView, _audit, _deck_qs


def _bad(code, en, status):
    return Response({"code": code, "detail": ai_builder.bilingual(code, en)}, status=status)


def _refusal(exc):
    return Response({"code": exc.code, "detail": exc.detail}, status=exc.status)


class PresenterView(FlagGatedView):
    permission_classes = [IsAuthenticated, IsDeckPresenter]

    def deck(self, pk):
        try:
            return _deck_qs().get(pk=pk)
        except Deck.DoesNotExist:
            raise Http404


class DeckBuildView(PresenterView):
    def post(self, request, pk):
        deck = self.deck(pk)
        try:
            report = ai_builder.build_deck(deck, request.data.get("outline"), request.user, request=request)
        except DeckAIError as exc:
            return _refusal(exc)
        return Response(report, status=http.HTTP_201_CREATED)


class DeckToolView(PresenterView):
    def post(self, request, pk, action):
        if action not in instructor_tools.ACTIONS:
            raise Http404
        deck = self.deck(pk)
        try:
            if action == "translate_check":
                return Response(instructor_tools.translate_check(deck, request.user, request=request))
            card_id = request.data.get("card_id")
            if isinstance(card_id, bool) or not isinstance(card_id, int):
                return _bad("bad_card", "card_id must be a number.", http.HTTP_400_BAD_REQUEST)
            out = instructor_tools.apply_tool(
                deck, action, card_id, request.data.get("instruction"), request.user, request=request
            )
        except DeckAIError as exc:
            return _refusal(exc)
        return Response(out, status=http.HTTP_201_CREATED)


class DeckRunOfShowView(PresenterView):
    def get(self, request, pk):
        return Response(instructor_tools.run_of_show(self.deck(pk)))


class DeckRehearsalView(PresenterView):
    def get(self, request, pk):
        return Response(instructor_tools.rehearsal(self.deck(pk)))


class AdminDeckApproveView(StaffView):
    """Staff approve an AI deck. This is the only way an AI deck becomes published."""

    def post(self, request, pk):
        # One transaction, deck row locked (plain query: no select_related, so no nullable join under FOR UPDATE).
        # A tool run or a card edit holds the same lock, so approve cannot race them.
        with transaction.atomic():
            try:
                deck = Deck.objects.select_for_update().get(pk=pk)
            except Deck.DoesNotExist:
                raise Http404
            if not deck.ai_generated:
                return _bad("not_ai_deck", "Only an AI deck needs approval.", http.HTTP_400_BAD_REQUEST)
            if deck.status == Deck.STATUS_PUBLISHED:
                return _bad("published", "Already published.", http.HTTP_409_CONFLICT)
            if not deck.deck_cards.exists():
                return _bad("empty_deck", "Add cards before approving.", http.HTTP_400_BAD_REQUEST)
            if (deck.ai_report or {}).get("status") == "fail":
                return _bad("quality_gate_failed", "The quality check failed.", http.HTTP_400_BAD_REQUEST)
            deck.status = Deck.STATUS_PUBLISHED
            deck.approved_by = request.user
            deck.approved_at = timezone.now()
            deck.save(update_fields=["status", "approved_by", "approved_at", "updated_at"])
            _audit(request, "deck.approve", deck)
        return Response({"id": deck.pk, "status": deck.status, "approved_by": request.user.pk})
