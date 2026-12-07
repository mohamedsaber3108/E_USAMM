import logging
from rest_framework import serializers
from .models import (
    Course,
    CourseCategory,
    Card,
    CourseEnrollment,
    CardProgress,
    CourseReview,
    CourseMedia,
    Certificate,
    CertificateTemplate,
    Domain,
)
from api.payments.pricing import course_price_payload

logger = logging.getLogger(__name__)


def get_image_url(image_field):
    """Safely get URL from an image field."""
    if image_field and hasattr(image_field, 'url'):
        return image_field.url
    return None


def get_webp_srcset(obj, source_field='thumbnail'):
    """
    Generate srcset string for responsive WebP images.
    Returns dict with srcset and sizes for frontend use.
    """
    srcset = []
    
    # Small thumbnail (200px)
    small_field = getattr(obj, f'{source_field}_small', None)
    if small_field:
        small_url = get_image_url(small_field)
        if small_url:
            srcset.append(f"{small_url} 200w")
    
    # Standard WebP (400px)
    webp_field = getattr(obj, f'{source_field}_webp', None)
    if webp_field:
        webp_url = get_image_url(webp_field)
        if webp_url:
            srcset.append(f"{webp_url} 400w")
    
    # Retina WebP (800px)
    retina_field = getattr(obj, f'{source_field}_webp_retina', None)
    if retina_field:
        retina_url = get_image_url(retina_field)
        if retina_url:
            srcset.append(f"{retina_url} 800w")
    
    return {
        'srcset': ', '.join(srcset) if srcset else None,
        'sizes': '(max-width: 640px) 200px, (max-width: 1024px) 400px, 800px',
    }


def get_lang(context):
    """Extract language from request: ?lang= param or Accept-Language header."""
    request = context.get("request")
    if not request:
        return "en"

    # Handle both DRF Request and Django WSGIRequest
    if hasattr(request, 'query_params'):
        # DRF Request object
        lang = request.query_params.get("lang") or ""
    else:
        # Django WSGIRequest object
        lang = request.GET.get("lang") or ""

    if lang in ("ar", "en"):
        return lang
    accept = request.META.get("HTTP_ACCEPT_LANGUAGE", "")
    if accept.startswith("ar"):
        return "ar"
    return "en"


def localized(obj, field, context):
    """Return Arabic field value if lang=ar and field is populated, else English."""
    lang = get_lang(context)
    if lang == "ar":
        ar_value = getattr(obj, f"{field}_ar", None)
        if ar_value:
            return ar_value
    return getattr(obj, field)


class CourseCategorySerializer(serializers.ModelSerializer):
    subcategories = serializers.SerializerMethodField()
    course_count = serializers.SerializerMethodField()
    name = serializers.SerializerMethodField()
    description = serializers.SerializerMethodField()

    class Meta:
        model = CourseCategory
        fields = [
            "id",
            "name",
            "slug",
            "parent",
            "description",
            "icon",
            "order",
            "subcategories",
            "course_count",
        ]

    def get_name(self, obj):
        return localized(obj, "name", self.context)

    def get_description(self, obj):
        return localized(obj, "description", self.context)

    def get_subcategories(self, obj):
        children = obj.subcategories.filter(is_active=True)
        return CourseCategorySerializer(children, many=True, context=self.context).data

    def get_course_count(self, obj):
        return obj.courses.filter(status="published").count()


def _learner_details(obj, details, context):
    """Details for the legacy card payloads. Non-staff get server-only keys removed.

    Quiz cards use the allow-list from card_public (plus the deny-list at depth).
    Other types use the deny-list only, so legacy display fields keep working.
    Knowledge cards keep "explanation": there it is lesson text, not an answer.
    No request in context means stripped (fails closed).
    """
    request = context.get("request") if context else None
    user = getattr(request, "user", None)
    if user is not None and (getattr(user, "is_staff", False) or getattr(user, "is_superuser", False)):
        return details
    from services.card_public import public_details, strip_server_only

    if obj.card_type == "quiz":
        return public_details("quiz", details)  # non-dict gives {}
    cleaned = strip_server_only(details)
    if obj.card_type == "knowledge" and isinstance(details, dict):
        for k, v in details.items():
            if str(k).lower() == "explanation":
                cleaned[k] = v
    return cleaned


