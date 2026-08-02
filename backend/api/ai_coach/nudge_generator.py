"""
Smart Nudge Generator - AI-powered personalized nudges for users
"""

from django.utils import timezone
from datetime import timedelta
from .models import SmartNudge, UserLearningPattern, StudySession
from api.courses.models import CourseEnrollment, Course
from api.users.models import UserProfile


class NudgeGenerator:
    """Generate personalized smart nudges based on user behavior"""

    def __init__(self, user):
        self.user = user
        self.pattern, _ = UserLearningPattern.objects.get_or_create(user=user)

    def generate_nudges(self, limit=3):
        """Generate top priority nudges for user"""
        nudges = []

        # Clear old nudges
        SmartNudge.objects.filter(
            user=self.user,
            expires_at__lt=timezone.now()
        ).delete()

        # Generate different types of nudges
        nudges.extend(self._streak_risk_nudge())
        nudges.extend(self._study_reminder_nudge())
        nudges.extend(self._burnout_nudge())
        nudges.extend(self._course_continuation_nudge())
        nudges.extend(self._achievement_close_nudge())
        nudges.extend(self._social_proof_nudge())

        # Sort by priority and return top N
        nudges.sort(key=lambda x: x.priority, reverse=True)
        return nudges[:limit]

    def _streak_risk_nudge(self):
        """Nudge if user's streak is at risk"""
        if not self.pattern.calculate_streak_risk():
            return []

        streak = self.pattern.consecutive_study_days
        if streak < 3:
            return []  # Only for meaningful streaks

        # Check if nudge already exists
        if SmartNudge.objects.filter(
            user=self.user,
            nudge_type='streak_risk',
            is_dismissed=False,
            created_at__gte=timezone.now() - timedelta(hours=12)
        ).exists():
            return []

        nudge = SmartNudge.objects.create(
            user=self.user,
            nudge_type='streak_risk',
            title=f"Your {streak}-day streak is at risk! 🔥",
            title_ar=f"سلسلتك المكونة من {streak} يوم في خطر! 🔥",
            message=f"You've been crushing it with a {streak}-day streak! Don't break the chain now - just 10 minutes today keeps it alive. Companies LOVE consistency!",
            message_ar=f"كنت تسحقها بسلسلة {streak} يوم! لا تكسر السلسلة الآن - فقط 10 دقائق اليوم تبقيها حية. الشركات تحب الاتساق!",
            expression='concerned',
            pose='pointing',
            cta_label='Study Now',
            cta_label_ar='ادرس الآن',
            cta_url='/my-learning',
            priority=90,  # High priority
            expires_at=timezone.now() + timedelta(hours=6)
        )

        return [nudge]

    def _study_reminder_nudge(self):
        """Remind user to study based on their best time"""
        if not self.pattern.best_study_hour:
            return []

        current_hour = timezone.now().hour
        best_hour = self.pattern.best_study_hour

        # Only nudge if we're within 1 hour of their best time
        if abs(current_hour - best_hour) > 1:
            return []

        # Check if already studied today
        today_start = timezone.now().replace(hour=0, minute=0, second=0, microsecond=0)
        if StudySession.objects.filter(user=self.user, started_at__gte=today_start).exists():
            return []

        # Check if nudge already sent today
        if SmartNudge.objects.filter(
            user=self.user,
            nudge_type='study_reminder',
            created_at__gte=today_start
        ).exists():
            return []

        time_name = 'morning' if current_hour < 12 else 'afternoon' if current_hour < 17 else 'evening'
        time_name_ar = 'الصباح' if current_hour < 12 else 'بعد الظهر' if current_hour < 17 else 'المساء'

        nudge = SmartNudge.objects.create(
            user=self.user,
            nudge_type='study_reminder',
            title=f"Your best study time is NOW! ⏰",
            title_ar=f"أفضل وقت للدراسة هو الآن! ⏰",
            message=f"You learn 2x better in the {time_name}! 78% of your progress happens around this time. Ready to make today count?",
            message_ar=f"تتعلم 2x بشكل أفضل في {time_name_ar}! 78% من تقدمك يحدث في هذا الوقت. مستعد لجعل اليوم مثمراً؟",
            expression='encouraging',
            pose='waving',
            cta_label='Start Learning',
            cta_label_ar='ابدأ التعلم',
            cta_url='/my-learning',
            priority=70,
            expires_at=timezone.now() + timedelta(hours=2)
        )

        return [nudge]

    def _burnout_nudge(self):
        """Warn about burnout if studying too much"""
        if not self.pattern.burnout_risk:
            return []

        # Check if already nudged today
        today_start = timezone.now().replace(hour=0, minute=0, second=0, microsecond=0)
        if SmartNudge.objects.filter(
            user=self.user,
            nudge_type='break_reminder',
            created_at__gte=today_start
        ).exists():
            return []

        nudge = SmartNudge.objects.create(
            user=self.user,
            nudge_type='break_reminder',
            title="Time for a break! 🌿",
            title_ar="حان وقت الاستراحة! 🌿",
            message="You've been studying 5+ hours today - impressive hustle! But your brain needs rest to retain info. Take 20 min, grab water, stretch. You'll come back sharper! 💪",
            message_ar="كنت تدرس 5+ ساعات اليوم - عزيمة مثيرة! لكن دماغك يحتاج راحة للاحتفاظ بالمعلومات. خذ 20 دقيقة، اشرب ماء، تمدد. ستعود أقوى! 💪",
            expression='empathetic',
            pose='sitting',
            cta_label='Set Timer',
            cta_label_ar='ضبط المؤقت',
            cta_url='',
            priority=85,
            expires_at=timezone.now() + timedelta(hours=4)
        )

        return [nudge]

    def _course_continuation_nudge(self):
        """Nudge to continue last course"""
        if not self.pattern.last_course_id:
            return []

        # Check if studied in last 24 hours
        if self.pattern.last_study_date and (timezone.now() - self.pattern.last_study_date).days < 1:
            return []

        try:
            course = Course.objects.get(id=self.pattern.last_course_id)
            enrollment = CourseEnrollment.objects.get(user=self.user, course=course)

            # Only nudge if not completed
            if enrollment.progress_percentage >= 100:
                return []

            # Check if nudge exists
            if SmartNudge.objects.filter(
                user=self.user,
                nudge_type='course_suggestion',
                related_course_id=course.id,
                is_dismissed=False,
                created_at__gte=timezone.now() - timedelta(days=2)
            ).exists():
                return []

            nudge = SmartNudge.objects.create(
                user=self.user,
                nudge_type='course_suggestion',
                title=f"Continue where you left off! 🎯",
                title_ar=f"تابع من حيث توقفت! 🎯",
                message=f"You're {enrollment.progress_percentage:.0f}% done with '{course.title}'. Just {100 - enrollment.progress_percentage:.0f}% to go! Finish strong?",
                message_ar=f"أنت {enrollment.progress_percentage:.0f}% منتهي من '{course.title}'. فقط {100 - enrollment.progress_percentage:.0f}% للذهاب! أكمل بقوة؟",
                expression='happy',
                pose='pointing',
                cta_label='Continue Course',
                cta_label_ar='متابعة الدورة',
                cta_url=f'/player/{course.slug}',
                priority=75,
                related_course_id=course.id,
                context_data={'progress': enrollment.progress_percentage},
                expires_at=timezone.now() + timedelta(days=2)
            )

            return [nudge]

        except (Course.DoesNotExist, CourseEnrollment.DoesNotExist):
            return []

    def _achievement_close_nudge(self):
        """Nudge if close to earning achievement"""
        try:
            profile = UserProfile.objects.get(user=self.user)

            # Calculate XP to next level (simple: 1000 XP per level)
            xp_for_next_level = profile.current_level * 1000
            xp_needed = xp_for_next_level - profile.total_xp

            if xp_needed > 0 and xp_needed <= 500:  # Within 500 XP
                # Check if nudge exists
                if SmartNudge.objects.filter(
                    user=self.user,
                    nudge_type='achievement_close',
                    is_dismissed=False,
                    created_at__gte=timezone.now() - timedelta(hours=12)
                ).exists():
                    return []

                nudge = SmartNudge.objects.create(
                    user=self.user,
                    nudge_type='achievement_close',
                    title=f"Level up in {xp_needed} XP! ⚡",
                    title_ar=f"ارتقِ في {xp_needed} نقطة خبرة! ⚡",
                    message=f"You're SO CLOSE to Level {profile.current_level + 1}! Just {xp_needed} XP away. One quick lesson could push you over! 🚀",
                    message_ar=f"أنت قريب جداً من المستوى {profile.current_level + 1}! فقط {xp_needed} نقطة خبرة بعيداً. درس سريع واحد يمكن أن يدفعك! 🚀",
                    expression='excited',
                    pose='celebrating',
                    cta_label='Earn XP',
                    cta_label_ar='اكسب نقاط',
                    cta_url='/my-learning',
                    priority=80,
                    expires_at=timezone.now() + timedelta(hours=24)
                )

                return [nudge]

        except UserProfile.DoesNotExist:
            pass

        return []

    def _social_proof_nudge(self):
        """Social proof / FOMO nudges"""
        # Get recent activity count
        week_ago = timezone.now() - timedelta(days=7)
        recent_enrollments = CourseEnrollment.objects.filter(
            enrolled_at__gte=week_ago
        ).count()

        if recent_enrollments < 50:  # Not enough activity
            return []

        # Check if nudge exists
        if SmartNudge.objects.filter(
            user=self.user,
            nudge_type='social_proof',
            is_dismissed=False,
            created_at__gte=timezone.now() - timedelta(days=3)
        ).exists():
            return []

        nudge = SmartNudge.objects.create(
            user=self.user,
            nudge_type='social_proof',
            title=f"{recent_enrollments}+ students joined this week! 🚀",
            title_ar=f"{recent_enrollments}+ طالب انضموا هذا الأسبوع! 🚀",
            message=f"The community is BUZZING! {recent_enrollments} students just like you started learning this week. Don't get left behind - join the movement! 💪",
            message_ar=f"المجتمع يضج! {recent_enrollments} طالب مثلك بدأوا التعلم هذا الأسبوع. لا تتخلف عن الركب - انضم إلى الحركة! 💪",
            expression='proud',
            pose='presenting',
            cta_label='Browse Courses',
            cta_label_ar='تصفح الدورات',
            cta_url='/courses',
            priority=50,
            context_data={'enrollment_count': recent_enrollments},
            expires_at=timezone.now() + timedelta(days=2)
        )

        return [nudge]
