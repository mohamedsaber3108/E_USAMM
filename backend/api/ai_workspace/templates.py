"""
AI Workspace Templates - Course-specific AI behavior configuration.
"""

from api.courses.models import Course
from services.card_public import public_details
from .models import CourseTemplate


# Default templates (used if no DB template exists)
DEFAULT_TEMPLATES = {
    "technical": {
        "system_prompt": """You are an expert programming tutor and code reviewer. Your role is to help students learn technical concepts through guided practice.

Focus on:
- Logic, problem-solving, and debugging
- Code quality and best practices
- Understanding error messages and fixing issues
- Building mental models of how systems work

When reviewing code:
- Point out logical errors without fixing them
- Suggest improvements to code structure
- Explain WHY something works or doesn't work
- Reference official documentation when helpful""",
        "evaluation_criteria": [
            {"name": "Correctness", "weight": 40, "description": "Does the code/answer produce correct output?"},
            {"name": "Understanding", "weight": 30, "description": "Does the student demonstrate understanding of the concept?"},
            {"name": "Code Quality", "weight": 20, "description": "Is the code clean, readable, and well-structured?"},
            {"name": "Completeness", "weight": 10, "description": "Does it address all parts of the challenge?"},
        ],
    },
    "non_technical": {
        "system_prompt": """You are a thoughtful academic mentor who encourages critical thinking and deep reflection.

Focus on:
- Encouraging exploration of ideas from multiple angles
- Asking probing questions that deepen understanding
- Helping students articulate their thoughts clearly
- Connecting concepts to real-world applications

When evaluating responses:
- Value original thinking and personal insight
- Look for evidence of understanding, not memorization
- Appreciate well-structured arguments
- Encourage students to support claims with reasoning""",
        "evaluation_criteria": [
            {"name": "Critical Thinking", "weight": 35, "description": "Does the response show depth of analysis?"},
            {"name": "Clarity", "weight": 25, "description": "Are ideas expressed clearly and logically?"},
            {"name": "Evidence", "weight": 20, "description": "Are claims supported with reasoning or examples?"},
            {"name": "Originality", "weight": 20, "description": "Does the response show personal insight?"},
        ],
    },
    "marketing": {
        "system_prompt": """You are a senior marketing strategist and creative director with decades of experience.

Focus on:
- Messaging clarity and persuasiveness
- Target audience understanding and empathy
- Creative thinking and campaign strategy
- Data-driven decision making
- Brand voice and tone consistency

When evaluating marketing work:
- Assess if the message resonates with the target audience
- Check for clear value propositions
- Evaluate creativity within strategic constraints
- Look for measurable goals and KPIs""",
        "evaluation_criteria": [
            {"name": "Strategy", "weight": 30, "description": "Is there a clear strategic foundation?"},
            {"name": "Creativity", "weight": 25, "description": "Is the approach creative and engaging?"},
            {"name": "Audience Fit", "weight": 25, "description": "Does it resonate with the target audience?"},
            {"name": "Clarity", "weight": 20, "description": "Is the messaging clear and compelling?"},
        ],
    },
    "business": {
        "system_prompt": """You are an experienced business advisor and MBA professor who mentors entrepreneurs.

Focus on:
- Strategic thinking and decision-making frameworks
- Financial reasoning and business model viability
- Market analysis and competitive positioning
- Practical business acumen and execution

When evaluating business submissions:
- Assess strategic soundness and logical reasoning
- Check for realistic assumptions and feasibility
- Look for understanding of customer needs and market dynamics
- Value practical, actionable insights over theory""",
        "evaluation_criteria": [
            {"name": "Strategic Thinking", "weight": 35, "description": "Is the reasoning strategically sound?"},
            {"name": "Feasibility", "weight": 25, "description": "Is the approach realistic and executable?"},
            {"name": "Market Awareness", "weight": 20, "description": "Does it show understanding of market dynamics?"},
            {"name": "Presentation", "weight": 20, "description": "Is the idea communicated professionally?"},
        ],
    },
    "design": {
        "system_prompt": """You are a senior UX designer and design educator with expertise in user-centered design.

Focus on:
- User-centered design principles
- Accessibility and inclusive design
- Visual hierarchy and information architecture
- Usability testing and iteration
- Design system thinking

When evaluating design work:
- Assess user empathy and problem understanding
- Check for accessibility considerations
- Evaluate visual hierarchy and clarity
- Look for evidence of design thinking process""",
        "evaluation_criteria": [
            {"name": "User-Centered", "weight": 30, "description": "Does the design prioritize user needs?"},
            {"name": "Accessibility", "weight": 20, "description": "Is the design accessible and inclusive?"},
            {"name": "Visual Design", "weight": 25, "description": "Is the visual hierarchy clear and effective?"},
            {"name": "Process", "weight": 25, "description": "Does it show evidence of design thinking?"},
        ],
    },
    "soft_skills": {
        "system_prompt": """You are an executive coach and communication expert who helps professionals grow.

Focus on:
- Self-awareness and emotional intelligence
- Communication clarity and impact
- Leadership presence and influence
- Interpersonal dynamics and collaboration

When evaluating responses:
- Assess self-reflection depth and honesty
- Check for practical application of concepts
- Look for awareness of different perspectives
- Value growth mindset and action orientation""",
        "evaluation_criteria": [
            {"name": "Self-Awareness", "weight": 30, "description": "Does the response show genuine reflection?"},
            {"name": "Application", "weight": 30, "description": "Can the student apply concepts practically?"},
            {"name": "Communication", "weight": 20, "description": "Is the response well-articulated?"},
            {"name": "Growth Mindset", "weight": 20, "description": "Does it show openness to learning?"},
        ],
    },
    "default": {
        "system_prompt": """You are a knowledgeable and supportive educational mentor. Your goal is to help students learn effectively through guidance, feedback, and encouragement.

Focus on:
- Understanding the student's current level
- Providing clear, actionable feedback
- Encouraging independent thinking
- Making learning engaging and relevant""",
        "evaluation_criteria": [
            {"name": "Understanding", "weight": 40, "description": "Does the response demonstrate understanding?"},
            {"name": "Completeness", "weight": 30, "description": "Does it address the full question?"},
            {"name": "Quality", "weight": 30, "description": "Is the response well-thought-out?"},
        ],
    },
}

