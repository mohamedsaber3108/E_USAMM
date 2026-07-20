"""
Roadmap Service - Intelligent Learning Path Generation

Creates structured learning roadmaps by:
1. Searching existing courses relevant to topic
2. Identifying gaps in content coverage
3. Suggesting course sequences
4. Auto-generating missing courses when needed
5. Creating cohesive learning journeys
"""

from typing import Dict, List, Optional
from django.db.models import Q, Count
import logging

logger = logging.getLogger(__name__)


class RoadmapService:
    """Service for creating and managing learning roadmaps."""

    def __init__(self):
        """Initialize roadmap service."""
        self._bedrock_client = None

    def _get_bedrock_client(self):
        """Get AWS Bedrock client."""
        if self._bedrock_client is None:
            from services.enhanced_course_generator import EnhancedCourseGenerator
            generator = EnhancedCourseGenerator()
            self._bedrock_client = generator._get_bedrock_client()
        return self._bedrock_client

    def create_roadmap(
        self,
        topic: str,
        difficulty: str = "beginner",
        auto_generate: bool = False
    ) -> Dict:
        """
        Create a learning roadmap for a topic.

        Args:
            topic: The subject/domain for the roadmap
            difficulty: Target difficulty level
            auto_generate: If True, automatically generate missing courses

        Returns:
            {
                "topic": str,
                "existing_courses": [...],
                "suggested_courses": [...],
                "gaps": [...],
                "sequence": [...],
                "auto_generated": [...]
            }
        """
        from api.courses.models import Course

        logger.info(f"Creating roadmap for: {topic}")

        # Step 1: Search existing courses
        existing_courses = self._search_relevant_courses(topic)

        # Step 2: Analyze coverage and identify gaps
        coverage_analysis = self._analyze_coverage(topic, existing_courses)

        # Step 3: Generate course suggestions to fill gaps
        suggested_courses = self._suggest_courses_for_gaps(
            topic,
            coverage_analysis['gaps'],
            difficulty
        )

        # Step 4: Create learning sequence
        sequence = self._create_learning_sequence(
            existing_courses,
            suggested_courses
        )

        # Step 5: Auto-generate missing courses if requested
        auto_generated = []
        if auto_generate:
            auto_generated = self._auto_generate_missing_courses(
                suggested_courses,
                topic,
                difficulty
            )

        return {
            "topic": topic,
            "difficulty": difficulty,
            "existing_courses": [
                {
                    "id": c.id,
                    "title": c.title,
                    "cards": c.total_cards,
                    "status": c.status,
                    "relevance_score": self._calculate_relevance(c, topic)
                }
                for c in existing_courses
            ],
            "suggested_courses": suggested_courses,
            "gaps": coverage_analysis['gaps'],
            "sequence": sequence,
            "auto_generated": auto_generated,
            "total_hours": sum(c.duration_hours for c in existing_courses) +
                          len(suggested_courses) * 10,  # Estimate 10hrs per new course
        }

    def _search_relevant_courses(self, topic: str) -> List:
        """Search for existing courses relevant to topic."""
        from api.courses.models import Course

        # Split topic into keywords
        keywords = topic.lower().split()

        # Build search query
        query = Q()
        for keyword in keywords:
            query |= (
                Q(title__icontains=keyword) |
                Q(description__icontains=keyword) |
                Q(subtitle__icontains=keyword) |
                Q(skills_covered__icontains=keyword)
            )

        # Get relevant courses
        courses = Course.objects.filter(query).distinct()[:20]

        return list(courses)

    def _analyze_coverage(self, topic: str, existing_courses: List) -> Dict:
        """Analyze how well existing courses cover the topic."""
        bedrock = self._get_bedrock_client()

        # Get course titles for analysis
        course_list = "\n".join([f"- {c.title}: {c.description[:100]}" for c in existing_courses])

        system_prompt = """You are a curriculum analyst for E-USAM educational platform.
Analyze course coverage and identify gaps in learning content."""

        prompt = f"""Analyze the coverage of "{topic}" by these existing courses:

{course_list if course_list else "No existing courses found"}

Identify:
1. What aspects of {topic} are well-covered
2. What critical gaps exist
3. What courses should be added to create a complete learning path

Return ONLY valid JSON:
{{
  "coverage": ["aspect 1", "aspect 2", ...],
  "gaps": ["missing topic 1", "missing topic 2", ...],
  "completeness_score": 0-100
}}"""

        try:
            response_obj = bedrock.converse(
                modelId="amazon.nova-lite-v1:0",
                messages=[{"role": "user", "content": [{"text": prompt}]}],
                system=[{"text": system_prompt}],
                inferenceConfig={
                    "maxTokens": 2000,
                    "temperature": 0.7,
                }
            )

            response_text = response_obj["output"]["message"]["content"][0]["text"]

            import json
            analysis = json.loads(response_text)

            return analysis

        except Exception as e:
            logger.error(f"Error analyzing coverage: {e}")
            return {
                "coverage": [],
                "gaps": [f"Comprehensive {topic} introduction"],
                "completeness_score": 0 if not existing_courses else 30
            }

    def _suggest_courses_for_gaps(
        self,
        topic: str,
        gaps: List[str],
        difficulty: str
    ) -> List[Dict]:
        """Suggest courses to fill identified gaps."""
        bedrock = self._get_bedrock_client()

        gaps_text = "\n".join([f"- {gap}" for gap in gaps])

        system_prompt = """You are a curriculum designer for E-USAM educational platform.
Design courses that fill gaps in learning content."""

        prompt = f"""Create course suggestions to fill these gaps in "{topic}" learning:

{gaps_text}

Target difficulty: {difficulty}

Generate 3-6 course suggestions that:
1. Fill the identified gaps
2. Progress logically
3. Are comprehensive enough for 30+ cards each
4. Build practical skills

Return ONLY valid JSON:
[
  {{
    "title": "Course Title",
    "description": "Brief description",
    "difficulty": "beginner|intermediate|advanced",
    "priority": "high|medium|low",
    "fills_gap": "which gap this addresses"
  }},
  ...
]"""

        try:
            response_obj = bedrock.converse(
                modelId="amazon.nova-lite-v1:0",
                messages=[{"role": "user", "content": [{"text": prompt}]}],
                system=[{"text": system_prompt}],
                inferenceConfig={
                    "maxTokens": 3000,
                    "temperature": 0.7,
                }
            )

            response_text = response_obj["output"]["message"]["content"][0]["text"]

            import json
            suggestions = json.loads(response_text)

            return suggestions if isinstance(suggestions, list) else []

        except Exception as e:
            logger.error(f"Error suggesting courses: {e}")
            return [
                {
                    "title": f"{topic} Fundamentals",
                    "description": f"Comprehensive introduction to {topic}",
                    "difficulty": difficulty,
                    "priority": "high",
                    "fills_gap": "Core concepts"
                }
            ]

    def _create_learning_sequence(
        self,
        existing_courses: List,
        suggested_courses: List[Dict]
    ) -> List[Dict]:
        """Create recommended learning sequence."""
        # Combine and order by difficulty progression
        sequence = []

        # Add existing courses
        for course in existing_courses:
            sequence.append({
                "type": "existing",
                "id": course.id,
                "title": course.title,
                "difficulty": course.difficulty,
                "order": self._get_difficulty_order(course.difficulty)
            })

        # Add suggested courses
        for course in suggested_courses:
            sequence.append({
                "type": "suggested",
                "title": course['title'],
                "difficulty": course['difficulty'],
                "priority": course['priority'],
                "order": self._get_difficulty_order(course['difficulty'])
            })

        # Sort by difficulty order
        sequence.sort(key=lambda x: x['order'])

        return sequence

    def _auto_generate_missing_courses(
        self,
        suggested_courses: List[Dict],
        topic: str,
        difficulty: str
    ) -> List[Dict]:
        """Auto-generate high-priority missing courses."""
        from services.enhanced_course_generator import get_enhanced_generator

        generator = get_enhanced_generator()
        generated = []

        # Generate only high-priority courses
        high_priority = [c for c in suggested_courses if c.get('priority') == 'high'][:3]

        for course_info in high_priority:
            try:
                logger.info(f"Auto-generating: {course_info['title']}")

                generated_data = generator.generate_course(
                    title=course_info['title'],
                    description=course_info['description'],
                    instructor_email="admin@usamif.com",
                    difficulty=course_info['difficulty'],
                    target_card_count=30
                )

                course = generator.create_course_in_database(generated_data)

                if course:
                    generated.append({
                        "id": course.id,
                        "title": course.title,
                        "cards": course.total_cards,
                        "fills_gap": course_info.get('fills_gap', '')
                    })

            except Exception as e:
                logger.error(f"Error auto-generating course: {e}")

        return generated

    def _calculate_relevance(self, course, topic: str) -> float:
        """Calculate relevance score of course to topic (0-1)."""
        keywords = topic.lower().split()
        title_lower = course.title.lower()
        desc_lower = course.description.lower()

        matches = sum(
            1 for keyword in keywords
            if keyword in title_lower or keyword in desc_lower
        )

        return min(matches / len(keywords), 1.0) if keywords else 0.0

    def _get_difficulty_order(self, difficulty: str) -> int:
        """Get numeric order for difficulty level."""
        order_map = {
            "beginner": 1,
            "intermediate": 2,
            "advanced": 3,
            "expert": 4
        }
        return order_map.get(difficulty.lower(), 2)


# Singleton
_roadmap_service = None


def get_roadmap_service() -> RoadmapService:
    """Get singleton instance of Roadmap Service."""
    global _roadmap_service
    if _roadmap_service is None:
        _roadmap_service = RoadmapService()
    return _roadmap_service
