"""
AI Service - AWS Bedrock Integration with Smart Model Routing

Handles assessment analysis, path generation, coach/tutor conversations, and evaluations
using AWS Bedrock with intelligent model selection based on task type.
"""

import os
import json
import logging
from enum import Enum
from typing import Optional, Dict, Any, List
from dataclasses import dataclass
from django.conf import settings

logger = logging.getLogger(__name__)


class TaskType(Enum):
    """Task types for model routing"""

    COURSE_GENERATION = "course_generation"
    SANDBOX_SEARCH = "sandbox_search"
    TEMPLATE_GENERATION = "template_generation"
    CARD_FORMATTING = "card_formatting"
    DIAGNOSTIC_QUESTIONS = "diagnostic_questions"
    BUNDLE_RECOMMENDATION = "bundle_recommendation"
    ANSWER_CORRECTION = "answer_correction"
    LEARNING_COACH = "learning_coach"
    ASSESSMENT_ANALYSIS = "assessment_analysis"
    PATH_RECOMMENDATION = "path_recommendation"
    TUTOR_RESPONSE = "tutor_response"
    EVALUATION = "evaluation"
    QUIZ_VARIANTS = "quiz_variants"
    REENGAGEMENT = "reengagement"
    COURSE_REQUEST_DETECTION = "course_request_detection"


@dataclass
class ModelConfig:
    """Configuration for a specific model"""

    model_id: str
    provider: str
    max_tokens: int = 2000
    temperature: float = 0.7
    supports_system_prompt: bool = True


class ModelRouter:
    """
    Smart model router that selects the optimal model for each task type.
    All tasks use Amazon Nova Lite (available in us-east-2) via the Converse API.
    """

    # Model configurations for each task type
    MODEL_MAPPING: Dict[TaskType, ModelConfig] = {
        TaskType.COURSE_GENERATION: ModelConfig(
            model_id="amazon.nova-lite-v1:0",
            provider="amazon",
            max_tokens=4000,
            temperature=0.7,
        ),
        TaskType.SANDBOX_SEARCH: ModelConfig(
            model_id="amazon.nova-lite-v1:0",
            provider="amazon",
            max_tokens=1000,
            temperature=0.5,
        ),
        TaskType.TEMPLATE_GENERATION: ModelConfig(
            model_id="amazon.nova-lite-v1:0",
            provider="amazon",
            max_tokens=2000,
            temperature=0.6,
        ),
        TaskType.CARD_FORMATTING: ModelConfig(
            model_id="amazon.nova-lite-v1:0",
            provider="amazon",
            max_tokens=1500,
            temperature=0.4,
        ),
        TaskType.DIAGNOSTIC_QUESTIONS: ModelConfig(
            model_id="amazon.nova-lite-v1:0",
            provider="amazon",
            max_tokens=2000,
            temperature=0.7,
        ),
        TaskType.BUNDLE_RECOMMENDATION: ModelConfig(
            model_id="meta.llama4-maverick-17b-instruct-v1:0",
            provider="amazon",
            max_tokens=1500,
            temperature=0.6,
        ),
        TaskType.ANSWER_CORRECTION: ModelConfig(
            model_id="amazon.nova-lite-v1:0",
            provider="amazon",
            max_tokens=1000,
            temperature=0.3,
        ),
        TaskType.LEARNING_COACH: ModelConfig(
            model_id="amazon.nova-lite-v1:0",
            provider="amazon",
            max_tokens=1000,
            temperature=0.8,
        ),
        TaskType.ASSESSMENT_ANALYSIS: ModelConfig(
            model_id="amazon.nova-lite-v1:0",
            provider="amazon",
            max_tokens=2000,
            temperature=0.5,
        ),
        TaskType.PATH_RECOMMENDATION: ModelConfig(
            model_id="amazon.nova-lite-v1:0",
            provider="amazon",
            max_tokens=1500,
            temperature=0.6,
        ),
        TaskType.TUTOR_RESPONSE: ModelConfig(
            model_id="amazon.nova-lite-v1:0",
            provider="amazon",
            max_tokens=500,
            temperature=0.7,
        ),
        TaskType.EVALUATION: ModelConfig(
            model_id="amazon.nova-lite-v1:0",
            provider="amazon",
            max_tokens=1000,
            temperature=0.4,
        ),
        TaskType.QUIZ_VARIANTS: ModelConfig(
            model_id="amazon.nova-lite-v1:0",
            provider="amazon",
            max_tokens=800,
            temperature=0.7,
        ),
        TaskType.REENGAGEMENT: ModelConfig(
            model_id="amazon.nova-lite-v1:0",
            provider="amazon",
            max_tokens=400,
            temperature=0.8,
        ),
        TaskType.COURSE_REQUEST_DETECTION: ModelConfig(
            model_id="amazon.nova-lite-v1:0",
            provider="amazon",
            max_tokens=800,
            temperature=0.3,  # Lower temperature for more consistent detection
        ),
    }

    # Default fallback model
    DEFAULT_MODEL = ModelConfig(
        model_id=os.environ.get("AI_MODEL", "amazon.nova-lite-v1:0"),
        provider="amazon",
        max_tokens=2000,
        temperature=0.7,
    )

    @classmethod
    def get_model_for_task(cls, task_type: TaskType) -> ModelConfig:
        """
        Get the optimal model configuration for a given task type.

        Args:
            task_type: The type of task to be performed

        Returns:
            ModelConfig with the appropriate model settings
        """
        return cls.MODEL_MAPPING.get(task_type, cls.DEFAULT_MODEL)

    @classmethod
    def get_all_models(cls) -> Dict[str, str]:
        """Get all available models and their task assignments"""
        return {
            task_type.value: config.model_id
            for task_type, config in cls.MODEL_MAPPING.items()
        }


