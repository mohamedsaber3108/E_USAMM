"""B8a staff API: sponsor proposals under /api/v1/programs/admin/.

sponsors/<id>/proposals/                 GET list, POST write a draft by hand
sponsors/<id>/proposals/ai-draft/        POST ask the AI for a DRAFT
sponsor-proposals/<id>/                  GET, PATCH (draft only; may approve or reject)

Order of answers: anonymous 401, non-staff 403, staff with PROGRAMS_SPONSORS_ENABLED off 404.
Nothing is sent or published. Errors carry code, detail and detail_ar.
"""
from django.http import Http404
from rest_framework import status as http
from rest_framework.response import Response

from . import proposals
from .models_proposal import SponsorProposal
from .views_sponsors import StaffView


class ProposalView(StaffView):
    def handle_exception(self, exc):
        if isinstance(exc, proposals.ProposalRefused):
            en, ar = proposals.MESSAGES[exc.code]
            return Response({"code": exc.code, "detail": en, "detail_en": en, "detail_ar": ar}, status=exc.status)
        return super().handle_exception(exc)


def proposal_data(p):
    # No contact details here, ever.
    return {
        "id": p.pk, "sponsor": p.sponsor_id, "program": p.program_id, "title": p.title,
        "body_en": p.body_en, "body_ar": p.body_ar, "status": p.status, "ai_generated": p.ai_generated,
        "created_at": p.created_at.isoformat(), "updated_at": p.updated_at.isoformat(),
    }


class SponsorProposalsView(ProposalView):
    def get(self, request, pk):
        sponsor = proposals.get_sponsor(pk)
        rows = sponsor.proposals.exclude(status=SponsorProposal.STATUS_GENERATING)[:100]
        return Response({"results": [proposal_data(p) for p in rows]})

    def post(self, request, pk):
        row = proposals.create_manual(proposals.get_sponsor(pk), request.data, request.user, request)
        return Response(proposal_data(row), status=http.HTTP_201_CREATED)


class SponsorProposalAiDraftView(ProposalView):
    def post(self, request, pk):
        row = proposals.generate_draft(pk, request.data, request.user, request)
        return Response(proposal_data(row), status=http.HTTP_201_CREATED)


class ProposalDetailView(ProposalView):
    def _get(self, pk):
        row = SponsorProposal.objects.filter(pk=pk).exclude(status=SponsorProposal.STATUS_GENERATING).first()
        if row is None:
            raise Http404
        return row

    def get(self, request, pk):
        return Response(proposal_data(self._get(pk)))

    def patch(self, request, pk):
        row = proposals.update_draft(self._get(pk), request.data, request.user, request)
        return Response(proposal_data(row))