class CardSerializer(serializers.ModelSerializer):
    title = serializers.SerializerMethodField()
    content = serializers.SerializerMethodField()
    details = serializers.SerializerMethodField()

    class Meta:
        model = Card
        fields = [
            "id",
            "card_id",
            "card_type",
            "title",
            "content",
            "details",
            "points",
            "order",
            "is_preview",
        ]

    def get_title(self, obj):
        return localized(obj, "title", self.context)

    def get_content(self, obj):
        return localized(obj, "content", self.context)

    def get_details(self, obj):
        lang = get_lang(self.context)
        if lang == "ar" and obj.details_ar:
            return _learner_details(obj, obj.details_ar, self.context)
        return _learner_details(obj, obj.details, self.context)


class CardWithProgressSerializer(serializers.ModelSerializer):
    title = serializers.SerializerMethodField()
    content = serializers.SerializerMethodField()
    details = serializers.SerializerMethodField()
    is_revealed = serializers.SerializerMethodField()
    is_completed = serializers.SerializerMethodField()
    user_answer = serializers.SerializerMethodField()
    is_correct = serializers.SerializerMethodField()

    class Meta:
        model = Card
        fields = [
            "id",
            "card_id",
            "card_type",
            "title",
            "content",
            "details",
            "points",
            "order",
            "is_preview",
            "lesson_id",
            "is_revealed",
            "is_completed",
            "user_answer",
            "is_correct",
        ]

    def get_title(self, obj):
        return localized(obj, "title", self.context)

    def get_content(self, obj):
        return localized(obj, "content", self.context)

    def get_details(self, obj):
        lang = get_lang(self.context)
        if lang == "ar" and obj.details_ar:
            return _learner_details(obj, obj.details_ar, self.context)
        return _learner_details(obj, obj.details, self.context)

    def _get_progress(self, obj):
        enrollment = self.context.get("enrollment")
        if not enrollment:
            return None
        try:
            return obj.progress_records.get(enrollment=enrollment)
        except CardProgress.DoesNotExist:
            return None

    def get_is_revealed(self, obj):
        p = self._get_progress(obj)
        return p.is_revealed if p else False

    def get_is_completed(self, obj):
        p = self._get_progress(obj)
        return p.is_completed if p else False

    def get_user_answer(self, obj):
        p = self._get_progress(obj)
        return p.user_answer if p else None

    def get_is_correct(self, obj):
        p = self._get_progress(obj)
        return p.is_correct if p else None


