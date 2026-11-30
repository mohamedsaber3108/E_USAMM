"""
Legal / Privacy / Consent API.

Public:
  GET  /api/v1/legal/policies/current/      resolve current policies for a context
  GET  /api/v1/legal/policies/<slug>/       current version of one policy
  GET  /api/v1/legal/cookie-categories/     cookie category + definitions
  GET/POST /api/v1/legal/cookie-preferences/ read/save cookie choices (anon ok)
  GET  /api/v1/legal/consent-purposes/      available consent purposes

Authenticated:
  POST /api/v1/legal/policies/accept/       record acceptance of a policy version
  GET  /api/v1/legal/me/acceptances/        my acceptances
  GET  /api/v1/legal/consent/               my consent state
  PUT  /api/v1/legal/consent/               grant/withdraw a purpose
  GET/POST /api/v1/legal/privacy-requests/  list / submit DSAR
  GET  /api/v1/legal/privacy-requests/<id>/ one request
"""

import logging

from django.utils import timezone
from rest_framework import status, generics
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny

from .models import (
    Policy, PolicyVersion, UserPolicyAcceptance,
    ConsentPurpose, ConsentRecord,
    CookieCategory, CookieConsent,
    PrivacyRequest, PrivacyRequestEvent, Processor,
    LegalAuditLog, JURISDICTION_DEFAULT,
)
from .serializers import (
    PolicyVersionSerializer, AcceptPolicySerializer, UserPolicyAcceptanceSerializer,
    ConsentPurposeSerializer, ConsentStateSerializer, UpdateConsentSerializer,
    CookieCategorySerializer, CookieConsentSerializer,
    PrivacyRequestSerializer, ProcessorSerializer,
)

logger = logging.getLogger(__name__)


def _lang(request):
    lang = (request.query_params.get("lang") or "").lower()
    if lang in ("en", "ar"):
        return lang
    accept = request.META.get("HTTP_ACCEPT_LANGUAGE", "")
    return "ar" if accept.startswith("ar") else "en"


class CurrentPoliciesView(APIView):
    """Resolve current versions of all active policies for a context."""

    permission_classes = [AllowAny]

    def get(self, request):
        lang = _lang(request)
        jurisdiction = request.query_params.get("jurisdiction") or JURISDICTION_DEFAULT
        audience = request.query_params.get("audience") or "all"
        # Admin preview of unpublished drafts: staff + ?preview=1 only.
        include_drafts = bool(
            request.query_params.get("preview")
            and request.user.is_authenticated
            and request.user.is_staff
        )

        out = []
        for policy in Policy.objects.filter(is_active=True):
            version = policy.current_version(
                language=lang, jurisdiction=jurisdiction, audience=audience,
                include_drafts=include_drafts,
            )
            if version:
                out.append(PolicyVersionSerializer(version).data)
        return Response({
            "policies": out, "language": lang, "jurisdiction": jurisdiction,
            "audience": audience, "preview": include_drafts,
        })


class PolicyDetailView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, slug):
        lang = _lang(request)
        jurisdiction = request.query_params.get("jurisdiction") or JURISDICTION_DEFAULT
        audience = request.query_params.get("audience") or "all"
        include_drafts = bool(
            request.query_params.get("preview")
            and request.user.is_authenticated
            and request.user.is_staff
        )
        try:
            policy = Policy.objects.get(slug=slug, is_active=True)
        except Policy.DoesNotExist:
            return Response({"detail": "Policy not found."}, status=status.HTTP_404_NOT_FOUND)
        version = policy.current_version(
            language=lang, jurisdiction=jurisdiction, audience=audience,
            include_drafts=include_drafts,
        )
        if not version:
            return Response({"detail": "No published version."}, status=status.HTTP_404_NOT_FOUND)
        return Response(PolicyVersionSerializer(version).data)


class AcceptPolicyView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = AcceptPolicySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        pv_id = serializer.validated_data["policy_version_id"]
        method = serializer.validated_data.get("method", "signup")
        try:
            version = PolicyVersion.objects.get(pk=pv_id)
        except PolicyVersion.DoesNotExist:
            return Response({"detail": "Policy version not found."}, status=status.HTTP_404_NOT_FOUND)

        acceptance, created = UserPolicyAcceptance.objects.get_or_create(
            user=request.user,
            policy_version=version,
            defaults={"method": method, "jurisdiction": version.jurisdiction, "accepted_at": timezone.now()},
        )
        return Response(
            UserPolicyAcceptanceSerializer(acceptance).data,
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )


class MyAcceptancesView(generics.ListAPIView):
    serializer_class = UserPolicyAcceptanceSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return UserPolicyAcceptance.objects.filter(user=self.request.user).select_related(
            "policy_version", "policy_version__policy"
        )


class ConsentPurposesView(generics.ListAPIView):
    serializer_class = ConsentPurposeSerializer
    permission_classes = [AllowAny]
    queryset = ConsentPurpose.objects.filter(is_active=True)


