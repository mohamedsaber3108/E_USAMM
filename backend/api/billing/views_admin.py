"""P13C T8 and T9: admin API for features, packages, versions and version compare.

GET needs the catalogue code pricing.view. Writes (T9) need pricing.package.edit and work on
draft versions only: an active or archived version answers 409 with a hint to clone it.
Each write makes one AdminAuditLog row with before and after, in the same transaction.
Both codes are role-only (staff only).
Lists are not paginated: the catalogue is small (tens of rows). Upgrade to the project
paginator if it grows past a few hundred.
"""

from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import IntegrityError, transaction
from rest_framework import status
from rest_framework.exceptions import APIException, NotFound, ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from rest_framework.permissions import BasePermission

from api.core import audit
from api.core.permission_classes import HasPermission
from api.ops import services as ops_services
from api.ops.models import ApprovalRequest

from . import publish
from .models import FeatureDefinition, Package, PackageFeature, PackagePrice
from .serializers import (
    FeatureSerializer,
    FeatureWriteSerializer,
    PackageCreateSerializer,
    PackageVersionSerializer,
    PriceWriteSerializer,
    check_feature_value,
)

CanViewPricing = HasPermission.for_code("pricing.view")
CanEditPricing = HasPermission.for_code("pricing.package.edit")
CanPublishPricing = HasPermission.for_code("pricing.package.publish")


def _versions_qs(code):
    return Package.objects.filter(code=code).prefetch_related("features__feature", "prices").order_by("-version")


class Conflict(APIException):
    status_code = status.HTTP_409_CONFLICT
    default_detail = "Conflict."
    default_code = "conflict"


class VersionNotDraft(Conflict):
    default_detail = "Only a draft version can be edited."
    default_code = "version_not_draft"


class PricingView(APIView):
    """GET needs pricing.view. Any other method needs pricing.package.edit."""

    def get_permissions(self):
        cls = CanViewPricing if self.request.method in ("GET", "HEAD", "OPTIONS") else CanEditPricing
        return [cls()]


PricingReadView = PricingView  # T8 name, kept for the read views below


def _publish_context(versions):
    return {"open_requests": publish.open_requests_for(versions)}


def _django_errors(exc):
    """Turn a model ValidationError into a DRF 400."""
    detail = exc.message_dict if hasattr(exc, "error_dict") else exc.messages
    return ValidationError(detail)


def _audit(request, action, model_name, obj, before, after):
    audit.record(
        request.user, action, model_name, object_id=obj.pk, object_repr=str(obj),
        changes={"before": before, "after": after}, request=request,
    )


def _feature_snapshot(f):
    return FeatureSerializer(f).data


def _price_snapshot(p):
    return {
        "interval": p.interval,
        "amount_minor": p.amount_minor,
        "student_amount_minor": p.student_amount_minor,
        "valid_from": p.valid_from.isoformat(),
    }


def _package_snapshot(p):
    return {
        f: getattr(p, f)
        for f in ("code", "version", "status", "name", "name_ar", "description", "description_ar", "kind", "badge", "sort_order")
    }


def _locked_draft(code, version):
    """Lock one version row and refuse it unless it is a draft. Call inside transaction.atomic()."""
    pkg = Package.objects.select_for_update().filter(code=code, version=version).first()
    if pkg is None:
        raise NotFound("Version not found.")
    if pkg.status != "draft":
        raise VersionNotDraft(
            {
                "detail": f"{pkg} is {pkg.status}. Only a draft can be edited.",
                "hint": f"Clone it with POST /api/v1/pricing/admin/packages/{code}/clone/ and edit the new draft.",
            }
        )
    return pkg


class AdminFeatureListView(PricingView):
    def get(self, request):
        return Response(FeatureSerializer(FeatureDefinition.objects.all(), many=True).data)

    def post(self, request):
        ser = FeatureWriteSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        with transaction.atomic():
            feature = FeatureDefinition(**ser.validated_data)
            try:
                feature.full_clean()
                feature.save()
            except DjangoValidationError as exc:
                raise _django_errors(exc)
            _audit(request, "create", "FeatureDefinition", feature, None, _feature_snapshot(feature))
        return Response(FeatureSerializer(feature).data, status=status.HTTP_201_CREATED)