class CourseListSerializer(serializers.ModelSerializer):
    category_name = serializers.SerializerMethodField()
    instructor_name = serializers.SerializerMethodField()
    is_enrolled = serializers.SerializerMethodField()
    user_progress = serializers.SerializerMethodField()
    title = serializers.SerializerMethodField()
    subtitle = serializers.SerializerMethodField()
    learning_outcomes = serializers.SerializerMethodField()
    # Pricing: EGP base is canonical; quotes in other currencies are derived
    # on the fly by the central pricing service (never stored per currency).
    currency = serializers.SerializerMethodField()
    is_free = serializers.SerializerMethodField()
    base_price_egp = serializers.SerializerMethodField()
    price_quotes = serializers.SerializerMethodField()
    # WebP responsive image fields
    thumbnail_webp = serializers.SerializerMethodField()
    thumbnail_webp_retina = serializers.SerializerMethodField()
    thumbnail_small = serializers.SerializerMethodField()
    thumbnail_srcset = serializers.SerializerMethodField()
    # SmartResize thumbnails (Phase 11 Performance Optimization)
    thumbnail_sm = serializers.SerializerMethodField()
    thumbnail_md = serializers.SerializerMethodField()

    class Meta:
        model = Course
        fields = [
            "id",
            "title",
            "slug",
            "subtitle",
            "thumbnail",
            "thumbnail_webp",
            "thumbnail_webp_retina",
            "thumbnail_small",
            "thumbnail_srcset",
            "thumbnail_sm",
            "thumbnail_md",
            "category",
            "category_name",
            "difficulty",
            "pricing_type",
            "price",
            "currency",
            "is_free",
            "base_price_egp",
            "price_quotes",
            "duration_hours",
            "total_cards",
            "total_points",
            "enrollment_count",
            "average_rating",
            "is_featured",
            "instructor_name",
            "is_enrolled",
            "user_progress",
            "learning_outcomes",
            "structure_version",  # read-only; the guided path (/learn/) exists for 2 only
        ]
        read_only_fields = ["structure_version"]

    def get_currency(self, obj):
        return course_price_payload(obj)["currency"]

    def get_is_free(self, obj):
        return course_price_payload(obj)["is_free"]

    def get_base_price_egp(self, obj):
        return course_price_payload(obj)["base_price_egp"]

    def get_price_quotes(self, obj):
        return course_price_payload(obj)["price_quotes"]

    def get_title(self, obj):
        return localized(obj, "title", self.context)

    def get_subtitle(self, obj):
        return localized(obj, "subtitle", self.context)

    def get_learning_outcomes(self, obj):
        lang = get_lang(self.context)
        if lang == "ar" and obj.what_you_learn_ar:
            return obj.what_you_learn_ar
        return obj.learning_outcomes

    def get_category_name(self, obj):
        if not obj.category:
            return ""
        lang = get_lang(self.context)
        if lang == "ar" and getattr(obj.category, "name_ar", None):
            return obj.category.name_ar
        return obj.category.name

    def get_instructor_name(self, obj):
        return (
            f"{obj.instructor.first_name} {obj.instructor.last_name}".strip()
            or obj.instructor.email
        )

    def get_is_enrolled(self, obj):
        request = self.context.get("request")
        if request and request.user.is_authenticated:
            return obj.enrollments.filter(user=request.user).exists()
        return False

    def get_user_progress(self, obj):
        request = self.context.get("request")
        if request and request.user.is_authenticated:
            enrollment = obj.enrollments.filter(user=request.user).first()
            if enrollment:
                return {
                    "progress_percentage": float(enrollment.progress_percentage),
                    "cards_revealed": enrollment.cards_revealed,
                    "points_earned": enrollment.points_earned,
                    "status": enrollment.status,
                }
        return None

    def to_representation(self, instance):
        data = super().to_representation(instance)
        request = self.context.get('request')
        if not request or not getattr(request.user, 'is_staff', False):
            data.pop('enrollment_count', None)
        return data

    def get_thumbnail_webp(self, obj):
        """Return WebP thumbnail URL (400px)"""
        return get_image_url(getattr(obj, 'thumbnail_webp', None))

    def get_thumbnail_webp_retina(self, obj):
        """Return WebP thumbnail URL (800px for retina)"""
        return get_image_url(getattr(obj, 'thumbnail_webp_retina', None))

    def get_thumbnail_small(self, obj):
        """Return small WebP thumbnail URL (200px)"""
        return get_image_url(getattr(obj, 'thumbnail_small', None))

    def get_thumbnail_srcset(self, obj):
        """Return srcset string for responsive images"""
        return get_webp_srcset(obj, 'thumbnail')

    def get_thumbnail_sm(self, obj):
        """Return SmartResize thumbnail URL (400x250) for better composition"""
        return get_image_url(getattr(obj, 'thumbnail_sm', None))

    def get_thumbnail_md(self, obj):
        """Return SmartResize thumbnail URL (800x500) for larger displays"""
        return get_image_url(getattr(obj, 'thumbnail_md', None))


