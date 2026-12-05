"""
Bundle Serializers - E-USAM Platform
"""

import logging
from rest_framework import serializers
from .models import Bundle, UserBundle, BundleFeature, BundlePromotion
from api.courses.serializers import CourseListSerializer
from api.simulations.serializers import SimulationTemplateListSerializer, CareerJourneyListSerializer


class BundleFeatureSerializer(serializers.ModelSerializer):
    """Serializer for BundleFeature model"""
    
    class Meta:
        model = BundleFeature
        fields = ['id', 'title', 'title_ar', 'description', 'description_ar', 'icon', 'order']


class BundleListSerializer(serializers.ModelSerializer):
    """Serializer for Bundle model (list view)"""
    
    domain_name = serializers.CharField(source='domain.name', read_only=True)
    discount_percentage = serializers.IntegerField(read_only=True)
    savings_percentage = serializers.SerializerMethodField()
    total_items = serializers.SerializerMethodField()
    
    class Meta:
        model = Bundle
        fields = [
            'id', 'name', 'name_ar', 'slug', 'description', 'description_ar',
            'thumbnail', 'bundle_type', 'domain', 'domain_name',
            'price', 'original_price', 'discount_percentage', 'currency',
            'is_active', 'is_featured', 'is_popular',
            'total_courses', 'total_simulations', 'total_career_journeys',
            'total_items', 'savings_percentage', 'total_value',
            'purchase_count', 'created_at'
        ]
    
    def get_savings_percentage(self, obj):
        return obj.get_savings_percentage()
    
    def get_total_items(self, obj):
        return obj.total_courses + obj.total_simulations + obj.total_career_journeys


class BundleDetailSerializer(serializers.ModelSerializer):
    """Serializer for Bundle model (detail view)"""
    
    domain = serializers.StringRelatedField()
    courses = CourseListSerializer(many=True, read_only=True)
    simulations = SimulationTemplateListSerializer(many=True, read_only=True)
    career_journeys = CareerJourneyListSerializer(many=True, read_only=True)
    features_list = BundleFeatureSerializer(many=True, read_only=True)
    discount_percentage = serializers.IntegerField(read_only=True)
    savings_percentage = serializers.SerializerMethodField()
    total_items = serializers.SerializerMethodField()
    
    class Meta:
        model = Bundle
        fields = [
            'id', 'name', 'name_ar', 'slug', 'description', 'description_ar',
            'thumbnail', 'bundle_type', 'domain',
            'courses', 'simulations', 'career_journeys', 'features_list',
            'price', 'original_price', 'discount_percentage', 'currency',
            'is_active', 'is_featured', 'is_popular',
            'total_courses', 'total_simulations', 'total_career_journeys',
            'total_items', 'savings_percentage', 'total_value',
            'purchase_count', 'created_at', 'updated_at'
        ]
    
    def get_savings_percentage(self, obj):
        return obj.get_savings_percentage()
    
    def get_total_items(self, obj):
        return obj.total_courses + obj.total_simulations + obj.total_career_journeys


class BundleCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating/updating Bundle model"""
    
    class Meta:
        model = Bundle
        fields = [
            'name', 'name_ar', 'description', 'description_ar', 'thumbnail',
            'bundle_type', 'domain', 'courses', 'simulations', 'career_journeys',
            'price', 'original_price', 'discount_percentage', 'currency',
            'features', 'is_active', 'is_featured', 'is_popular'
        ]
    
    def create(self, validated_data):
        courses = validated_data.pop('courses', [])
        simulations = validated_data.pop('simulations', [])
        career_journeys = validated_data.pop('career_journeys', [])
        
        bundle = Bundle.objects.create(**validated_data)
        
        if courses:
            bundle.courses.set(courses)
        if simulations:
            bundle.simulations.set(simulations)
        if career_journeys:
            bundle.career_journeys.set(career_journeys)
        
        bundle.save()
        return bundle
    
    def update(self, instance, validated_data):
        courses = validated_data.pop('courses', None)
        simulations = validated_data.pop('simulations', None)
        career_journeys = validated_data.pop('career_journeys', None)
        
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        
        if courses is not None:
            instance.courses.set(courses)
        if simulations is not None:
            instance.simulations.set(simulations)
        if career_journeys is not None:
            instance.career_journeys.set(career_journeys)
        
        instance.save()
        return instance


class UserBundleSerializer(serializers.ModelSerializer):
    """Serializer for UserBundle model"""
    
    bundle = BundleListSerializer(read_only=True)
    bundle_id = serializers.PrimaryKeyRelatedField(
        queryset=Bundle.objects.filter(is_active=True),
        source='bundle',
        write_only=True
    )
    
    class Meta:
        model = UserBundle
        fields = [
            'id', 'bundle', 'bundle_id', 'purchase_date', 'expiry_date',
            'status', 'progress_percentage', 'total_xp_earned', 'badges_earned',
            'started_at', 'last_activity_at', 'completed_at'
        ]
        read_only_fields = [
            'purchase_date', 'status', 'progress_percentage',
            'total_xp_earned', 'badges_earned', 'started_at',
            'last_activity_at', 'completed_at'
        ]


class UserBundleCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating UserBundle"""
    
    class Meta:
        model = UserBundle
        fields = ['bundle_id', 'payment_reference']
    
    def create(self, validated_data):
        user = self.context['request'].user
        bundle = validated_data['bundle_id']

        user_bundle = UserBundle.objects.create(
            user=user,
            bundle=bundle,
            **validated_data
        )

        # Emit bundle purchased event
        try:
            from api.core.engines.event_bus import EventBus
            EventBus.emit('bundle.purchased', event_type='bundle.purchased', user=user, bundle=bundle, user_bundle=user_bundle)
        except Exception:
            logging.getLogger(__name__).debug("ignored error", exc_info=True)  # EDU-SEC-11: was a silent pass

        return user_bundle


class BundlePromotionSerializer(serializers.ModelSerializer):
    """Serializer for BundlePromotion model"""
    
    specific_bundles = BundleListSerializer(many=True, read_only=True)
    specific_bundle_ids = serializers.PrimaryKeyRelatedField(
        queryset=Bundle.objects.filter(is_active=True),
        source='specific_bundles',
        many=True,
        write_only=True,
        required=False
    )
    is_valid = serializers.SerializerMethodField()
    
    class Meta:
        model = BundlePromotion
        fields = [
            'id', 'name', 'name_ar', 'promotion_type', 'discount_value',
            'bundle_type', 'specific_bundles', 'specific_bundle_ids',
            'start_date', 'end_date', 'max_uses', 'uses_count', 'is_active',
            'code', 'is_valid', 'created_at', 'updated_at'
        ]
        read_only_fields = ['uses_count', 'is_valid']
    
    def to_representation(self, instance):
        data = super().to_representation(instance)
        request = self.context.get("request")
        if not (request and request.user and request.user.is_staff):
            # EDU-SEC-11: codes and use counts are staff-only; a stranger could
            # otherwise list every private or limited code.
            for key in ("code", "max_uses", "uses_count"):
                data.pop(key, None)
        return data

    def get_is_valid(self, obj):
        return obj.is_valid()


class BundlePromotionCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating/updating BundlePromotion"""
    
    class Meta:
        model = BundlePromotion
        fields = [
            'name', 'name_ar', 'promotion_type', 'discount_value',
            'bundle_type', 'specific_bundles', 'start_date', 'end_date',
            'max_uses', 'is_active', 'code'
        ]