class AdminFeatureDetailView(PricingView):
    """PATCH one feature. The key cannot change once a package uses it; neither can the value type."""

    def patch(self, request, key):
        with transaction.atomic():
            feature = FeatureDefinition.objects.select_for_update().filter(key=key).first()
            if feature is None:
                raise NotFound("Feature not found.")
            ser = FeatureWriteSerializer(feature, data=request.data, partial=True)
            ser.is_valid(raise_exception=True)
            before = _feature_snapshot(feature)
            data = ser.validated_data
            if "value_type" in data and data["value_type"] != feature.value_type and feature.package_values.exists():
                raise ValidationError({"value_type": "The value type cannot change once a package uses this feature."})
            for name, value in data.items():
                setattr(feature, name, value)
            if "default_value" in data or "value_type" in data:
                try:
                    check_feature_value(feature.value_type, feature.default_value)
                except ValidationError as exc:
                    raise ValidationError({"default_value": exc.detail})
            try:
                feature.full_clean()
                feature.save()
            except DjangoValidationError as exc:
                raise _django_errors(exc)
            _audit(request, "update", "FeatureDefinition", feature, before, _feature_snapshot(feature))
        return Response(FeatureSerializer(feature).data)


class AdminPackageListView(PricingReadView):
    """One row per package code, newest display fields first. One query."""

    def get(self, request):
        rows = {}
        for p in Package.objects.order_by("code", "-version"):
            row = rows.get(p.code)
            if row is None:
                row = rows[p.code] = {
                    "code": p.code,
                    "name": p.name,
                    "name_ar": p.name_ar,
                    "kind": p.kind,
                    "badge": p.badge,
                    "sort_order": p.sort_order,
                    "latest_version": p.version,
                    "latest_status": p.status,
                    "active_version": None,
                    "versions": 0,
                }
            row["versions"] += 1
            if p.status == "active" and row["active_version"] is None:
                row["active_version"] = p.version
        return Response(sorted(rows.values(), key=lambda r: (r["sort_order"], r["code"])))

    def post(self, request):
        """Create a new package code as a draft version 1."""
        ser = PackageCreateSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        try:
            with transaction.atomic():
                if Package.objects.filter(code=ser.validated_data["code"]).exists():
                    raise ValidationError({"code": "A package with this code already exists. Clone it instead."})
                pkg = Package.objects.create(version=1, status="draft", **ser.validated_data)
                _audit(request, "create", "Package", pkg, None, _package_snapshot(pkg))
        except IntegrityError:
            raise Conflict({"detail": "This package was created at the same time by someone else."})
        return Response(PackageVersionSerializer(pkg).data, status=status.HTTP_201_CREATED)


class AdminPackageVersionsView(PricingReadView):
    def get(self, request, code):
        versions = list(_versions_qs(code))
        if not versions:
            raise NotFound("Package not found.")
        return Response(PackageVersionSerializer(versions, many=True, context=_publish_context(versions)).data)


class AdminPackageCloneView(PricingView):
    """POST: copy a version (default: the newest) into a new draft with version + 1."""

    def post(self, request, code):
        raw = request.data.get("from_version") if hasattr(request.data, "get") else None
        try:
            with transaction.atomic():
                # Lock every version of the code so two clones cannot take the same number.
                versions = list(Package.objects.select_for_update().filter(code=code).order_by("-version"))
                if not versions:
                    raise NotFound("Package not found.")
                source = versions[0]
                if raw is not None:
                    if isinstance(raw, bool) or not isinstance(raw, int):
                        raise ValidationError({"from_version": "A whole version number is required."})
                    source = next((v for v in versions if v.version == raw), None)
                    if source is None:
                        raise NotFound("Version not found.")
                copy = source.new_version()
                _audit(
                    request, "create", "Package", copy,
                    {"cloned_from": source.version},
                    {**_package_snapshot(copy), "cloned_from": source.version,
                     "features": copy.features.count(), "prices": copy.prices.count()},
                )
        except IntegrityError:
            raise Conflict({"detail": "Another clone was made at the same time. Try again."})
        return Response(
            PackageVersionSerializer(_versions_qs(code).get(pk=copy.pk)).data, status=status.HTTP_201_CREATED
        )