class CourseDetailSerializer(CourseListSerializer):
    category = CourseCategorySerializer(read_only=True)
    card_breakdown = serializers.SerializerMethodField()
    reviews_summary = serializers.SerializerMethodField()
    preview_cards = serializers.SerializerMethodField()
    description = serializers.SerializerMethodField()
    related_concepts = serializers.SerializerMethodField()

    class Meta(CourseListSerializer.Meta):
        fields = CourseListSerializer.Meta.fields + [
            "description",
            "cover_image",
            "age_group",
            "language",
            "prerequisites",
            "instructor_bio",
            "published_at",
            "card_breakdown",
            "reviews_summary",
            "preview_cards",
            "related_concepts",
        ]

    def get_description(self, obj):
        return localized(obj, "description", self.context)

    def get_card_breakdown(self, obj):
        cards = obj.cards.filter(is_active=True)
        return {
            "knowledge": cards.filter(card_type="knowledge").count(),
            "quiz": cards.filter(card_type="quiz").count(),
            "action": cards.filter(card_type="action").count(),
            "discussion": cards.filter(card_type="discussion").count(),
            "power": cards.filter(card_type="power").count(),
        }

    def get_reviews_summary(self, obj):
        reviews = obj.reviews.filter(is_approved=True)
        count = reviews.count()
        if count == 0:
            return {"count": 0, "average": 0, "distribution": {}}
        from django.db.models import Avg, Count

        avg = reviews.aggregate(avg=Avg("rating"))["avg"] or 0
        dist = {}
        for i in range(1, 6):
            dist[str(i)] = reviews.filter(rating=i).count()
        return {"count": count, "average": round(float(avg), 2), "distribution": dist}

    def get_preview_cards(self, obj):
        cards = obj.cards.filter(is_active=True, is_preview=True)
        return CardSerializer(cards, many=True, context=self.context).data

    def get_related_concepts(self, obj):
        """
        Phase 1.3 Concept Graph integration: surfaces which concepts this
        course covers, and any directly-related concepts from the graph.
        Additive/read-only — returns an empty list for courses with no
        CourseConceptMap rows yet (no data migration required for existing
        courses; this is a net-new, opt-in feature).
        """
        try:
            from services.concept_graph_service import (
                get_concepts_for_content,
                get_related_concepts,
            )
            covered = get_concepts_for_content(obj)
            related_ids = set()
            related = []
            for concept in covered:
                for r in get_related_concepts(concept):
                    if r.pk not in related_ids and r.pk not in {c.pk for c in covered}:
                        related_ids.add(r.pk)
                        related.append(r)
            return {
                "covered": [
                    {"id": c.pk, "name_en": c.name_en, "name_ar": c.name_ar}
                    for c in covered
                ],
                "related": [
                    {"id": c.pk, "name_en": c.name_en, "name_ar": c.name_ar}
                    for c in related
                ],
            }
        except Exception:
            logger.exception(
                "Concept graph lookup failed for course id=%s; "
                "returning empty related_concepts rather than failing the request.",
                getattr(obj, "id", None),
            )
            return {"covered": [], "related": []}


class CourseContentSerializer(serializers.ModelSerializer):
    cards = serializers.SerializerMethodField()
    enrollment = serializers.SerializerMethodField()
    title = serializers.SerializerMethodField()

    class Meta:
        model = Course
        fields = [
            "id",
            "title",
            "slug",
            "total_cards",
            "total_points",
            "cards",
            "enrollment",
            "learning_mode",
            "next_card_id",
        ]

    next_card_id = serializers.SerializerMethodField()

    def _guided(self, obj):
        if "_guided_cache" not in self.__dict__:
            from .guided import guided_state
            request = self.context.get("request")
            self.__dict__["_guided_cache"] = guided_state(obj, self.context.get("enrollment"), getattr(request, "user", None))
        return self.__dict__["_guided_cache"]

    def get_title(self, obj):
        return localized(obj, "title", self.context)

    def get_next_card_id(self, obj):
        return self._guided(obj).next_card_id

    def get_cards(self, obj):
        cards = obj.cards.filter(is_active=True).order_by("order", "id")
        enrollment = self.context.get("enrollment")
        data = CardWithProgressSerializer(
            cards, many=True, context={"enrollment": enrollment, "request": self.context.get("request")}
        ).data
        locked = self._guided(obj).locked
        for row in data:
            row["locked"] = row["id"] in locked
            if row["locked"]:
                # A locked card shows its title and type only, never its content or answer.
                for key in ("content", "details", "user_answer", "is_correct"):
                    if key in row:
                        row[key] = None
        return data

    def get_enrollment(self, obj):
        enrollment = self.context.get("enrollment")
        if enrollment:
            return EnrollmentSerializer(enrollment).data
        return None


