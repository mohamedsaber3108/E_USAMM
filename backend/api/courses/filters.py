import django_filters
from django.db import models
from .models import Course, CourseCategory


class CourseFilter(django_filters.FilterSet):
    category = django_filters.NumberFilter(method="filter_category")
    difficulty = django_filters.CharFilter(field_name="difficulty", lookup_expr="exact")
    pricing_type = django_filters.CharFilter(
        field_name="pricing_type", lookup_expr="exact"
    )
    is_featured = django_filters.BooleanFilter(field_name="is_featured")

    class Meta:
        model = Course
        fields = ["difficulty", "pricing_type", "is_featured"]

    def filter_category(self, queryset, name, value):
        """
        Filter by category ID.
        If the ID belongs to a parent category, return all courses
        in any of its subcategories.
        If the ID belongs to a subcategory, return courses in that subcategory.
        """
        try:
            cat = CourseCategory.objects.get(pk=value)
        except CourseCategory.DoesNotExist:
            return queryset.none()

        if cat.parent is None:
            # It's a parent — match courses in this category OR any of its subcategories
            subcategories = cat.subcategories.all()
            return queryset.filter(
                models.Q(category=cat) | models.Q(category__in=subcategories)
            )
        else:
            # It's a subcategory — exact match
            return queryset.filter(category=cat)
