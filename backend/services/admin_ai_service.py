"""
Admin AI Service - Natural Language Understanding for Admin Commands

This service analyzes admin messages to determine intent and extract parameters
for course and bundle generation.
"""

import logging
import json
import re
from typing import Dict, List

logger = logging.getLogger(__name__)


class AdminAIService:
    """
    AI service for understanding admin commands and generating appropriate responses.

    Uses the same Amazon Nova Lite model as course generation for consistency.
    """

    def __init__(self):
        """Initialize with AI client."""
        self._bedrock_client = None

    def _get_bedrock_client(self):
        """Get AWS Bedrock client."""
        if self._bedrock_client is None:
            from services.enhanced_course_generator import EnhancedCourseGenerator
            generator = EnhancedCourseGenerator()
            self._bedrock_client = generator._get_bedrock_client()
        return self._bedrock_client

    def analyze_admin_intent(self, message: str, conversation_history: list = None) -> Dict:
        """
        Analyze admin message to determine intent and extract parameters.

        Returns:
            {
                "action": "create_course|create_bundle|expand_course|list_courses|help",
                "parameters": {...},
                "response": "conversational response if no clear action"
            }
        """
        message_lower = message.lower()

        # Quick pattern matching for common intents
        if any(word in message_lower for word in ['create', 'generate', 'make', 'build']) and \
           any(word in message_lower for word in ['course', 'lesson', 'class']):
            return self._extract_course_params(message)

        elif any(word in message_lower for word in ['create', 'generate', 'make', 'build']) and \
             any(word in message_lower for word in ['bundle', 'path', 'track', 'program']):
            return self._extract_bundle_params(message)

        elif any(word in message_lower for word in ['expand', 'add cards', 'add more cards']) and \
             'course' in message_lower:
            return self._extract_expand_params(message)

        elif any(word in message_lower for word in ['list', 'show', 'display']) and \
             'course' in message_lower:
            return {"action": "list_courses", "parameters": {}}

        elif any(word in message_lower for word in ['analytics', 'statistics', 'stats', 'metrics', 'dashboard']):
            return {"action": "show_analytics", "parameters": {}}

        elif any(word in message_lower for word in ['edit', 'update', 'modify', 'change']) and \
             'course' in message_lower:
            return self._extract_edit_params(message)

        elif any(word in message_lower for word in ['roadmap', 'learning path', 'curriculum']):
            return self._extract_roadmap_params(message)

        elif any(word in message_lower for word in ['switch', 'change', 'enable', 'disable', 'set']) and \
             any(word in message_lower for word in ['auto', 'manual', 'mode', 'publish']):
            return self._extract_mode_params(message)

        elif any(word in message_lower for word in ['help', 'what can you do', 'commands']):
            return {"action": "help", "parameters": {}}

        else:
            # Use AI to understand intent
            return self._ai_analyze_intent(message, conversation_history)

    def _extract_course_params(self, message: str) -> Dict:
        """Extract course creation parameters from message."""
        params = {}

        # Extract title (usually after "about", "on", "for")
        patterns = [
            r'(?:about|on|for|titled?)\s+"([^"]+)"',  # Quoted title
            r'(?:about|on|for|titled?)\s+(.+?)(?:\s+with|\s+at|\s*$)',  # Unquoted title
        ]

        for pattern in patterns:
            match = re.search(pattern, message, re.IGNORECASE)
            if match:
                params['title'] = match.group(1).strip()
                break

        # If no title found, use everything after "course"
        if 'title' not in params:
            match = re.search(r'course\s+(?:about|on|for)?\s*(.+)', message, re.IGNORECASE)
            if match:
                params['title'] = match.group(1).strip().strip('"\'')

        # Extract difficulty
        if any(word in message.lower() for word in ['beginner', 'basic', 'intro', 'introduction']):
            params['difficulty'] = 'beginner'
        elif any(word in message.lower() for word in ['advanced', 'expert', 'professional']):
            params['difficulty'] = 'advanced'
        else:
            params['difficulty'] = 'intermediate'

        # Extract card count
        card_match = re.search(r'(\d+)\s+cards?', message, re.IGNORECASE)
        if card_match:
            params['card_count'] = max(int(card_match.group(1)), 30)  # Minimum 30

        # Description is the title by default
        params['description'] = params.get('title', '')

        return {
            "action": "create_course",
            "parameters": params
        }

    def _extract_bundle_params(self, message: str) -> Dict:
        """Extract bundle creation parameters from message."""
        params = {}

        # Extract title
        patterns = [
            r'(?:about|on|for|titled?)\s+"([^"]+)"',
            r'(?:about|on|for|titled?)\s+(.+?)(?:\s+with|\s+containing|\s*$)',
        ]

        for pattern in patterns:
            match = re.search(pattern, message, re.IGNORECASE)
            if match:
                params['title'] = match.group(1).strip()
                break

        if 'title' not in params:
            match = re.search(r'bundle\s+(?:about|on|for)?\s*(.+)', message, re.IGNORECASE)
            if match:
                params['title'] = match.group(1).strip().strip('"\'')

        # Extract course count
        course_match = re.search(r'(\d+)\s+courses?', message, re.IGNORECASE)
        if course_match:
            params['course_count'] = int(course_match.group(1))
        else:
            params['course_count'] = 3  # Default

        # Extract difficulty
        if any(word in message.lower() for word in ['beginner', 'basic']):
            params['difficulty'] = 'beginner'
        elif any(word in message.lower() for word in ['advanced', 'expert']):
            params['difficulty'] = 'advanced'
        else:
            params['difficulty'] = 'intermediate'

        params['description'] = params.get('title', '')

        return {
            "action": "create_bundle",
            "parameters": params
        }

    def _extract_expand_params(self, message: str) -> Dict:
        """Extract course expansion parameters from message."""
        params = {}

        # Extract course ID
        id_match = re.search(r'course\s+(?:id\s+)?(\d+)', message, re.IGNORECASE)
        if id_match:
            params['course_id'] = int(id_match.group(1))

        return {
            "action": "expand_course",
            "parameters": params
        }

    def _ai_analyze_intent(self, message: str, conversation_history: list) -> Dict:
        """Use AI to analyze intent when pattern matching fails."""
        # Fallback conversational response
        return {
            "action": "unknown",
            "parameters": {},
            "response": "I'm not sure what you'd like me to do. Try asking me to:\n- Create a course about a specific topic\n- Generate a bundle\n- Expand an existing course\n- Type 'help' for more options"
        }

    def suggest_bundle_courses(self, bundle_title: str, bundle_description: str,
                               course_count: int, difficulty: str) -> List[Dict]:
        """
        Suggest appropriate courses for a bundle using AI.

        Returns list of course suggestions:
        [
            {"title": "Course 1", "description": "..."},
            {"title": "Course 2", "description": "..."},
            ...
        ]
        """
        bedrock = self._get_bedrock_client()

        system_prompt = """You are a curriculum designer for E-USAM educational platform.
Generate a list of courses that should be included in a learning bundle.

Return ONLY valid JSON array (no markdown):
[
    {"title": "Course Title 1", "description": "Brief description"},
    {"title": "Course Title 2", "description": "Brief description"},
    ...
]"""

        prompt = f"""Generate {course_count} course titles for a learning bundle:

**Bundle:** {bundle_title}
**Description:** {bundle_description}
**Difficulty:** {difficulty}

Create {course_count} courses that:
1. Progress logically from fundamentals to advanced topics
2. Cover the full scope of the bundle topic
3. Are complementary and build on each other
4. Each course should be comprehensive enough for 30+ learning cards

Return ONLY the JSON array."""

        try:
            response_obj = bedrock.converse(
                modelId="amazon.nova-lite-v1:0",
                messages=[{"role": "user", "content": [{"text": prompt}]}],
                system=[{"text": system_prompt}],
                inferenceConfig={
                    "maxTokens": 2000,
                    "temperature": 0.7,
                    "topP": 0.9,
                }
            )

            response_text = response_obj["output"]["message"]["content"][0]["text"]

            # Parse JSON
            courses = json.loads(response_text)

            if isinstance(courses, list) and len(courses) > 0:
                return courses[:course_count]
            else:
                # Fallback
                return self._fallback_bundle_courses(bundle_title, course_count)

        except Exception as e:
            logger.error(f"Error suggesting bundle courses: {e}")
            return self._fallback_bundle_courses(bundle_title, course_count)

    def _fallback_bundle_courses(self, bundle_title: str, count: int) -> List[Dict]:
        """Fallback course suggestions if AI fails."""
        return [
            {
                "title": f"{bundle_title} - Part {i+1}",
                "description": f"Comprehensive coverage of {bundle_title} concepts - Part {i+1}"
            }
            for i in range(count)
        ]

    def _extract_edit_params(self, message: str) -> Dict:
        """Extract course editing parameters from message."""
        params = {}

        # Extract course ID
        course_id_match = re.search(r'course\s+(?:id\s+)?(\d+)', message, re.IGNORECASE)
        if course_id_match:
            params['course_id'] = int(course_id_match.group(1))

        # Extract what to edit
        if 'title' in message.lower():
            params['field'] = 'title'
        elif 'description' in message.lower():
            params['field'] = 'description'
        elif 'card' in message.lower():
            params['field'] = 'cards'

        return {
            "action": "edit_course",
            "parameters": params
        }

    def _extract_roadmap_params(self, message: str) -> Dict:
        """Extract roadmap creation parameters from message."""
        params = {}

        # Extract topic
        patterns = [
            r'(?:roadmap|path)\s+for\s+"([^"]+)"',
            r'(?:roadmap|path)\s+for\s+(.+?)(?:\s+with|\s*$)',
        ]

        for pattern in patterns:
            match = re.search(pattern, message, re.IGNORECASE)
            if match:
                params['topic'] = match.group(1).strip()
                break

        return {
            "action": "create_roadmap",
            "parameters": params
        }

    def _extract_mode_params(self, message: str) -> Dict:
        """Extract mode switching parameters."""
        params = {}

        message_lower = message.lower()

        if 'auto' in message_lower:
            params['mode'] = 'auto'
        elif 'manual' in message_lower:
            params['mode'] = 'manual'

        return {
            "action": "switch_mode",
            "parameters": params
        }


# Singleton
_admin_ai_service = None


def get_admin_ai_service() -> AdminAIService:
    """Get singleton instance of Admin AI Service."""
    global _admin_ai_service
    if _admin_ai_service is None:
        _admin_ai_service = AdminAIService()
    return _admin_ai_service