class EnrollmentSerializer(serializers.ModelSerializer):
    course_title = serializers.SerializerMethodField()
    course_slug = serializers.CharField(source="course.slug", read_only=True)
    course_thumbnail = serializers.ImageField(source="course.thumbnail", read_only=True)
    course_category = serializers.SerializerMethodField()
    course_total_cards = serializers.IntegerField(
        source="course.total_cards", read_only=True
    )
    course_total_points = serializers.IntegerField(
        source="course.total_points", read_only=True
    )
    course_structure_version = serializers.IntegerField(
        source="course.structure_version", read_only=True
    )

    class Meta:
        model = CourseEnrollment
        fields = [
            "id",
            "course",
            "course_title",
            "course_slug",
            "course_thumbnail",
            "course_category",
            "course_total_cards",
            "course_total_points",
            "course_structure_version",
            "status",
            "progress_percentage",
            "cards_revealed",
            "points_earned",
            "enrolled_at",
            "last_accessed_at",
            "completed_at",
        ]

    def get_course_title(self, obj):
        return localized(obj.course, "title", self.context)

    def get_course_category(self, obj):
        if not obj.course.category:
            return ""
        return localized(obj.course.category, "name", self.context)


class ReviewSerializer(serializers.ModelSerializer):
    user_name = serializers.SerializerMethodField()

    class Meta:
        model = CourseReview
        fields = [
            "id",
            "user",
            "course",
            "rating",
            "review_text",
            "is_approved",
            "created_at",
            "user_name",
        ]
        read_only_fields = ["user", "is_approved", "created_at"]

    def get_user_name(self, obj):
        return f"{obj.user.first_name} {obj.user.last_name}".strip() or "Anonymous"

    def create(self, validated_data):
        validated_data["user"] = self.context["request"].user
        return super().create(validated_data)


# ============================================================================
# CERTIFICATE SERIALIZERS
# ============================================================================


