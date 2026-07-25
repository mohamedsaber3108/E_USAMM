"""
Assessment Generator Service

Generates intelligent final assessment questions from existing course content.
Uses Amazon Nova Lite (same AI pipeline as course generation) to create
bilingual questions (EN + AR) that test genuine understanding.

Questions are derived from actual course card content — never generic.
"""

import json
import logging
from typing import Dict, List, Optional
from django.utils import timezone

logger = logging.getLogger(__name__)


class AssessmentGenerator:
    """
    Generates assessment questions from course card content using Amazon Nova Lite.

    Analyzes course cards (knowledge, quiz, action, discussion) and creates
    a comprehensive question pool that covers the majority of course content.
    """

    NOVA_MODEL = "amazon.nova-lite-v1:0"
    AWS_REGION = "us-east-2"
    MAX_TOKENS = 8000
    TEMPERATURE = 0.6  # Lower than course gen for more precise questions

    DIFFICULTY_DISTRIBUTION = {
        "easy": 0.30,
        "medium": 0.50,
        "hard": 0.20,
    }

    def __init__(self):
        self._bedrock_client = None

    def _get_bedrock_client(self):
        """Get AWS Bedrock client."""
        if self._bedrock_client is None:
            import os
            import boto3
            from botocore.config import Config

            config = Config(
                retries={"max_attempts": 3, "mode": "adaptive"},
                connect_timeout=10,
                read_timeout=120,
            )

            self._bedrock_client = boto3.client(
                "bedrock-runtime",
                aws_access_key_id=os.environ.get("AWS_ACCESS_KEY_ID"),
                aws_secret_access_key=os.environ.get("AWS_SECRET_ACCESS_KEY"),
                region_name=self.AWS_REGION,
                config=config,
            )
        return self._bedrock_client

    def generate_assessment(self, course, question_count: int = 25) -> Dict:
        """
        Generate a complete assessment for a course.

        Args:
            course: Course model instance
            question_count: Target number of questions to generate

        Returns:
            Dict with 'questions' list and metadata
        """
        from api.courses.models import Card

        logger.info(f"Generating assessment for: {course.title} ({question_count} questions)")

        # Gather course content for context
        cards = Card.objects.filter(
            course=course,
            is_active=True,
            card_type__in=['knowledge', 'quiz', 'action', 'discussion']
        ).order_by('order')

        if cards.count() < 5:
            raise ValueError(f"Course has too few cards ({cards.count()}) to generate assessment")

        # Build content summary for AI
        card_summaries = self._build_card_summaries(cards)

        # Generate questions in batches
        all_questions = []
        batch_size = 8
        remaining = question_count

        for i in range(0, question_count, batch_size):
            batch_count = min(batch_size, remaining)
            if batch_count <= 0:
                break

            try:
                batch = self._generate_question_batch(
                    course=course,
                    card_summaries=card_summaries,
                    batch_count=batch_count,
                    batch_number=i // batch_size + 1,
                    existing_questions=all_questions,
                )
                all_questions.extend(batch)
                remaining -= len(batch)
                logger.info(f"  Generated batch: {len(batch)} questions (total: {len(all_questions)})")
            except Exception as e:
                logger.error(f"  Batch generation failed: {e}")
                if all_questions:
                    break
                raise

        # Assign difficulty distribution
        self._assign_difficulties(all_questions)

        logger.info(f"Assessment generation complete: {len(all_questions)} questions")

        return {
            "questions": all_questions,
            "total_generated": len(all_questions),
            "course_id": course.id,
            "generated_at": timezone.now().isoformat(),
        }

    def save_assessment(self, course, questions_data: List[Dict]) -> "CourseAssessment":
        """
        Save generated questions to the database.

        Creates or updates the CourseAssessment and its questions.
        """
        from api.courses.models import CourseAssessment, AssessmentQuestion, Card

        # Get or create assessment
        assessment, created = CourseAssessment.objects.get_or_create(
            course=course,
            defaults={
                "title": f"Final Assessment: {course.title}",
                "title_ar": f"الاختبار النهائي: {course.title_ar or course.title}",
                "question_count": min(20, len(questions_data)),
                "passing_score": 70,
                "max_attempts": 3,
                "is_active": True,
            }
        )

        if not created:
            # Clear existing questions for regeneration
            assessment.questions.all().delete()

        # Save questions
        for idx, q_data in enumerate(questions_data):
            source_card = None
            if q_data.get("source_card_id"):
                source_card = Card.objects.filter(id=q_data["source_card_id"]).first()

            AssessmentQuestion.objects.create(
                assessment=assessment,
                source_card=source_card,
                question_type=q_data.get("question_type", "mcq"),
                difficulty=q_data.get("difficulty", "medium"),
                question_text=q_data.get("question_text", ""),
                question_text_ar=q_data.get("question_text_ar", ""),
                options=q_data.get("options", []),
                explanation=q_data.get("explanation", ""),
                explanation_ar=q_data.get("explanation_ar", ""),
                topic=q_data.get("topic", ""),
                points=q_data.get("points", 1),
                order=idx + 1,
                is_active=True,
            )

        assessment.generated_at = timezone.now()
        assessment.save(update_fields=["generated_at"])

        logger.info(f"Saved {len(questions_data)} questions for assessment (course: {course.id})")
        return assessment

    def _build_card_summaries(self, cards) -> List[Dict]:
        """Extract essential content from cards for AI context."""
        summaries = []
        for card in cards[:50]:  # Limit context size
            summary = {
                "id": card.id,
                "type": card.card_type,
                "title": card.title,
                "content": card.content[:300],
                "order": card.order,
            }

            # Add quiz-specific info
            if card.card_type == "quiz" and card.details:
                summary["quiz_options"] = card.details.get("options", [])
                summary["correct_answer"] = card.details.get("correctAnswer")

            # Add key concepts from knowledge cards
            if card.card_type == "knowledge" and card.details:
                explanation = card.details.get("explanation", "")
                if isinstance(explanation, str):
                    summary["key_concept"] = explanation[:200]
                takeaways = card.details.get("keyTakeaways", [])
                if takeaways:
                    summary["takeaways"] = takeaways[:3]

            summaries.append(summary)
        return summaries

    def _generate_question_batch(
        self,
        course,
        card_summaries: List[Dict],
        batch_count: int,
        batch_number: int,
        existing_questions: List[Dict],
    ) -> List[Dict]:
        """Generate a batch of assessment questions using AI."""

        # Build context from card summaries
        cards_context = json.dumps(card_summaries[:25], indent=1, ensure_ascii=False)

        # Build existing questions context to avoid duplicates
        existing_topics = [q.get("topic", "") for q in existing_questions]
        avoid_topics = ", ".join(existing_topics[-10:]) if existing_topics else "None"

        system_prompt = """You are an expert educational assessment designer for the E-USAM learning platform.
Generate high-quality assessment questions that test GENUINE UNDERSTANDING, not memorization.
Questions must be bilingual (English + Arabic).
Arabic must be native Modern Standard Arabic - never literal translations.
Return ONLY valid JSON."""

        prompt = f"""Generate {batch_count} assessment questions for the course "{course.title}".
Course difficulty: {course.difficulty}
Course description: {course.description[:300]}

Course content to test (cards):
{cards_context}

AVOID duplicating topics already covered: {avoid_topics}

For EACH question, generate:
{{
  "question_type": "mcq",  // mcq, true_false, or multi_select
  "question_text": "Clear question testing deep understanding...",
  "question_text_ar": "سؤال واضح يختبر الفهم العميق...",
  "options": [
    {{"text": "Option A (specific, realistic)", "text_ar": "الخيار أ", "is_correct": false}},
    {{"text": "Option B (the correct answer)", "text_ar": "الخيار ب", "is_correct": true}},
    {{"text": "Option C (plausible distractor)", "text_ar": "الخيار ج", "is_correct": false}},
    {{"text": "Option D (common misconception)", "text_ar": "الخيار د", "is_correct": false}}
  ],
  "explanation": "Why the correct answer is right and what concept it demonstrates...",
  "explanation_ar": "لماذا الإجابة الصحيحة هي الصحيحة...",
  "topic": "Specific topic/concept being tested",
  "source_card_id": <id of the card this relates to, or null>,
  "points": 1
}}

RULES:
- Questions must test APPLICATION and UNDERSTANDING, not recall
- Each question must relate to specific course content
- Options must be plausible - no obvious wrong answers
- True/false questions need clear, unambiguous statements
- Multi-select questions should have 2-3 correct options out of 4-5
- Arabic must be professional educational Arabic
- Include source_card_id when question clearly derives from a specific card

Return a JSON object: {{"questions": [<question objects>]}}"""

        # Call Amazon Nova Lite
        bedrock = self._get_bedrock_client()
        response = bedrock.converse(
            modelId=self.NOVA_MODEL,
            messages=[{"role": "user", "content": [{"text": prompt}]}],
            system=[{"text": system_prompt}],
            inferenceConfig={
                "maxTokens": self.MAX_TOKENS,
                "temperature": self.TEMPERATURE,
                "topP": 0.9,
            },
        )

        response_text = response["output"]["message"]["content"][0]["text"]
        data = self._parse_ai_json(response_text)

        if isinstance(data, list):
            return data
        return data.get("questions", [])

    def _assign_difficulties(self, questions: List[Dict]):
        """Assign difficulty levels based on target distribution."""
        total = len(questions)
        easy_count = int(total * self.DIFFICULTY_DISTRIBUTION["easy"])
        medium_count = int(total * self.DIFFICULTY_DISTRIBUTION["medium"])

        for i, q in enumerate(questions):
            if i < easy_count:
                q["difficulty"] = "easy"
            elif i < easy_count + medium_count:
                q["difficulty"] = "medium"
            else:
                q["difficulty"] = "hard"

    def _parse_ai_json(self, response_text: str) -> Dict:
        """Parse JSON from AI response, handling common issues."""
        import re

        text = response_text.strip()
        if text.startswith("```"):
            text = re.sub(r'^```(?:json)?\s*', '', text)
            text = re.sub(r'\s*```$', '', text)

        # Try direct parse
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            pass

        # Try to find JSON array
        array_match = re.search(r'\[[\s\S]*\]', text)
        if array_match:
            try:
                return json.loads(array_match.group())
            except json.JSONDecodeError:
                pass

        # Extract balanced JSON objects
        objects = []
        brace_count = 0
        start = None
        for i, ch in enumerate(text):
            if ch == '{':
                if brace_count == 0:
                    start = i
                brace_count += 1
            elif ch == '}':
                brace_count -= 1
                if brace_count == 0 and start is not None:
                    try:
                        obj = json.loads(text[start:i + 1])
                        objects.append(obj)
                    except json.JSONDecodeError:
                        pass
                    start = None

        if not objects:
            raise ValueError("Could not parse AI response as JSON")

        if "questions" in objects[0]:
            return objects[0]

        return {"questions": objects}


def get_assessment_generator() -> AssessmentGenerator:
    """Factory function for assessment generator."""
    return AssessmentGenerator()