class ConsentView(APIView):
    """GET current consent state; PUT to grant/withdraw a purpose."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        purposes = ConsentPurpose.objects.filter(is_active=True)
        state = []
        for p in purposes:
            latest = (
                ConsentRecord.objects.filter(user=request.user, purpose=p, superseded_at__isnull=True)
                .order_by("-created_at")
                .first()
            )
            state.append({
                "code": p.code,
                "name": p.name,
                "name_ar": p.name_ar,
                "optional": p.optional,
                "granted": bool(latest and latest.status == "granted"),
            })
        return Response(ConsentStateSerializer(state, many=True).data)

    def put(self, request):
        serializer = UpdateConsentSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        code = serializer.validated_data["purpose"]
        granted = serializer.validated_data["granted"]
        try:
            purpose = ConsentPurpose.objects.get(code=code, is_active=True)
        except ConsentPurpose.DoesNotExist:
            return Response({"detail": "Unknown purpose."}, status=status.HTTP_404_NOT_FOUND)

        if not purpose.optional and not granted:
            return Response(
                {"detail": "This purpose is required and cannot be withdrawn."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Supersede the previous active record, then write the new one (full history).
        now = timezone.now()
        ConsentRecord.objects.filter(
            user=request.user, purpose=purpose, superseded_at__isnull=True
        ).update(superseded_at=now)
        ConsentRecord.objects.create(
            user=request.user,
            purpose=purpose,
            status="granted" if granted else "withdrawn",
            source="privacy_center",
        )
        # Audit the consent change (spec §34). No sensitive data recorded.
        LegalAuditLog.objects.create(
            actor=request.user,
            action="consent_granted" if granted else "consent_withdrawn",
            target=f"purpose:{code} user:{request.user.id}",
            metadata={"purpose": code, "granted": granted, "source": "privacy_center"},
        )
        return Response({"purpose": code, "granted": granted})


class CookieCategoriesView(generics.ListAPIView):
    serializer_class = CookieCategorySerializer
    permission_classes = [AllowAny]
    queryset = CookieCategory.objects.all().prefetch_related("cookies")


class CookiePreferencesView(APIView):
    """
    Read/save cookie preferences. Works for anonymous visitors via a client
    'consent_id'. Necessary cookies are always on and never stored as a choice.
    """

    permission_classes = [AllowAny]

    def get(self, request):
        consent_id = request.query_params.get("consent_id", "")
        qs = CookieConsent.objects.all()
        record = None
        if request.user.is_authenticated:
            record = qs.filter(user=request.user).order_by("-created_at").first()
        if not record and consent_id:
            # Only anonymous records can be read by consent_id. A record that
            # belongs to a signed-in user is read through that user's login.
            record = qs.filter(consent_id=consent_id, user__isnull=True).order_by("-created_at").first()
        if not record:
            return Response({"preferences": False, "analytics": False, "marketing": False, "set": False})
        data = CookieConsentSerializer(record).data
        data["set"] = True
        return Response(data)

    def post(self, request):
        if not hasattr(request.data, "get"):
            return Response({"detail": "Send the choice as an object."}, status=400)
        consent_id = request.data.get("consent_id", "")
        policy_version = request.data.get("policy_version", "")
        if not isinstance(consent_id, str) or len(consent_id) > 64:
            return Response({"detail": "consent_id must be text of at most 64 characters."}, status=400)
        if not isinstance(policy_version, (str, int)) or len(str(policy_version)) > 20:
            return Response({"detail": "policy_version must be at most 20 characters."}, status=400)
        if not consent_id and not request.user.is_authenticated:
            return Response({"detail": "consent_id required for anonymous visitors."}, status=400)
        record = CookieConsent.objects.create(
            user=request.user if request.user.is_authenticated else None,
            consent_id=consent_id or f"user-{request.user.id}",
            preferences=bool(request.data.get("preferences", False)),
            analytics=bool(request.data.get("analytics", False)),
            marketing=bool(request.data.get("marketing", False)),
            policy_version=str(policy_version),
        )
        return Response(CookieConsentSerializer(record).data, status=status.HTTP_201_CREATED)


class PrivacyRequestListCreateView(generics.ListCreateAPIView):
    serializer_class = PrivacyRequestSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return PrivacyRequest.objects.filter(user=self.request.user).prefetch_related("events")

    def perform_create(self, serializer):
        req = serializer.save(user=self.request.user, status="submitted")
        PrivacyRequestEvent.objects.create(
            request=req, actor=self.request.user, event="submitted",
            note="Request submitted by user.",
        )
        # Identity-verification gate for high-impact requests (spec §10/§17):
        # deletion/export do NOT auto-execute — they enter an identity-verifying
        # state and require staff action. Access/correction/withdrawal/complaint
        # stay 'submitted'. We never action deletion/export on an email alone.
        if req.request_type in ("deletion", "export"):
            req.status = "verifying"
            req.save(update_fields=["status", "updated_at"])
            PrivacyRequestEvent.objects.create(
                request=req, actor=self.request.user, event="identity_verification_required",
                note="High-impact request (deletion/export) requires identity "
                     "verification before processing.",
            )
        # Audit the DSAR submission (spec §34).
        LegalAuditLog.objects.create(
            actor=self.request.user,
            action=f"privacy_request_{req.request_type}",
            target=f"request:{req.id} user:{self.request.user.id}",
            metadata={"request_type": req.request_type, "status": req.status},
        )


class PrivacyRequestDetailView(generics.RetrieveAPIView):
    serializer_class = PrivacyRequestSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return PrivacyRequest.objects.filter(user=self.request.user).prefetch_related("events")


class ProcessorsView(generics.ListAPIView):
    """Public subprocessor transparency list."""
    serializer_class = ProcessorSerializer
    permission_classes = [AllowAny]
    queryset = Processor.objects.filter(is_active=True)
