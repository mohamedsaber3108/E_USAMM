"""
Views for Course Bundle endpoints
"""
from rest_framework import generics, permissions
from rest_framework.response import Response
from .models import CourseBundle
from .serializers_bundle import CourseBundleSerializer


class MyBundlesView(generics.ListAPIView):
    """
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