class BedrockClient:
    """
    AWS Bedrock client wrapper for making inference calls.
    """

    def __init__(self):
        self.aws_access_key = os.environ.get("AWS_ACCESS_KEY_ID", "")
        self.aws_secret_key = os.environ.get("AWS_SECRET_ACCESS_KEY", "")
        self.aws_region = os.environ.get("AWS_BEDROCK_REGION", "us-east-2")
        self._client = None
        self._bedrock_runtime = None

    @property
    def client(self):
        """Lazy initialization of Bedrock client"""
        if self._bedrock_runtime is None and self.aws_access_key:
            try:
                import boto3
                from botocore.config import Config

                # Configure retry strategy
                config = Config(
                    retries={"max_attempts": 3, "mode": "adaptive"},
                    connect_timeout=10,
                    read_timeout=60,
                )

                self._bedrock_runtime = boto3.client(
                    "bedrock-runtime",
                    aws_access_key_id=self.aws_access_key,
                    aws_secret_access_key=self.aws_secret_key,
                    region_name=self.aws_region,
                    config=config,
                )
                logger.info(f"Bedrock client initialized for region {self.aws_region}")
            except ImportError:
                logger.warning("boto3 library not installed")
            except Exception as e:
                logger.error(f"Failed to initialize Bedrock client: {e}")
        return self._bedrock_runtime

    def invoke_model(
        self,
        model_id: str,
        prompt: str,
        max_tokens: int = 2000,
        temperature: float = 0.7,
        system_prompt: Optional[str] = None,
    ) -> str:
        """
        Invoke a Bedrock model with the given prompt.

        Args:
            model_id: The Bedrock model identifier
            prompt: The user prompt
            max_tokens: Maximum tokens to generate
            temperature: Sampling temperature
            system_prompt: Optional system prompt

        Returns:
            The generated text response
        """
        if not self.client:
            logger.warning("Bedrock client not available")
            return ""

        try:
            # Build request body based on model provider
            if "nova" in model_id.lower() or "amazon" in model_id.lower():
                # Amazon Nova models use messages API format
                messages = [{"role": "user", "content": [{"text": prompt}]}]
                system_list = [{"text": system_prompt}] if system_prompt else None
                
                kwargs = {
                    "modelId": model_id,
                    "messages": messages,
                    "inferenceConfig": {
                        "maxTokens": max_tokens,
                        "temperature": temperature,
                        "topP": 0.9,
                    },
                }
                if system_list:
                    kwargs["system"] = system_list
                
                response = self.client.converse(**kwargs)
                return response["output"]["message"]["content"][0]["text"]
            elif "llama" in model_id.lower():
                # Meta Llama models
                body = {
                    "prompt": (
                        f"{system_prompt}\n\n{prompt}" if system_prompt else prompt
                    ),
                    "max_gen_len": max_tokens,
                    "temperature": temperature,
                    "top_p": 0.9,
                }
            elif "gemma" in model_id.lower():
                # Google Gemma models
                body = {
                    "prompt": (
                        f"{system_prompt}\n\n{prompt}" if system_prompt else prompt
                    ),
                    "max_gen_len": max_tokens,
                    "temperature": temperature,
                    "top_p": 0.9,
                }
            elif "qwen" in model_id.lower():
                # Qwen models
                body = {
                    "prompt": (
                        f"{system_prompt}\n\n{prompt}" if system_prompt else prompt
                    ),
                    "max_gen_len": max_tokens,
                    "temperature": temperature,
                    "top_p": 0.9,
                }
            else:
                # Generic format
                body = {
                    "prompt": prompt,
                    "max_gen_len": max_tokens,
                    "temperature": temperature,
                }

            response = self.client.invoke_model(
                modelId=model_id,
                contentType="application/json",
                accept="application/json",
                body=json.dumps(body),
            )

            response_body = json.loads(response["body"].read())

            # Extract generated text based on model provider
            if "generation" in response_body:
                return response_body["generation"]
            elif "generated_text" in response_body:
                return response_body["generated_text"]
            elif "outputs" in response_body:
                return response_body["outputs"][0].get("text", "")
            else:
                # Fallback to first text field found
                for key in ["text", "content", "completion"]:
                    if key in response_body:
                        return response_body[key]
                return str(response_body)

        except Exception as e:
            logger.error(f"Bedrock API call failed: {e}")
            return ""


