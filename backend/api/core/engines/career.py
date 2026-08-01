"""
Career Engine - Intelligent career path recommendations and job matching.

Provides:
- Career path suggestions based on completed courses
- Job recommendations aligned with skills
- Skill gap analysis
- Career progression tracking

Wraps existing careers app with event-driven intelligence.
"""

import logging
from .registry import BaseEngine, EngineRegistry
from .event_bus import EventBus

logger = logging.getLogger('engines.career')


class CareerEngine(BaseEngine):
    """
    Event-driven career guidance and job matching.
    """

    name = 'career'
    description = 'Career path recommendations and intelligent job matching'
    version = '1.0.0'

    def setup(self):
        EngineRegistry.register(self)
        # Auto-update career recommendations when skills change
        EventBus.subscribe('course.completed', self._update_career_recommendations)
        EventBus.subscribe('certificate.generated', self._add_verified_skill)
        EventBus.subscribe('badge.earned', self._check_career_milestones)

    def _update_career_recommendations(self, user=None, course=None, **kwargs):
        """Refresh career recommendations when user completes a course."""
        if not user or not course:
            return

        try:
            # Extract skills from course
            skills = self._extract_skills_from_course(course)

            # Update user skill profile
            from api.careers.models import UserSkillProfile
            profile, _ = UserSkillProfile.objects.get_or_create(user=user)

            for skill in skills:
                if skill not in profile.skills:
                    profile.skills.append(skill)

            profile.save(update_fields=['skills'])

            # Trigger recommendation refresh
            EventBus.emit('career.recommendations_updated', user=user, new_skills=skills)

        except Exception as e:
            logger.error(f"Career recommendations update failed: {e}")

    def _extract_skills_from_course(self, course) -> list:
        """Extract skills from course metadata."""
        skills = []

        # From learning outcomes
        if hasattr(course, 'learning_outcomes') and course.learning_outcomes:
            skills.extend(course.learning_outcomes[:5])

        # From category
        if hasattr(course, 'category'):
            skills.append(course.category.name)

        return skills[:10]  # Limit to top 10

    def _add_verified_skill(self, user=None, course=None, certificate=None, **kwargs):
        """Mark skill as verified when certificate is generated."""
        if not user or not course:
            return

        try:
            from api.careers.models import UserSkillProfile
            profile = UserSkillProfile.objects.filter(user=user).first()

            if profile:
                # Mark skills from this course as verified
                verified_skill = {
                    'course': course.title,
                    'certificate_id': certificate.certificate_id if certificate else None,
                    'verified_at': str(certificate.issued_at if certificate else None)
                }

                if not hasattr(profile, 'verified_skills'):
                    profile.verified_skills = []

                profile.verified_skills.append(verified_skill)
                profile.save(update_fields=['verified_skills'])

                EventBus.emit('career.skill_verified', user=user, course=course)

        except Exception as e:
            logger.error(f"Skill verification failed: {e}")

    def _check_career_milestones(self, user=None, **kwargs):
        """Check if user reached a career milestone."""
        if not user:
            return

        try:
            # Count completed courses
            course_count = user.enrollments.filter(status='completed').count()

            milestones = {
                5: 'beginner_graduate',
                15: 'intermediate_expert',
                30: 'advanced_master',
                50: 'career_champion',
            }

            for count, milestone_name in milestones.items():
                if course_count == count:
                    EventBus.emit('career.milestone_reached', user=user, milestone=milestone_name, count=count)
                    break

        except Exception:
            pass

    def get_recommendations(self, user, limit: int = 5) -> list:
        """
        Get personalized career/job recommendations for a user.
        Returns list of dicts with job title, match score, reasons.
        """
        try:
            from api.careers.models import UserSkillProfile, JobPosting

            profile = UserSkillProfile.objects.filter(user=user).first()
            if not profile or not profile.skills:
                return []

            # Simple keyword matching (can be enhanced with AI)
            user_skills = set(s.lower() for s in profile.skills)

            jobs = JobPosting.objects.filter(is_active=True)[:50]
            matches = []

            for job in jobs:
                job_skills = set(s.lower() for s in (job.required_skills or []))
                overlap = user_skills & job_skills
                match_score = int((len(overlap) / max(len(job_skills), 1)) * 100) if job_skills else 0

                if match_score > 0:
                    matches.append({
                        'job_id': job.id,
                        'title': job.title,
                        'company': job.company,
                        'match_score': match_score,
                        'matching_skills': list(overlap),
                    })

            matches.sort(key=lambda x: x['match_score'], reverse=True)
            return matches[:limit]

        except Exception as e:
            logger.error(f"Career recommendations failed: {e}")
            return []

    def analyze_skill_gap(self, user, target_job_id: int) -> dict:
        """
        Analyze what skills user needs for a target job.
        Returns dict with have/need/gap lists.
        """
        try:
            from api.careers.models import UserSkillProfile, JobPosting

            profile = UserSkillProfile.objects.filter(user=user).first()
            job = JobPosting.objects.filter(id=target_job_id).first()

            if not profile or not job:
                return {'have': [], 'need': [], 'gap': []}

            user_skills = set(s.lower() for s in profile.skills)
            job_skills = set(s.lower() for s in (job.required_skills or []))

            have = list(user_skills & job_skills)
            gap = list(job_skills - user_skills)
            need = list(job_skills)

            return {
                'have': have,
                'need': need,
                'gap': gap,
                'completion_percent': int((len(have) / max(len(need), 1)) * 100),
            }

        except Exception as e:
            logger.error(f"Skill gap analysis failed: {e}")
            return {'have': [], 'need': [], 'gap': []}


career_engine = CareerEngine()
