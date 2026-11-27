"""
Views for Course Bundle endpoints
"""
import logging

from rest_framework import generics, permissions, status, viewsets
from rest_framework.response import Response
from rest_framework.views import APIView
from django.db.models import Q
from django.shortcuts import get_object_or_404
from .models import CourseBundle, CourseRequest
from .serializers_bundle import CourseBundleSerializer, CourseBundleAdminSerializer, bundle_is_paid

logger = logging.getLogger(__name__)


def visible_bundles(user):
    """Active bundles the user may see: shared ones (user IS NULL) and their own."""
    qs = CourseBundle.objects.filter(is_active=True)
    if user is not None and user.is_authenticated:
        return qs.filter(Q(user__isnull=True) | Q(user=user))
    return qs.filter(user__isnull=True)


class LandingBundlesView(generics.ListAPIView):
    """
    GET /courses/bundles/landing/
    List bundles marked for landing page display (public access)
    """
    serializer_class = CourseBundleSerializer
    permission_classes = [permissions.AllowAny]

    def get_queryset(self):
        return CourseBundle.objects.filter(
            is_official=True,
            is_active=True,
            show_on_landing=True
        ).prefetch_related('courses').order_by('-created_at')[:6]  # Limit to 6 bundles


class BundleListView(generics.ListAPIView):
    """
    GET /courses/bundles/
    List all official bundles. Supports filtering by domain and search.
    """
    serializer_class = CourseBundleSerializer
    permission_classes = [permissions.AllowAny]

    def get_queryset(self):
        qs = CourseBundle.objects.filter(
            is_official=True,
            is_active=True
        ).prefetch_related('courses').order_by('-created_at')

        domain = self.request.query_params.get('domain')
        if domain and domain != 'all':
            qs = qs.filter(domain=domain)

        search = self.request.query_params.get('search')
        if search:
            qs = qs.filter(title__icontains=search) | qs.filter(title_ar__icontains=search)

        return qs


class BundleDetailView(generics.RetrieveAPIView):
    """
    GET /courses/bundles/:id/
    Get details of a single bundle.
    """
    serializer_class = CourseBundleSerializer
    permission_classes = [permissions.AllowAny]

    def get_queryset(self):
        return visible_bundles(self.request.user).prefetch_related('courses')


class BundleEnrollView(APIView):
    """
    POST /courses/bundles/:id/enroll/
    Enroll the user in all courses within the bundle.
    """
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        from .models import CourseEnrollment
        bundle = get_object_or_404(visible_bundles(request.user), pk=pk)
        courses = list(bundle.courses.all())
        # Same rule as single-course enrol (views.py), plus the bundle's own price.
        if bundle_is_paid(bundle, courses):
            logger.info("event=bundle_enrol_payment_required bundle_id=%s", bundle.pk)
            return Response(
                {"detail": "This bundle requires purchase."},
                status=status.HTTP_402_PAYMENT_REQUIRED,
            )
        enrolled = []
        for course in courses:
            _, created = CourseEnrollment.objects.get_or_create(
                user=request.user,
                course=course,
                defaults={"status": "active"}
            )
            if created:
                enrolled.append(course.title)
        return Response({
            'enrolled_courses': enrolled,
            'total_courses': bundle.courses.count(),
            'detail': f'Enrolled in {len(enrolled)} new courses.'
        }, status=status.HTTP_200_OK)


class MyBundlesView(generics.ListAPIView):
    """
    GET /courses/bundles/my-bundles/
    Get all learning path bundles for the authenticated user.
    These are course bundles created by Masar AI.
    """
    serializer_class = CourseBundleSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return CourseBundle.objects.filter(
            user=self.request.user,
            is_active=True
        ).prefetch_related('courses').order_by('-created_at')


class CourseRequestCreateView(APIView):
    """
    POST /courses/requests/
    Create a course request when user needs a topic not in the catalog.
    """
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        topic = request.data.get('topic', '').strip()
        description = request.data.get('description', '').strip()

        if not topic:
            return Response(
                {'detail': 'Topic is required.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        course_request = CourseRequest.objects.create(
            title=topic,
            requested_by=request.user,
            reason=description or f"User requested course on: {topic}",
            status='pending',
            priority='medium',
        )

        return Response({
            'id': course_request.id,
            'topic': course_request.title,
            'status': course_request.status,
            'created_at': course_request.created_at.isoformat(),
        }, status=status.HTTP_201_CREATED)


class MyRequestsView(generics.ListAPIView):
    """
    GET /courses/requests/mine/
    Get user's own course requests.
    """
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return CourseRequest.objects.filter(
            requested_by=self.request.user
        ).order_by('-created_at')

    def list(self, request, *args, **kwargs):
        qs = self.get_queryset()
        data = [{
            'id': r.id,
            'topic': r.title,
            'description': r.reason,
            'status': r.status,
            'created_at': r.created_at.isoformat(),
        } for r in qs[:20]]
        return Response(data)


class AdminCourseBundleViewSet(viewsets.ModelViewSet):
    """Admin CRUD for Masar AI / curated course bundles."""

    permission_classes = [permissions.IsAdminUser]
    queryset = CourseBundle.objects.all().prefetch_related('courses').order_by('-created_at')
    serializer_class = CourseBundleAdminSerializer
