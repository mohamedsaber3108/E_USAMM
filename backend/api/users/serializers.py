from django.utils.translation import gettext_lazy as _
from django.contrib.auth import get_user_model
from django.contrib.auth import password_validation
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers
from api.core.exceptions import ConflictError
from dj_rest_auth.registration.serializers import RegisterSerializer
from smtplib import SMTPException
from .models import UserProfile

from django.utils import timezone

User = get_user_model()

# Shown on any 18+ gate failure. EN and AR in one string so every client shows both.
AGE_CONFIRM_MESSAGE = (
    "You must confirm that you are 18 or older to sign up. "
    "يجب تأكيد أن عمرك 18 عامًا أو أكثر للتسجيل."
)


def is_age_confirmed(value):
    """True only for a real JSON true (or the string 'true'). Anything else is no."""
    return value is True or (isinstance(value, str) and value.strip().lower() == "true")


class UserProfileSerializer(serializers.ModelSerializer):
    """Serializer for UserProfile — full field set with proper read_only_fields."""

    level_name = serializers.ReadOnlyField()

    class Meta:
        model = UserProfile
        fields = (
            # Onboarding / state
            "is_first_login",
            "onboarding_completed",
            "onboarding_path_choice",
            # Gamification (read-only — awarded by the engine)
            "total_xp",
            "current_level",
            "level_name",
            "current_streak",
            "longest_streak",
            "last_activity_date",
            # Preferences (writable)
            "language",
            "language_set",
            "learning_pace",
            "timezone",
            "learning_style",
            "motivation_type",
            "preferred_difficulty",
            # Notifications (writable)
            "email_notifications",
            "push_notifications",
            "weekly_digest",
            # Privacy (writable)
            "leaderboard_opt_out",
            # Bio / social (writable)
            "bio",
            "bio_ar",
            "avatar_url",
            "linkedin_url",
            "github_url",
            "portfolio_url",
            # Assessment (read-only — set by onboarding engine)
            "assessment_completed",
            "assessment_date",
            "skill_level",
            # Masar AI state (read-only)
            "current_emotion",
            "struggle_topics",
            # Timestamps
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "total_xp",
            "current_level",
            "level_name",
            "current_streak",
            "longest_streak",
            "last_activity_date",
            "language_set",
            "assessment_completed",
            "assessment_date",
            "skill_level",
            "current_emotion",
            "struggle_topics",
            "created_at",
            "updated_at",
        )


class UserSerializer(serializers.ModelSerializer):
    """
    Serializer for the User model with nested profile.
    """

    profile = UserProfileSerializer(required=False)
    # AR3: tells the admin shell whether to show the language switch (env flag ADMIN_LANGUAGE_ENABLED).
    admin_language_enabled = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = (
            "id", "email", "first_name", "last_name", "profile",
            "is_staff", "is_superuser", "admin_language_enabled",
        )
        read_only_fields = ("email", "is_staff", "is_superuser")

    def get_admin_language_enabled(self, obj):
        from services.pack_flags import flag_on
        return bool(obj.is_staff) and flag_on("ADMIN_LANGUAGE_ENABLED")

    def update(self, instance, validated_data):
        """Update user and nested profile"""
        profile_data = validated_data.pop("profile", None)

        # Update user fields
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()

        # Update profile fields if provided
        if profile_data and hasattr(instance, "profile"):
            for attr, value in profile_data.items():
                setattr(instance.profile, attr, value)
            if "language" in profile_data:
                instance.profile.language_set = True
            instance.profile.save()

        return instance


class CustomRegisterSerializer(RegisterSerializer):
    """
    Custom registration serializer to include first name and last name fields.
    """

    username = None
    first_name = serializers.CharField(required=True)
    last_name = serializers.CharField(required=True)

    _has_phone_field = False

    # 18+ only (owner ruling 2026-12-06). Must be explicitly true.
    age_confirmed = serializers.BooleanField(
        required=True,
        write_only=True,
        error_messages={
            "required": AGE_CONFIRM_MESSAGE,
            "null": AGE_CONFIRM_MESSAGE,
            "invalid": AGE_CONFIRM_MESSAGE,
        },
    )

    def validate_age_confirmed(self, value):
        if value is not True:
            raise serializers.ValidationError(AGE_CONFIRM_MESSAGE)
        return value

    def validate_email(self, email):
        """
        Check if the email already exists
        """
        email = super().validate_email(email)
        if User.objects.filter(email=email).exists():
            raise ConflictError(_("A user with this email address already exists."))
        return email

    def get_cleaned_data(self):
        data = super().get_cleaned_data()
        data.update(
            {
                "first_name": self.validated_data.get("first_name", ""),
                "last_name": self.validated_data.get("last_name", ""),
            }
        )
        return data

    def save(self, request):
        user = super().save(request)
        cleaned_data = self.get_cleaned_data()
        user.first_name = cleaned_data.get("first_name", "")
        user.last_name = cleaned_data.get("last_name", "")
        user.save()
        # Set on the cached profile: the user post_save signal re-saves it, and a
        # queryset update would be overwritten by that stale copy.
        user.profile.age_confirmed_at = timezone.now()
        user.profile.save(update_fields=["age_confirmed_at"])
        return user


class ForgetPasswordSerializer(serializers.Serializer):
    email = serializers.EmailField()

    def validate_email(self, email):
        """
        Check if the email is registered and attach the user object.
        """
        try:
            self.user = User.objects.get(email=email)
        except User.DoesNotExist:
            raise serializers.ValidationError(_("This email is not registered."))
        return email

    def save(self):
        """
        Send the password reset link to the user.
        """
        self.user.send_password_reset_link()


class ConfirmPasswordResetSerializer(serializers.Serializer):
    uid = serializers.CharField()
    token = serializers.CharField()
    new_password1 = serializers.CharField(write_only=True)
    new_password2 = serializers.CharField(write_only=True)

    def validate(self, attrs):
        new_password1 = attrs.get("new_password1")
        new_password2 = attrs.get("new_password2")

        if new_password1 != new_password2:
            raise serializers.ValidationError(
                {"new_password2": _("The two password fields didn't match.")}
            )
        user = User.objects.get_user_from_reset_link(
            uid=attrs.get("uid"), token=attrs.get("token")
        )
        if user is None:
            raise serializers.ValidationError(
                _("The reset link is invalid or has expired.")
            )
        try:
            password_validation.validate_password(password=new_password1, user=user)
        except DjangoValidationError as e:
            raise serializers.ValidationError({"new_password1": list(e.messages)})
        attrs["user"] = user
        return attrs

    def save(self):
        user = self.validated_data["user"]
        new_password = self.validated_data["new_password1"]
        user.set_password(new_password)
        user.save()
        return user