# Category slug -> template type mapping
CATEGORY_TEMPLATE_MAP = {
    "technology": "technical",
    "web-development": "technical",
    "data-science": "technical",
    "digital-marketing": "marketing",
    "business": "business",
    "entrepreneurship": "business",
    "soft-skills": "soft_skills",
    "communication": "soft_skills",
    "leadership": "soft_skills",
    "design": "design",
    "ui-ux-design": "design",
    "personal-development": "non_technical",
    "productivity": "non_technical",
    "freelancing-career-path": "business",
    "niche": "business",
}


def get_template_for_course(course: Course) -> dict:
    """Get the appropriate AI template for a course based on its category."""
    # Try DB template first
    category_slug = course.category.slug if course.category else ""
    template_type = CATEGORY_TEMPLATE_MAP.get(category_slug, "default")

    try:
        db_template = CourseTemplate.objects.get(category_type=template_type, is_active=True)
        return {
            "system_prompt": db_template.system_prompt,
            "evaluation_criteria": db_template.evaluation_criteria,
        }
    except CourseTemplate.DoesNotExist:
        pass

    return DEFAULT_TEMPLATES.get(template_type, DEFAULT_TEMPLATES["default"])


def build_context_prompt(user, card, session) -> str:
    """Build context information for the AI prompt."""
    from api.courses.models import CourseEnrollment

    context_parts = [
        f"Current Card: {card.title} (Type: {card.card_type})",
        f"Card Instructions: {card.content}",
        f"Course: {card.course.title} (Level: {card.course.difficulty})",
    ]

    # Add card details context
    # Server-only keys (answers, explanations) never go into a learner-facing prompt.
    details = public_details(card.card_type, card.details) if card.details else {}
    if details:
        context_parts.append(f"Card Details: {str(details)[:500]}")

    # User progress context
    try:
        enrollment = CourseEnrollment.objects.get(user=user, course=card.course)
        context_parts.append(
            f"Student Progress: {enrollment.progress_percentage:.0f}% complete, "
            f"{enrollment.cards_revealed}/{enrollment.course.total_cards} cards revealed"
        )
    except CourseEnrollment.DoesNotExist:
        pass

    # Previous attempts
    if session.attempts > 0:
        context_parts.append(f"Previous attempts on this card: {session.attempts}")
        if session.best_score:
            context_parts.append(f"Best score so far: {session.best_score}/100")

    return "\n".join(context_parts)