class AdminVersionFeaturesView(PricingView):
    """PUT {"values": {key: value}}: set feature values on a draft. A null value removes the row."""

    def put(self, request, code, version):
        values = request.data.get("values") if hasattr(request.data, "get") else None
        if not isinstance(values, dict) or not values:
            raise ValidationError({"values": "Send an object of feature key to value."})
        with transaction.atomic():
            pkg = _locked_draft(code, version)
            features = {f.key: f for f in FeatureDefinition.objects.filter(key__in=list(values))}
            errors = {}
            for key, value in values.items():
                feature = features.get(key)
                if feature is None:
                    errors[key] = "Unknown feature."
                elif value is not None:
                    try:
                        check_feature_value(feature.value_type, value)
                    except ValidationError as exc:
                        errors[key] = exc.detail
            if errors:
                raise ValidationError(errors)
            rows = {pf.feature_id: pf for pf in pkg.features.select_related("feature")}
            before, after = {}, {}
            for key, value in values.items():
                feature = features[key]
                row = rows.get(feature.pk)
                before[key] = row.value if row else None
                if value is None:
                    if row:
                        row.delete()
                elif row:
                    row.value = value
                    row.save()
                else:
                    PackageFeature.objects.create(package=pkg, feature=feature, value=value)
                after[key] = value
            _audit(request, "update", "PackageFeature", pkg, before, after)
        return Response(PackageVersionSerializer(_versions_qs(code).get(pk=pkg.pk), context=_publish_context([pkg])).data)


class AdminVersionPricesView(PricingView):
    """PUT {"prices": [...]}: replace the whole price list of a draft. Minor units, whole numbers."""

    def put(self, request, code, version):
        items = request.data.get("prices") if hasattr(request.data, "get") else None
        if not isinstance(items, list):
            raise ValidationError({"prices": "Send a list of prices."})
        ser = PriceWriteSerializer(data=items, many=True)
        ser.is_valid(raise_exception=True)
        seen = set()
        for item in ser.validated_data:
            key = (item["interval"], item["valid_from"])
            if key in seen:
                raise ValidationError({"prices": "Two prices have the same interval and valid_from."})
            seen.add(key)
        with transaction.atomic():
            pkg = _locked_draft(code, version)
            old = list(pkg.prices.all())
            before = [_price_snapshot(p) for p in old]
            try:
                for p in old:
                    p.delete()
                new = [PackagePrice.objects.create(package=pkg, **item) for item in ser.validated_data]
            except DjangoValidationError as exc:
                raise _django_errors(exc)
            _audit(request, "update", "PackagePrice", pkg, before, [_price_snapshot(p) for p in new])
        return Response(PackageVersionSerializer(_versions_qs(code).get(pk=pkg.pk), context=_publish_context([pkg])).data)


def _version_number(request, name):
    raw = request.query_params.get(name)
    try:
        value = int(raw)
    except (TypeError, ValueError):
        raise ValidationError({name: "A whole version number is required."})
    if value < 1:
        raise ValidationError({name: "A whole version number is required."})
    return value


