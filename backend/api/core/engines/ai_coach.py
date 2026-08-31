"""
AI Coach Engine - Intelligent learning assistance and guidance.

Provides context-aware AI coaching that responds to user actions:
- Stuck on a card → offer hint
- Failed quiz → explain concepts
- Course completed → suggest next steps
- Low streak → motivational message

Wraps existing ai_coach app and adds event-driven triggers.
"""

import logging
from .registry import BaseEngine, EngineRegistry
from .event_bus import EventBus

logger = logging.getLogger('engines.ai_coach')


class AICoachEngine(BaseEngine):
    """
    Event-driven AI coaching that triggers contextual assistance.
    """

    name = 'ai_coach'
    description = 'Intelligent learning assistance with event-driven triggers'
    version = '1.0.0'

    def setup(self):
        EngineRegistry.register(self)
        # Register event handlers for coaching triggers
        EventBus.subscribe('assessment.failed', self._offer_remedial_guidance)
        EventBus.subscribe('card.stuck', self._offer_hint)
        EventBus.subscribe('course.completed', self._suggest_next_course)
        EventBus.subscribe('streak.about_to_break', self._send_motivation)

    def _offer_remedial_guidance(self, user=None, course=None, **kwargs):
        """Offer targeted help when user fails an assessment."""
        if not user or not course:
            return

        try:
            from api.ai_coach.models import CoachSession
            from services.ai_service import get_ai_service

            ai_service = get_ai_service()
            prompt = f"""
The user just failed an assessment for "{course.title}".
Provide encouraging, specific guidance on what topics to review.
Keep it under 100 words and actionable.
"""
            response = ai_service.generate_text(
                prompt=prompt,
                max_tokens=150,
                temperature=0.7
            )

            if response:
                CoachSession.objects.create(
                    user=user,
                    session_type='assessment',
                    course=course,
                    title=f"Assessment Review: {course.title}",
                    messages=[{'role': 'assistant', 'content': response}],
                    message_count=1,
                )
                EventBus.emit('ai_coach.guidance_offered', user=user, course=course, message=response)

        except Exception as e:
            logger.error(f"AI Coach remedial guidance failed: {e}")

    def _offer_hint(self, user=None, card=None, **kwargs):
        """Provide a hint when user is stuck on a card."""
        if not user or not card:
            return

        try:
            from services.ai_service import get_ai_service
            ai_service = get_ai_service()

            prompt = f"""
The user is stuck on this learning card: "{card.title}"
Content: {card.content[:500]}

Provide a helpful hint (not the answer) in 2-3 sentences.
"""
            hint = ai_service.generate_text(prompt=prompt, max_tokens=100)
            if hint:
                EventBus.emit('ai_coach.hint_provided', user=user, card=card, hint=hint)
                return hint

        except Exception as e:
            logger.error(f"AI Coach hint generation failed: {e}")
            return None

    def _suggest_next_course(self, user=None, course=None, **kwargs):
        """Suggest next learning path after course completion."""
        if not user or not course:
            return

        try:
            from api.courses.models import Course
            from services.ai_service import get_ai_service

            # Get user's completed courses
            completed = user.enrollments.filter(status='completed').values_list('course__title', flat=True)

            ai_service = get_ai_service()
            prompt = f"""
User just completed: "{course.title}"
Previously completed: {', '.join(list(completed)[:5]) if completed else 'None'}

Suggest 2-3 related courses they should take next. Keep it brief and motivating.
"""
            suggestion = ai_service.generate_text(prompt=prompt, max_tokens=150)

            if suggestion:
                EventBus.emit('ai_coach.next_course_suggested', user=user, suggestion=suggestion)

        except Exception as e:
            logger.error(f"AI Coach course suggestion failed: {e}")

    def _send_motivation(self, user=None, **kwargs):
        """Send motivational message when streak is about to break."""
        if not user:
            return

        try:
            from services.ai_service import get_ai_service
            ai_service = get_ai_service()

            prompt = """
Generate a short, encouraging message (2 sentences) to motivate a learner
whose daily streak is about to break. Be warm and actionable.
"""
            motivation = ai_service.generate_text(prompt=prompt, max_tokens=80)

            if motivation:
                EventBus.emit('ai_coach.motivation_sent', user=user, message=motivation)

        except Exception as e:
            logger.error(f"AI Coach motivation failed: {e}")

    def ask(self, user, question: str, context: dict = None) -> str:
        """
        Direct AI coach interaction (user asks a question).
        Returns the AI's response.
        """
        try:
            from services.ai_service import get_ai_service
            ai_service = get_ai_service()

            context_str = ""
            if context:
                context_str = f"\nContext: {context}"

            prompt = f"""
You are a helpful learning coach. Answer this student's question:
{question}
{context_str}

Provide a clear, encouraging response in 2-3 paragraphs.
"""
            response = ai_service.generate_text(prompt=prompt, max_tokens=300)
            EventBus.emit('ai_coach.question_answered', user=user, question=question)
            return response or "I'm having trouble responding right now. Please try again."

        except Exception as e:
            logger.error(f"AI Coach Q&A failed: {e}")
            return "Sorry, I couldn't process your question. Please try again later."


ai_coach_engine = AICoachEngine()