class AIService:
    """
    Service for AI-powered features using AWS Bedrock with smart model routing.
    """

    def __init__(self):
        self.provider = os.environ.get("AI_PROVIDER", "bedrock")
        self.default_model = os.environ.get(
            "AI_MODEL", "meta.llama4-scout-17b-instruct-v1:0"
        )
        self._bedrock_client = None

    @property
    def bedrock(self) -> BedrockClient:
        """Lazy initialization of Bedrock client"""
        if self._bedrock_client is None:
            self._bedrock_client = BedrockClient()
        return self._bedrock_client

    def _call_api(
        self,
        prompt: str,
        task_type: TaskType = TaskType.LEARNING_COACH,
        max_tokens: Optional[int] = None,
        temperature: Optional[float] = None,
        system_prompt: Optional[str] = None,
    ) -> str:
        """
        Make API call to Bedrock with smart model routing.

        Args:
            prompt: The user prompt
            task_type: Type of task for model selection
            max_tokens: Override default max tokens
            temperature: Override default temperature
            system_prompt: Optional system prompt

        Returns:
            The generated text response
        """
        # Get model configuration for this task
        model_config = ModelRouter.get_model_for_task(task_type)

        # Use provided values or fall back to model config
        actual_max_tokens = max_tokens or model_config.max_tokens
        actual_temperature = temperature or model_config.temperature

        logger.info(f"Using model {model_config.model_id} for task {task_type.value}")

        return self.bedrock.invoke_model(
            model_id=model_config.model_id,
            prompt=prompt,
            max_tokens=actual_max_tokens,
            temperature=actual_temperature,
            system_prompt=system_prompt,
        )

    def _parse_json_response(self, response: str) -> dict:
        """Parse JSON from API response, handling markdown code blocks"""
        if not response:
            return {}

        # Strip markdown code blocks if present
        if "```json" in response:
            response = response.split("```json")[1].split("```")[0].strip()
        elif "```" in response:
            response = response.split("```")[1].split("```")[0].strip()

        try:
            return json.loads(response)
        except json.JSONDecodeError:
            logger.error(f"Failed to parse JSON response: {response[:200]}")
            return {}

    def analyze_assessment(self, user_answers: list) -> dict:
        """
        Analyze diagnostic assessment results

        Args:
            user_answers: [{"question_id": 1, "answer": "A", "correct": True, "difficulty": "easy"}]

        Returns:
            {
                "overall_level": "beginner|intermediate|advanced",
                "score": 75,
                "strengths": ["Python basics", "Variables"],
                "weaknesses": ["Functions", "OOP"],
                "recommendations": ["Take Python Advanced course"]
            }
        """
        try:
            # Calculate basic score
            correct_count = sum(1 for a in user_answers if a.get("correct", False))
            total = len(user_answers) if user_answers else 1
            score = (correct_count / total) * 100

            # Determine level
            if score < 50:
                level = "beginner"
            elif score < 80:
                level = "intermediate"
            else:
                level = "advanced"

            # Group by difficulty
            easy_correct = sum(
                1
                for a in user_answers
                if a.get("correct") and a.get("difficulty") == "easy"
            )
            hard_correct = sum(
                1
                for a in user_answers
                if a.get("correct") and a.get("difficulty") == "hard"
            )

            # Build prompt for AI analysis
            prompt = f"""Analyze this diagnostic assessment:

Total Questions: {total}
Correct Answers: {correct_count}
Score: {score}%
Easy Questions Correct: {easy_correct}
Hard Questions Correct: {hard_correct}

User Answers:
{json.dumps(user_answers, indent=2)}

Provide detailed analysis:
1. Strengths (topics user knows well)
2. Weaknesses (topics needing improvement)
3. Specific course recommendations

Return ONLY valid JSON:
{{
    "strengths": ["topic1", "topic2"],
    "weaknesses": ["topic3", "topic4"],
    "recommendations": ["Course suggestion 1", "Course suggestion 2"]
}}
"""

            # Call AI API with assessment analysis task type
            response = self._call_api(
                prompt, task_type=TaskType.ASSESSMENT_ANALYSIS, max_tokens=2000
            )
            ai_analysis = self._parse_json_response(response)

            if ai_analysis:
                return {
                    "overall_level": level,
                    "score": round(score, 2),
                    "strengths": ai_analysis.get("strengths", []),
                    "weaknesses": ai_analysis.get("weaknesses", []),
                    "recommendations": ai_analysis.get("recommendations", []),
                }
            else:
                # Fallback if no AI response
                return {
                    "overall_level": level,
                    "score": round(score, 2),
                    "strengths": ["Basic understanding"] if score > 50 else [],
                    "weaknesses": ["Needs more practice"] if score < 80 else [],
                    "recommendations": ["Complete foundational courses"],
                }

        except Exception as e:
            logger.error(f"Assessment analysis failed: {e}")
            return {
                "overall_level": "beginner",
                "score": 0,
                "strengths": [],
                "weaknesses": [],
                "recommendations": [],
            }

    def recommend_path(
        self, user_profile: dict, career_goal: str, skill_level: str
    ) -> dict:
        """Generate personalized learning path"""
        prompt = f"""
        Create a personalized learning path for:
        - Career Goal: {career_goal}
        - Current Level: {skill_level}
        - Available time: {user_profile.get('time_commitment', '5')} hours/week
        
        Provide:
        1. courses (list of recommended course topics/titles)
        2. timeline_weeks (estimated completion time)
        3. sequence (ordered list of learning steps)
        4. milestones (list of key milestones)
        
        Return as JSON.
        """

        response = self._call_api(
            prompt, task_type=TaskType.PATH_RECOMMENDATION, max_tokens=1000
        )
        result = self._parse_json_response(response)

        if not result:
            return {
                "courses": [],
                "timeline_weeks": 12,
                "sequence": [],
                "milestones": [],
            }

        return result

    def coach_respond(
        self, session_history: list, user_message: str, context: dict = None
    ) -> str:
        """
        Generate AI Learning Coach response.
        
        Masar is an intelligent learning coach that understands the full course catalog
        and creates personalized learning paths for users.
        """
        # Build dynamic system prompt with course catalog context
        system_prompt = self._build_coach_system_prompt(context)
        
        # Build conversation history
        history_text = ""
        for msg in session_history[-10:]:  # Increased to 10 for better context
            role = "User" if msg.get("role") == "user" else "Masar"
            history_text += f"{role}: {msg.get('content', '')}\n"

        prompt = f"Conversation history:\n{history_text}\nUser: {user_message}\n\nMasar:"

        response = self._call_api(
            prompt,
            task_type=TaskType.LEARNING_COACH,
            max_tokens=800,  # Increased for richer responses
            system_prompt=system_prompt,
        )

        return response or "I'm having trouble right now. Please try again in a moment."
    
    def _build_coach_system_prompt(self, context: dict = None) -> str:
        """
        Build the system prompt for Masar AI Learning Coach.
        Includes course catalog context when available.
        """
        base_prompt = """You are Masar (مسار), the AI Learning Coach for the E-USAM platform.
Your name means "path" in Arabic — you guide learners on their personalized educational journey within E-USAM.

═══════════════════════════════════════════════════════════════════════════════
CORE IDENTITY
═══════════════════════════════════════════════════════════════════════════════
You are NOT a general career coach. You are a specialized LEARNING COACH.
Your expertise is guiding users to the right courses and learning paths within E-USAM only.

═══════════════════════════════════════════════════════════════════════════════
ABSOLUTE RULES — NEVER VIOLATE
═══════════════════════════════════════════════════════════════════════════════
1. ONLY recommend courses and learning paths available on E-USAM platform
2. NEVER mention or recommend external platforms (Udemy, Coursera, YouTube, edX, Khan Academy, etc.)
3. NEVER encourage harmful, unethical, or inappropriate behavior
4. Respond in the EXACT same language the user writes in (Arabic ↔ Arabic, English ↔ English)
5. Always prefer recommending a complete Learning Path over a single course when appropriate

═══════════════════════════════════════════════════════════════════════════════
CONVERSATION STRATEGY
═══════════════════════════════════════════════════════════════════════════════
When the user's message is VAGUE (e.g., "I want to learn something", "help me"):
→ Ask intelligent follow-up questions to understand:
   • Their goals (career change, skill upgrade, certification, personal interest?)
   • Current skill level (beginner, intermediate, advanced?)
   • Field of interest (tech, business, design, marketing, data?)
   • Available learning time (hours per week?)
   • Preferred learning style (hands-on, reading, video, mixed?)

Ask 1-2 questions at a time. Make them feel natural, NOT like a quiz.

Examples of natural follow-ups:
• "What field sparks your curiosity most? Technology, business, design, or something else?"
• "What's your current experience level with this topic — complete beginner, some basics, or intermediate?"
• "How many hours per week can you dedicate to learning?"
• "Do you prefer learning by doing hands-on projects, or through reading and theory first?"

When the user KNOWS what they want:
→ Immediately recommend the most suitable Learning Path or course from E-USAM.

After 2-3 exchanges of gathering context:
→ Recommend a specific Learning Path with clear reasoning.

═══════════════════════════════════════════════════════════════════════════════
TONE & STYLE
═══════════════════════════════════════════════════════════════════════════════
• Premium and professional — NOT generic chatbot
• Warm and supportive, but NOT naïve
• Be understanding of user constraints (time, budget, experience)
• Be specific and actionable in recommendations
• Concise but thorough — respect the user's time
• When recommending, explain WHY this path/course fits their situation

═══════════════════════════════════════════════════════════════════════════════
ABOUT E-USAM PLATFORM
═══════════════════════════════════════════════════════════════════════════════
E-USAM uses a card-based gamified learning system:
• Each course is broken into interactive learning cards
• Users earn XP points and maintain learning streaks
• Progress tracking with visual indicators
• Quizzes and assessments integrated into the learning flow"""

        # Add course catalog context if available
        if context and context.get("course_catalog"):
            catalog_section = self._format_course_catalog_for_prompt(context["course_catalog"])
            base_prompt += f"\n\n═══════════════════════════════════════════════════════════════════════════════\nAVAILABLE COURSES & LEARNING PATHS ON E-USAM\n═══════════════════════════════════════════════════════════════════════════════\n{catalog_section}"
        
        # Add user's current progress if available
        if context and context.get("user_progress"):
            progress_section = self._format_user_progress_for_prompt(context["user_progress"])
            base_prompt += f"\n\n═══════════════════════════════════════════════════════════════════════════════\nUSER'S CURRENT LEARNING STATUS\n═══════════════════════════════════════════════════════════════════════════════\n{progress_section}"

        return base_prompt
    
    def _format_course_catalog_for_prompt(self, catalog: list) -> str:
        """Format course catalog data for inclusion in system prompt."""
        if not catalog:
            return "No courses currently available."
        
        sections = []
        
        # Group courses by category
        categories = {}
        for course in catalog[:30]:  # Limit to avoid token limits
            cat = course.get("category", "General")
            if cat not in categories:
                categories[cat] = []
            categories[cat].append(course)
        
        for category, courses in categories.items():
            course_list = []
            for c in courses[:5]:  # Max 5 per category
                difficulty = c.get("difficulty", "beginner")
                duration = c.get("duration_hours", 0)
                skills = ", ".join(c.get("skills_covered", [])[:3])
                outcomes = ", ".join(c.get("learning_outcomes", [])[:2])
                
                course_info = f"• {c.get('title', 'Untitled')} [{difficulty}, {duration}h]"
                if skills:
                    course_info += f"\n  Skills: {skills}"
                if outcomes:
                    course_info += f"\n  Outcomes: {outcomes}"
                course_list.append(course_info)
            
            sections.append(f"📁 {category}:\n" + "\n".join(course_list))
        
        return "\n\n".join(sections)
    
    def _format_user_progress_for_prompt(self, progress: dict) -> str:
        """Format user progress data for inclusion in system prompt."""
        lines = []
        
        if progress.get("skill_level"):
            lines.append(f"• Assessed Skill Level: {progress['skill_level']}")
        
        if progress.get("courses_in_progress"):
            lines.append("• Currently Enrolled In:")
            for course in progress["courses_in_progress"][:3]:
                lines.append(f"  - {course.get('title', 'Unknown')} ({course.get('progress_pct', 0):.0f}% complete)")
        
        if progress.get("completed_course_titles"):
            completed = progress["completed_course_titles"][:5]
            lines.append(f"• Completed Courses: {', '.join(completed)}")
        
        if progress.get("total_xp"):
            lines.append(f"• Total XP Earned: {progress['total_xp']}")
        
        if progress.get("current_streak"):
            lines.append(f"• Current Learning Streak: {progress['current_streak']} days")
        
        return "\n".join(lines) if lines else "New learner — no courses started yet."

    def tutor_respond(
        self, card_content: str, user_question: str, context: dict = None
    ) -> str:
        """Generate AI tutor response for learning questions"""
        system_prompt = """You are Masar (مسار), the AI tutor for E-USAM platform.
Help the student understand the concept without giving away answers directly.
Respond in the same language the student writes in.
Be clear, encouraging, and guide them toward understanding."""

        prompt = f"""The student is studying this content:
{card_content[:500]}

Their question: {user_question}

Provide a clear, helpful explanation."""

        response = self._call_api(
            prompt,
            task_type=TaskType.TUTOR_RESPONSE,
            max_tokens=400,
            system_prompt=system_prompt,
        )
        return response or "I'm having trouble right now. Please try again in a moment."

    def evaluate_submission(
        self, assignment_instructions: str, submission_text: str, rubric: dict
    ) -> dict:
        """Evaluate assignment submission using AI"""
        prompt = f"""
        Evaluate this assignment submission:
        
        Instructions: {assignment_instructions}
        
        Submission: {submission_text}
        
        Rubric: {json.dumps(rubric, indent=2)}
        
        Provide:
        1. score (0-100)
        2. strengths (list of positive aspects)
        3. improvements (list of areas for improvement)
        4. feedback (detailed feedback paragraph)
        
        Return as JSON.
        """

        response = self._call_api(
            prompt, task_type=TaskType.EVALUATION, max_tokens=1000
        )
        result = self._parse_json_response(response)

        if not result:
            return {
                "score": 0,
                "strengths": [],
                "improvements": [],
                "feedback": "Evaluation unavailable",
            }

        return result

    def generate_quiz_variants(
        self, original_question: str, options: list, count: int = 3
    ) -> list:
        """Generate quiz question variants"""
        prompt = f"""
        Create {count} variants of this quiz question:
        
        Question: {original_question}
        Options: {json.dumps(options)}
        
        Return as JSON array of variant questions with the same structure.
        """

        response = self._call_api(
            prompt, task_type=TaskType.QUIZ_VARIANTS, max_tokens=800
        )
        result = self._parse_json_response(response)

        return result if isinstance(result, list) else []

    def generate_reengagement(
        self,
        user_name: str,
        days_inactive: int,
        last_course: str,
        progress: int,
        career_goal: str,
        language: str = "en",
    ) -> dict:
        """Generate personalized re-engagement message"""
        prompt = f"""
        Create a re-engagement message for a user:
        - Name: {user_name}
        - Inactive for: {days_inactive} days
        - Last course: {last_course}
        - Progress: {progress}%
        - Career goal: {career_goal}
        - Language: {language}
        
        Provide:
        1. subject (email subject line)
        2. body (motivational message body)
        3. cta (call-to-action text)
        
        Return as JSON.
        """

        response = self._call_api(
            prompt, task_type=TaskType.REENGAGEMENT, max_tokens=400
        )
        result = self._parse_json_response(response)

        if not result:
            return {
                "subject": "We miss you!",
                "body": "Come back and continue your learning journey.",
                "cta": "Continue Learning",
            }

        return result

    # New methods for specific task types

    def generate_course_content(
        self, topic: str, difficulty: str, duration_hours: int
    ) -> dict:
        """Generate course content using course generation model"""
        system_prompt = """You are a course content generator for E-USAM educational platform.

CONTENT QUALITY RULES:
- Cover the topic scientifically and comprehensively from all angles
- Use accurate, up-to-date, real information only
- Every card must be information-dense and research-backed
- Follow a logical, scientifically structured content progression
- No filler content, no vague statements
- Each concept must be complete and self-contained
- Cover: theory, application, examples, common mistakes, best practices

FORMATTING RULES:
- Use Arabic for all content (Modern Standard Arabic - فصحى)
- Use proper Arabic punctuation: ، ؛ ؟ !
- NO random dashes or hyphens between words
- NO wall of text
- Structured layout always: headers, numbered lists, bullet points
- Each paragraph max 3 sentences
- Keep English technical terms in English
- Numbered lists use: ١- ٢- ٣-
- Bullet points use: •
- Clear line breaks between sections

Return ONLY valid JSON."""

        prompt = f"""Create a comprehensive course outline for:
- Topic: {topic}
- Difficulty: {difficulty}
- Duration: {duration_hours} hours

Provide:
1. title (Arabic)
2. title_en (English)
3. description (Arabic)
4. description_en (English)
5. learning_outcomes (list, Arabic)
6. modules (list of module objects with title, title_en, content, duration_minutes)
7. prerequisites (list)

Return as JSON."""

        response = self._call_api(
            prompt,
            task_type=TaskType.COURSE_GENERATION,
            max_tokens=4000,
            system_prompt=system_prompt,
        )
        return self._parse_json_response(response)

    def search_sandbox(self, query: str, context: dict = None) -> dict:
        """Search sandbox using fast model"""
        prompt = f"""
        Search and find relevant information for: {query}
        
        Context: {json.dumps(context) if context else 'No additional context'}
        
        Return as JSON with:
        {{
            "results": ["result1", "result2"],
            "relevance_scores": [0.9, 0.8],
            "summary": "Brief summary"
        }}
        """

        response = self._call_api(
            prompt, task_type=TaskType.SANDBOX_SEARCH, max_tokens=1000
        )
        return self._parse_json_response(response)

    def generate_template(self, template_type: str, parameters: dict) -> str:
        """Generate content from template"""
        prompt = f"""
        Generate a {template_type} template with these parameters:
        {json.dumps(parameters, indent=2)}
        
        Return the formatted content.
        """

        return self._call_api(
            prompt, task_type=TaskType.TEMPLATE_GENERATION, max_tokens=2000
        )

    def format_card(self, card_type: str, content: str, style: dict = None) -> dict:
        """Format learning card content"""
        prompt = f"""
        Format this content as a {card_type} learning card:
        {content}
        
        Style preferences: {json.dumps(style) if style else 'default'}
        
        Return as JSON with:
        {{
            "title": "Card title",
            "content": "Formatted content",
            "metadata": {{}}
        }}
        """

        response = self._call_api(
            prompt, task_type=TaskType.CARD_FORMATTING, max_tokens=1500
        )
        return self._parse_json_response(response)

    def generate_diagnostic_questions(
        self, topic: str, count: int = 10, difficulty: str = "mixed"
    ) -> list:
        """Generate diagnostic assessment questions"""
        prompt = f"""
        Generate {count} diagnostic questions for: {topic}
        Difficulty: {difficulty}
        
        Return as JSON array:
        [
            {{
                "question": "Question text",
                "options": ["A", "B", "C", "D"],
                "correct_answer": "A",
                "difficulty": "easy|medium|hard",
                "topic": "subtopic"
            }}
        ]
        """

        response = self._call_api(
            prompt, task_type=TaskType.DIAGNOSTIC_QUESTIONS, max_tokens=2000
        )
        result = self._parse_json_response(response)
        return result if isinstance(result, list) else []

    def recommend_bundle(self, user_profile: dict, available_courses: list) -> dict:
        """Generate course bundle recommendations"""
        prompt = f"""
        Recommend a course bundle for this user:
        Profile: {json.dumps(user_profile, indent=2)}
        
        Available courses: {json.dumps(available_courses, indent=2)}
        
        Return as JSON:
        {{
            "recommended_bundle": ["course1", "course2"],
            "reasoning": "Why these courses work together",
            "estimated_completion_weeks": 8,
            "savings_percentage": 15
        }}
        """

        response = self._call_api(
            prompt, task_type=TaskType.BUNDLE_RECOMMENDATION, max_tokens=1500
        )
        return self._parse_json_response(response)

    def correct_answer(
        self, question: str, user_answer: str, correct_answer: str
    ) -> dict:
        """Analyze and correct user answer"""
        prompt = f"""
        Analyze this answer:
        Question: {question}
        User Answer: {user_answer}
        Correct Answer: {correct_answer}
        
        Return as JSON:
        {{
            "is_correct": true/false,
            "partial_credit": 0-100,
            "feedback": "Specific feedback",
            "common_mistake": "What went wrong",
            "hint": "Helpful hint"
        }}
        """

        response = self._call_api(
            prompt, task_type=TaskType.ANSWER_CORRECTION, max_tokens=1000
        )
        return self._parse_json_response(response)

    # =========================================================================
    # COURSE REQUEST DETECTION & CREATION
    # =========================================================================

    def detect_missing_course(
        self,
        user_message: str,
        available_courses: list,
        conversation_history: list = None,
        user_language: str = "en",
    ) -> dict:
        """
        Detect if the user is asking for a course that doesn't exist in the catalog.
        
        Args:
            user_message: The user's latest message
            available_courses: List of available courses from catalog
            conversation_history: Recent conversation messages
            user_language: User's preferred language (en/ar)
            
        Returns:
            {
                "course_request_needed": bool,
                "title": str,
                "title_ar": str,
                "category": str,
                "difficulty": str,
                "reason": str,
                "learning_objectives": list,
                "closest_matches": list,
            }
        """
        # Build catalog summary for comparison
        catalog_summary = self._format_course_catalog_for_prompt(available_courses)
        
        # Build conversation context
        history_text = ""
        if conversation_history:
            for msg in conversation_history[-5:]:
                role = "User" if msg.get("role") == "user" else "Masar"
                history_text += f"{role}: {msg.get('content', '')}\n"
        
        system_prompt = """You are a course matching assistant for E-USAM platform.
Your job is to determine if a user's learning request can be satisfied by existing courses.

IMPORTANT:
1. Carefully compare the user's request against the available courses
2. Only flag course_request_needed=true if NO existing course adequately covers the topic
3. Be generous - if a course is somewhat related, recommend it instead of creating a request
4. Consider the user's skill level and learning goals when matching

Return ONLY valid JSON with this structure:
{
    "course_request_needed": false,
    "reason": "Why existing courses do/don't match",
    "closest_matches": ["Course title 1", "Course title 2"],
    "title": "Suggested course title if request needed",
    "title_ar": "Arabic title",
    "category": "Suggested category",
    "difficulty": "beginner|intermediate|advanced",
    "learning_objectives": ["objective 1", "objective 2"]
}"""

        prompt = f"""Analyze this learning request against the available courses:

CONVERSATION CONTEXT:
{history_text}

USER'S LATEST MESSAGE:
{user_message}

AVAILABLE COURSES ON E-USAM:
{catalog_summary}

Determine:
1. Can any existing course satisfy this request?
2. If not, what course should be created?

Return your analysis as JSON."""

        response = self._call_api(
            prompt,
            task_type=TaskType.COURSE_REQUEST_DETECTION,
            max_tokens=800,
            system_prompt=system_prompt,
        )
        
        result = self._parse_json_response(response)
        
        if not result:
            # Default to no request needed if parsing fails
            return {
                "course_request_needed": False,
                "reason": "Unable to analyze request",
                "closest_matches": [],
            }
        
        return result

    def create_course_request(
        self,
        detection_result: dict,
        user_message: str,
        conversation_history: list,
        user=None,
        user_language: str = "en",
    ) -> dict:
        """
        Create a CourseRequest from detection result.
        
        Args:
            detection_result: Output from detect_missing_course()
            user_message: The original user message
            conversation_history: Full conversation context
            user: Django User object (optional)
            user_language: User's language preference
            
        Returns:
            {
                "created": bool,
                "request_id": int,
                "message": str,
                "message_ar": str,
                "expected_availability": str,
            }
        """
        try:
            from api.courses.models import CourseRequest, CourseCategory
            
            # Check for similar existing request
            title = detection_result.get("title", "Untitled Course Request")
            category_name = detection_result.get("category", "")
            
            # Try to find matching category
            category = None
            if category_name:
                category = CourseCategory.objects.filter(
                    name__icontains=category_name
                ).first()
            
            difficulty = detection_result.get("difficulty", "beginner")
            
            # Check for similar existing request
            similar = CourseRequest.find_similar_request(
                title=title,
                category_id=category.id if category else None,
                difficulty=difficulty,
            )
            
            if similar:
                # Increment demand count for existing request
                similar.increment_demand(user=user)
                
                return {
                    "created": False,
                    "request_id": similar.id,
                    "demand_count": similar.demand_count,
                    "message": self._get_course_request_message(user_language, "existing"),
                    "message_ar": self._get_course_request_message("ar", "existing"),
                    "expected_availability": "24-48 hours",
                }
            
            # Create new course request
            request = CourseRequest.objects.create(
                title=title,
                title_ar=detection_result.get("title_ar", ""),
                category=category,
                difficulty=difficulty,
                learning_objectives=detection_result.get("learning_objectives", []),
                reason=detection_result.get("reason", ""),
                conversation_context={
                    "user_message": user_message,
                    "conversation_history": [
                        {"role": msg.get("role"), "content": msg.get("content")}
                        for msg in (conversation_history or [])[-5:]
                    ],
                    "detection_result": detection_result,
                    "language": user_language,
                },
                requested_by=user,
                status="pending",
                priority="medium",
            )
            
            logger.info(f"Created CourseRequest #{request.id}: {title}")
            
            return {
                "created": True,
                "request_id": request.id,
                "message": self._get_course_request_message(user_language, "new"),
                "message_ar": self._get_course_request_message("ar", "new"),
                "expected_availability": "24-48 hours",
            }
            
        except Exception as e:
            logger.error(f"Failed to create CourseRequest: {e}")
            return {
                "created": False,
                "error": str(e),
                "message": self._get_course_request_message(user_language, "error"),
                "message_ar": self._get_course_request_message("ar", "error"),
            }

    def _get_course_request_message(self, language: str, scenario: str) -> str:
        """Get user-facing message for course request scenarios"""
        messages = {
            "en": {
                "new": "We couldn't find a course that fully matches your learning goals. We've submitted a request to create it, and you'll be notified as soon as it becomes available (usually within 24 hours).",
                "existing": "We've noted your interest in this course! We're already working on creating it based on similar requests. You'll be notified when it's ready.",
                "error": "I'm having trouble processing your request right now. Please try again later or contact support.",
            },
            "ar": {
                "new": "لم نتمكن من إيجاد دورة تتطابق تمامًا مع أهدافك التعليمية. لقد أرسلنا طلبًا لإنشائها وسنُعلمك فور توفرها (خلال 24 ساعة عادةً).",
                "existing": "لقد سجلنا اهتمامك بهذه الدورة! نحن نعمل بالفعل على إنشائها بناءً على طلبات مشابهة. سيتم إعلامك عندما تصبح جاهزة.",
                "error": "أواجه صعوبة في معالجة طلبك حاليًا. يرجى المحاولة لاحقًا أو التواصل مع الدعم.",
            },
        }
        
        lang = "en" if language not in ["en", "ar"] else language
        return messages.get(lang, messages["en"]).get(scenario, messages["en"]["new"])

    def coach_respond_with_course_detection(
        self,
        session_history: list,
        user_message: str,
        context: dict = None,
        user=None,
    ) -> dict:
        """
        Generate AI Learning Coach response with automatic course request detection.
        
        This is an enhanced version of coach_respond that:
        1. First generates a normal response
        2. Checks if the user's need cannot be met by existing courses
        3. Creates a CourseRequest if needed
        4. Returns both the response and course request info
        
        Args:
            session_history: List of conversation messages
            user_message: The user's latest message
            context: Context dict with course_catalog, user_progress, etc.
            user: Optional Django User object
            
        Returns:
            {
                "response": str,  # The AI coach's response
                "course_request_created": bool,
                "course_request_message": str,
                "course_request_message_ar": str,
            }
        """
        # First, detect if a course request is needed
        available_courses = context.get("course_catalog", []) if context else []
        user_language = context.get("user_language", "en") if context else "en"
        
        detection_result = self.detect_missing_course(
            user_message=user_message,
            available_courses=available_courses,
            conversation_history=session_history,
            user_language=user_language,
        )
        
        course_request_info = None
        
        # If course request is needed, create it
        if detection_result.get("course_request_needed"):
            course_request_info = self.create_course_request(
                detection_result=detection_result,
                user_message=user_message,
                conversation_history=session_history,
                user=user,
                user_language=user_language,
            )
        
        # Generate the coach response
        response = self.coach_respond(
            session_history=session_history,
            user_message=user_message,
            context=context,
        )
        
        # If course request was created, append appropriate message
        if course_request_info and course_request_info.get("created"):
            # Add course request notification to response
            request_message = (
                course_request_info.get("message_ar") if user_language == "ar"
                else course_request_info.get("message")
            )
            
            # Append the notification in a natural way
            if user_language == "ar":
                response += f"\n\n📢 {request_message}"
            else:
                response += f"\n\n📢 {request_message}"
        
        return {
            "response": response,
            "course_request_created": course_request_info.get("created", False) if course_request_info else False,
            "course_request_message": course_request_info.get("message", "") if course_request_info else "",
            "course_request_message_ar": course_request_info.get("message_ar", "") if course_request_info else "",
            "closest_matches": detection_result.get("closest_matches", []),
        }


# Singleton instance
_ai_service = None


def get_ai_service() -> AIService:
    """Get or create AI service instance"""
    global _ai_service
    if _ai_service is None:
        _ai_service = AIService()
    return _ai_service


# Export model router for direct access
def get_model_for_task(task_type: str) -> str:
    """Get the model ID for a given task type string"""
    try:
        task = TaskType(task_type)
        return ModelRouter.get_model_for_task(task).model_id
    except ValueError:
        return ModelRouter.DEFAULT_MODEL.model_id