def diff_versions(a, b):
    """Feature and price diff from version a to version b (both serialized dicts)."""
    fa = {f["key"]: f["value"] for f in a["features"]}
    fb = {f["key"]: f["value"] for f in b["features"]}
    features = {
        "added": [{"key": k, "value": fb[k]} for k in sorted(fb.keys() - fa.keys())],
        "removed": [{"key": k, "value": fa[k]} for k in sorted(fa.keys() - fb.keys())],
        "changed": [
            {"key": k, "from": fa[k], "to": fb[k]} for k in sorted(fa.keys() & fb.keys()) if fa[k] != fb[k]
        ],
    }

    def price_map(version):
        return {
            (p["interval"], str(p["valid_from"])): {
                "interval": p["interval"],
                "valid_from": p["valid_from"],
                "amount_minor": p["amount_minor"],
                "student_amount_minor": p["student_amount_minor"],
            }
            for p in version["prices"]
        }

    pa, pb = price_map(a), price_map(b)
    prices = {
        "added": [pb[k] for k in sorted(pb.keys() - pa.keys())],
        "removed": [pa[k] for k in sorted(pa.keys() - pb.keys())],
        "changed": [
            {"interval": pa[k]["interval"], "valid_from": pa[k]["valid_from"],
             "from": {"amount_minor": pa[k]["amount_minor"], "student_amount_minor": pa[k]["student_amount_minor"]},
             "to": {"amount_minor": pb[k]["amount_minor"], "student_amount_minor": pb[k]["student_amount_minor"]}}
            for k in sorted(pa.keys() & pb.keys())
            if (pa[k]["amount_minor"], pa[k]["student_amount_minor"]) != (pb[k]["amount_minor"], pb[k]["student_amount_minor"])
        ],
    }
    return {"features": features, "prices": prices}


class AdminVersionPublishView(APIView):
    """POST {"reason"}: ask for approval to publish a draft. 202 with the approval id."""

    permission_classes = [CanPublishPricing]

    def post(self, request, code, version):
        reason = request.data.get("reason") if hasattr(request.data, "get") else None
        if not isinstance(reason, str) or not reason.strip():
            raise ValidationError({"reason": "A reason is required."})
        pkg = Package.objects.filter(code=code, version=version).first()
        if pkg is None:
            raise NotFound("Version not found.")
        try:
            req = publish.request_publish(pkg, request.user, reason)
        except DjangoValidationError as exc:
            raise Conflict({"detail": " ".join(exc.messages)})
        return Response({"approval_id": req.pk, "status": req.status}, status=status.HTTP_202_ACCEPTED)


class IsActiveSuperuser(BasePermission):
    def has_permission(self, request, view):
        u = request.user
        return bool(u and u.is_authenticated and u.is_active and u.is_staff and u.is_superuser)


class AdminApprovalDecideView(APIView):
    """POST {"approve": bool, "note"}: decide a pricing approval. Superuser only, never your own request.

    Approve also publishes the version in the same transaction. If the draft changed after the
    request, nothing is published, the request is cancelled and the answer is 409.
    """

    permission_classes = [IsActiveSuperuser]

    def post(self, request, pk):
        approve = request.data.get("approve") if hasattr(request.data, "get") else None
        if not isinstance(approve, bool):
            raise ValidationError({"approve": "Send true or false."})
        note = request.data.get("note", "")
        if not isinstance(note, str):
            raise ValidationError({"note": "A text note is required."})
        req = ApprovalRequest.objects.filter(pk=pk, kind="pricing").first()
        if req is None:
            raise NotFound("Approval not found.")
        try:
            with transaction.atomic():
                req = ops_services.decide(req, request.user, approve, note)
                if approve:
                    publish.execute_publish(req, request.user)
                    req.refresh_from_db()
        except publish.PayloadChanged as exc:
            publish.cancel_stale(req, request.user)
            raise Conflict({"detail": " ".join(exc.messages), "code": "payload_changed"})
        except DjangoValidationError as exc:
            raise Conflict({"detail": " ".join(exc.messages)})
        return Response({"approval_id": req.pk, "status": req.status})


class AdminPackageCompareView(PricingReadView):
    def get(self, request, code):
        va, vb = _version_number(request, "a"), _version_number(request, "b")
        found = {p.version: p for p in _versions_qs(code).filter(version__in={va, vb})}
        if va not in found or vb not in found:
            raise NotFound("Version not found.")
        a = PackageVersionSerializer(found[va]).data
        b = PackageVersionSerializer(found[vb]).data
        return Response({"code": code, "a": va, "b": vb, **diff_versions(a, b)})