class CertificateTemplateSerializer(serializers.ModelSerializer):
    """Serializer for Certificate Template"""

    class Meta:
        model = CertificateTemplate
        fields = [
            "id",
            "name",
            "description",
            "is_active",
            "is_default",
            "orientation",
            "background_image",
            "logo_image",
            "signature_image",
            "primary_color",
            "secondary_color",
            "text_color",
            "title_text",
            "congratulations_message",
            "footer_text",
            "signature_name",
            "signature_title",
            "show_trophy",
            "show_badge",
            "show_qr_code",
            "title_font_size",
            "name_font_size",
            "body_font_size",
            "usage_count",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["usage_count", "created_at", "updated_at"]


class CertificateListSerializer(serializers.ModelSerializer):
    """Serializer for Certificate list view"""

    user = serializers.SerializerMethodField()
    course = serializers.SerializerMethodField()
    pdf_file = serializers.SerializerMethodField()
    status = serializers.SerializerMethodField()
    created_at = serializers.DateTimeField(source="issued_date", read_only=True)

    class Meta:
        model = Certificate
        fields = [
            "id",
            "certificate_id",
            "user",
            "course",
            "issued_date",
            "completion_date",
            "final_score",
            "total_xp_earned",
            "time_spent_minutes",
            "download_count",
            "status",
            "pdf_file",
            "share_url",
            "verification_code",
            "is_public",
            "created_at",
        ]

    def get_user(self, obj):
        return {
            "id": obj.user.id,
            "first_name": obj.user.first_name,
            "last_name": obj.user.last_name,
            "email": obj.user.email,
        }

    def get_course(self, obj):
        return {
            "id": obj.course.id,
            "title": localized(obj.course, "title", self.context),
            "slug": obj.course.slug,
        }

    def get_pdf_file(self, obj):
        if obj.pdf_file:
            request = self.context.get("request")
            if request:
                return request.build_absolute_uri(obj.pdf_file.url)
            return obj.pdf_file.url
        return None

    def get_status(self, obj):
        """Return certificate status"""
        if obj.is_revoked:
            return "revoked"
        return "valid"


class CertificateDetailSerializer(serializers.ModelSerializer):
    """Serializer for Certificate detail view"""

    user = serializers.SerializerMethodField()
    course = serializers.SerializerMethodField()
    template = CertificateTemplateSerializer(read_only=True)
    pdf_url = serializers.SerializerMethodField()
    status = serializers.SerializerMethodField()

    class Meta:
        model = Certificate
        fields = [
            "id",
            "certificate_id",
            "verification_code",
            "user",
            "course",
            "template",
            "issued_date",
            "completion_date",
            "final_score",
            "total_xp_earned",
            "time_spent_minutes",
            "pdf_url",
            "share_url",
            "download_count",
            "metadata",
            "is_public",
            "status",
            "is_revoked",
            "revoked_reason",
            "revoked_date",
        ]

    def get_user(self, obj):
        """Return user basic info"""
        return {
            "id": obj.user.id,
            "full_name": obj.user.get_full_name(),
            "email": obj.user.email,
            "avatar": getattr(obj.user, "avatar", None),
        }

    def get_course(self, obj):
        """Return course basic info"""
        return {
            "id": obj.course.id,
            "title": localized(obj.course, "title", self.context),
            "slug": obj.course.slug,
            "thumbnail": obj.course.thumbnail.url if obj.course.thumbnail else None,
        }

    def get_pdf_url(self, obj):
        """Return PDF download URL"""
        if obj.pdf_file:
            request = self.context.get("request")
            if request:
                return request.build_absolute_uri(obj.pdf_file.url)
            return obj.pdf_file.url
        return None

    def get_status(self, obj):
        """Return certificate status"""
        if obj.is_revoked:
            return {
                "status": "revoked",
                "reason": obj.revoked_reason,
                "revoked_date": obj.revoked_date,
            }
        return {"status": "valid"}


class CertificateVerificationSerializer(serializers.ModelSerializer):
    """Serializer for public certificate verification"""

    user_name = serializers.CharField(source="user.get_full_name", read_only=True)
    course_title = serializers.SerializerMethodField()
    is_valid = serializers.SerializerMethodField()

    class Meta:
        model = Certificate
        fields = [
            "certificate_id",
            "user_name",
            "course_title",
            "issued_date",
            "completion_date",
            "final_score",
            "is_valid",
            "is_revoked",
        ]

    def get_course_title(self, obj):
        return localized(obj.course, "title", self.context)

    def get_is_valid(self, obj):
        """Check if certificate is valid"""
        return not obj.is_revoked


class DomainSerializer(serializers.ModelSerializer):
    """Serializer for Domain"""

    name = serializers.SerializerMethodField()
    description = serializers.SerializerMethodField()

    class Meta:
        model = Domain
        fields = ["id", "name", "slug", "description", "icon", "color_hex"]

    def get_name(self, obj):
        return localized(obj, "name", self.context)

    def get_description(self, obj):
        return localized(obj, "description", self.context)


class DomainWithCategoriesSerializer(serializers.ModelSerializer):
    """Serializer for Domain with nested categories and course counts"""

    name = serializers.SerializerMethodField()
    description = serializers.SerializerMethodField()
    categories = serializers.SerializerMethodField()
    total_courses = serializers.SerializerMethodField()

    class Meta:
        model = Domain
        fields = ["id", "name", "slug", "description", "icon", "color_hex", "categories", "total_courses"]

    def get_name(self, obj):
        return localized(obj, "name", self.context)

    def get_description(self, obj):
        return localized(obj, "description", self.context)

    def get_categories(self, obj):
        # Get all active categories for this domain
        categories = obj.categories.filter(is_active=True, parent__isnull=True).prefetch_related('subcategories', 'courses')
        category_data = []

        for category in categories:
            # Include subcategories if they exist
            subcats = category.subcategories.filter(is_active=True)
            cat_info = {
                'id': category.id,
                'name': localized(category, 'name', self.context),
                'slug': category.slug,
                'icon': category.icon,
                'course_count': category.courses.filter(is_active=True, status='published').count(),
            }

            if subcats.exists():
                cat_info['subcategories'] = [
                    {
                        'id': sub.id,
                        'name': localized(sub, 'name', self.context),
                        'slug': sub.slug,
                        'icon': sub.icon,
                        'course_count': sub.courses.filter(is_active=True, status='published').count(),
                    }
                    for sub in subcats
                ]

            category_data.append(cat_info)

        return category_data

    def get_total_courses(self, obj):
        # Count all active published courses across all categories in this domain
        return Course.objects.filter(
            category__domain=obj,
            is_active=True,
            status='published'
        ).count()
