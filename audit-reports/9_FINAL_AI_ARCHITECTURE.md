# E-USAM PLATFORM - FINAL AI ARCHITECTURE (AWS Bedrock)

**Date:** 2026-06-21  
**Decision:** Migrate from Anthropic Direct API → AWS Bedrock  
**Status:** 🔴 **FINAL PRE-IMPLEMENTATION VERSION**  
**Cost Savings:** 83-93% vs Anthropic Direct ($200-500/mo → $30-50/mo for 1K users)

---

## 🎯 EXECUTIVE DECISION

**APPROVED APPROACH:** AWS Bedrock Multi-Model Strategy

**Rationale:**
1. **Cost Optimization:** Bedrock models are 5-15x cheaper than Claude direct
2. **Feature Parity:** Can achieve same functionality with cheaper models
3. **Scalability:** Multiple models allow task-specific optimization
4. **Provider Provided:** User supplied AWS Bedrock credentials (clear intent)

**REJECTED APPROACH:** Anthropic Direct API (current E-USAM code)
- Reason: Too expensive for MVP ($200-500/month vs $30-50/month)
- Action Required: Refactor `services/ai_service.py` to use Bedrock

---

## 📊 UNIFIED FEATURE SET (10 Features)

Merging E-USAM requirements + AI_ARCHITECTURE capabilities:

| # | Feature | E-USAM? | AI_ARCH? | Status | Model | Priority |
|---|---------|---------|----------|--------|-------|----------|
| 1 | **Course Content Generation** | ❌ | ✅ | NEW | Qwen3 235B | 🟡 LOW (admin tool) |
| 2 | **Career Assessment Analysis** | ✅ | ~Diagnostic | MERGE | Llama 4 Scout | 🔴 HIGH |
| 3 | **Learning Path Generation** | ✅ | ~Bundle Rec | MERGE | Llama 4 Maverick | 🔴 HIGH |
| 4 | **AI Career Coach** | ✅ | ✅ | KEEP | Llama 4 Scout | 🔴 HIGH |
| 5 | **AI Tutor (Card Help)** | ✅ | ❌ | ADD | Gemma 4 E2B | ⚠️ MEDIUM |
| 6 | **Assignment Grading** | ✅ | ~Answer Check | MERGE | Qwen3 235B | ⚠️ MEDIUM |
| 7 | **AI Insights Generation** | ✅ | ❌ | ADD | Llama 4 Scout | ⚠️ MEDIUM |
| 8 | **Answer Correction (Quiz)** | ~ | ✅ | KEEP | Gemma 4 E2B | ⚠️ MEDIUM |
| 9 | **Sandbox/Template Search** | ❌ | ✅ | NEW | Gemma 4 E2B | 🟡 LOW |
| 10 | **Card Formatting** | ❌ | ✅ | NEW | Gemma 4 E2B | 🟡 LOW |

---

## 🏗️ ARCHITECTURE OVERVIEW

### Current E-USAM Structure (TO BE REPLACED):
```
backend/services/
└── ai_service.py          # Uses Anthropic direct API ❌
    ├── analyze_assessment()
    ├── recommend_path()
    ├── coach_conversation()
    ├── tutor_help()
    ├── grade_assignment()
    └── generate_user_insights()
```

### NEW Bedrock-Based Structure:
```
backend/ai/
├── bedrock_client.py           # AWS Bedrock connection
├── model_router.py             # Smart model selection per task
├── schemas/
│   ├── course.py              # Course generation schema
│   ├── assessment.py          # Assessment/diagnostic schema
│   └── responses.py           # AI response schemas
├── prompts/
│   ├── course_generation.py
│   ├── assessment_analysis.py
│   ├── path_generation.py
│   ├── coach.py
│   ├── tutor.py
│   ├── grading.py
│   ├── insights.py
│   └── answer_correction.py
└── services/
    ├── course_generator.py     # NEW (admin tool)
    ├── assessment_service.py   # MIGRATED from ai_service
    ├── path_service.py         # MIGRATED (was empty)
    ├── coach_service.py        # MIGRATED
    ├── tutor_service.py        # MIGRATED
    ├── grading_service.py      # MIGRATED
    └── insights_service.py     # MIGRATED
```

---

## 🤖 MODEL SELECTION MATRIX

### Pricing Reference (AWS Bedrock us-east-2):

| Model | Input $/1M | Output $/1M | Speed | Use Case |
|-------|-----------|-------------|-------|----------|
| **Qwen3 235B** | $0.22 | $0.88 | Medium | High-quality content generation |
| **Llama 4 Scout 17B** | $0.17 | $0.66 | Fast | Real-time chat, diagnostics |
| **Llama 4 Maverick 17B** | $0.24 | $0.97 | Medium | Recommendations, analysis |
| **Gemma 4 E2B** | $0.04 | $0.08 | Very Fast | Simple tasks, formatting |
| ~~Claude Sonnet 4.6~~ | ~~$3.00~~ | ~~$15.00~~ | Fast | ❌ TOO EXPENSIVE |

### Model Assignment:

```python
# backend/ai/model_router.py

class ModelRouter:
    """
    Centralized model selection - NEVER hardcode model IDs elsewhere
    """
    
    MODELS = {
        # Admin Tools (one-time, high quality needed)
        "course_generation": "qwen3-235b-a22b-instruct",
        
        # Student-Facing Real-Time (frequent, must be fast + cheap)
        "assessment_analysis": "meta.llama4-scout-17b-instruct-v1:0",
        "path_generation": "meta.llama4-maverick-17b-instruct-v1:0",
        "coach_chat": "meta.llama4-scout-17b-instruct-v1:0",
        "tutor_help": "google.gemma-4-e2b",
        "answer_correction": "google.gemma-4-e2b",
        "insights_generation": "meta.llama4-scout-17b-instruct-v1:0",
        
        # Assignment Grading (quality matters, not real-time)
        "assignment_grading": "qwen3-235b-a22b-instruct",
        
        # Utility Functions (cheapest possible)
        "sandbox_search": "google.gemma-4-e2b",
        "template_formatting": "google.gemma-4-e2b",
        "card_formatting": "google.gemma-4-e2b",
    }
    
    @classmethod
    def get(cls, task: str) -> str:
        """
        Get model ID for a task
        Raises ValueError if task not registered (fail fast)
        """
        if task not in cls.MODELS:
            raise ValueError(
                f"Unknown AI task: '{task}'. "
                f"Add to ModelRouter.MODELS first. "
                f"Available: {list(cls.MODELS.keys())}"
            )
        return cls.MODELS[task]
    
    @classmethod
    def get_cost_estimate(cls, task: str, input_tokens: int, output_tokens: int) -> float:
        """Calculate estimated cost for a task"""
        pricing = {
            "qwen3-235b-a22b-instruct": (0.22, 0.88),
            "meta.llama4-scout-17b-instruct-v1:0": (0.17, 0.66),
            "meta.llama4-maverick-17b-instruct-v1:0": (0.24, 0.97),
            "google.gemma-4-e2b": (0.04, 0.08),
        }
        
        model_id = cls.get(task)
        input_cost, output_cost = pricing[model_id]
        
        return (input_tokens * input_cost + output_tokens * output_cost) / 1_000_000
```

**Why These Models?**

1. **Qwen3 235B** for course/assignment generation:
   - Need: High-quality, structured content
   - Why not Claude: $3/$15 vs $0.22/$0.88 (14x cheaper)
   - Frequency: One-time per course/assignment
   
2. **Llama 4 Scout** for coach/assessments:
   - Need: Fast, conversational, real-time
   - Why not Claude: $3/$15 vs $0.17/$0.66 (18x cheaper)
   - Frequency: Multiple times per user session
   
3. **Llama 4 Maverick** for path generation:
   - Need: Smart recommendations, analysis
   - Why: Best balance of capability + cost
   - Frequency: Once per user (after assessment)
   
4. **Gemma 4 E2B** for simple tasks:
   - Need: Fast, cheap, formatting/correction
   - Why: 40x cheaper than Claude ($3/$15 vs $0.04/$0.08)
   - Frequency: Very high (every quiz answer)

---

## 🔧 BEDROCK CLIENT IMPLEMENTATION

### File: `backend/ai/bedrock_client.py`

```python
"""
AWS Bedrock Client - Single Point of Connection
Replaces: services/ai_service.py (Anthropic client)
"""

import boto3
import json
import logging
import os
from typing import Dict, List, Optional
from botocore.exceptions import ClientError

logger = logging.getLogger(__name__)


class BedrockClient:
    """
    AWS Bedrock client wrapper
    Handles all communication with Bedrock models
    """
    
    def __init__(self):
        self.region = os.getenv('AWS_REGION', 'us-east-2')
        self.access_key = os.getenv('AWS_ACCESS_KEY_ID')
        self.secret_key = os.getenv('AWS_SECRET_ACCESS_KEY')
        
        if not self.access_key or not self.secret_key:
            raise ValueError(
                "AWS credentials missing. Set AWS_ACCESS_KEY_ID and "
                "AWS_SECRET_ACCESS_KEY in .env file"
            )
        
        self._client = None
    
    @property
    def client(self):
        """Lazy initialization of Bedrock client"""
        if self._client is None:
            try:
                self._client = boto3.client(
                    service_name='bedrock-runtime',
                    region_name=self.region,
                    aws_access_key_id=self.access_key,
                    aws_secret_access_key=self.secret_key
                )
                logger.info(f"Bedrock client initialized (region: {self.region})")
            except Exception as e:
                logger.error(f"Failed to initialize Bedrock client: {e}")
                raise
        return self._client
    
    def invoke_model(
        self,
        model_id: str,
        messages: List[Dict[str, str]],
        system: Optional[str] = None,
        max_tokens: int = 2000,
        temperature: float = 0.7,
        top_p: float = 0.9
    ) -> str:
        """
        Invoke a Bedrock model
        
        Args:
            model_id: Model identifier (from ModelRouter)
            messages: List of {role, content} dicts
            system: Optional system prompt
            max_tokens: Max output tokens
            temperature: Sampling temperature (0-1)
            top_p: Nucleus sampling parameter
        
        Returns:
            Model response text
        
        Raises:
            ClientError: If API call fails
            ValueError: If response parsing fails
        """
        try:
            # Build request body based on model family
            if 'claude' in model_id.lower():
                body = self._build_claude_body(
                    messages, system, max_tokens, temperature, top_p
                )
            elif 'llama' in model_id.lower():
                body = self._build_llama_body(
                    messages, system, max_tokens, temperature, top_p
                )
            elif 'gemma' in model_id.lower():
                body = self._build_gemma_body(
                    messages, system, max_tokens, temperature, top_p
                )
            elif 'qwen' in model_id.lower():
                body = self._build_qwen_body(
                    messages, system, max_tokens, temperature, top_p
                )
            else:
                raise ValueError(f"Unsupported model family: {model_id}")
            
            # Call Bedrock API
            response = self.client.invoke_model(
                body=json.dumps(body),
                modelId=model_id,
                accept='application/json',
                contentType='application/json'
            )
            
            # Parse response
            response_body = json.loads(response['body'].read())
            text = self._extract_text(response_body, model_id)
            
            logger.info(
                f"Bedrock call successful: {model_id} "
                f"(~{len(text)} chars output)"
            )
            
            return text
            
        except ClientError as e:
            error_code = e.response['Error']['Code']
            error_msg = e.response['Error']['Message']
            logger.error(
                f"Bedrock API error [{error_code}]: {error_msg} "
                f"(model: {model_id})"
            )
            raise
        except Exception as e:
            logger.error(f"Unexpected error calling {model_id}: {e}")
            raise
    
    def _build_claude_body(self, messages, system, max_tokens, temp, top_p):
        """Build request body for Claude models"""
        body = {
            "anthropic_version": "bedrock-2023-05-31",
            "max_tokens": max_tokens,
            "temperature": temp,
            "top_p": top_p,
            "messages": messages
        }
        if system:
            body["system"] = system
        return body
    
    def _build_llama_body(self, messages, system, max_tokens, temp, top_p):
        """Build request body for Llama models"""
        # Combine system + messages into prompt
        prompt = ""
        if system:
            prompt = f"<|system|>\n{system}\n</s>\n"
        
        for msg in messages:
            role = msg['role']
            content = msg['content']
            if role == 'user':
                prompt += f"<|user|>\n{content}\n</s>\n"
            elif role == 'assistant':
                prompt += f"<|assistant|>\n{content}\n</s>\n"
        
        prompt += "<|assistant|>\n"
        
        return {
            "prompt": prompt,
            "max_gen_len": max_tokens,
            "temperature": temp,
            "top_p": top_p
        }
    
    def _build_gemma_body(self, messages, system, max_tokens, temp, top_p):
        """Build request body for Gemma models"""
        # Gemma uses simple prompt format
        prompt = ""
        if system:
            prompt = f"{system}\n\n"
        
        for msg in messages:
            role = msg['role'].capitalize()
            content = msg['content']
            prompt += f"{role}: {content}\n\n"
        
        prompt += "Assistant:"
        
        return {
            "prompt": prompt,
            "max_tokens": max_tokens,
            "temperature": temp,
            "top_p": top_p
        }
    
    def _build_qwen_body(self, messages, system, max_tokens, temp, top_p):
        """Build request body for Qwen models"""
        # Qwen supports chat format like Claude
        body = {
            "max_tokens": max_tokens,
            "temperature": temp,
            "top_p": top_p,
            "messages": messages
        }
        if system:
            body["system"] = system
        return body
    
    def _extract_text(self, response_body: dict, model_id: str) -> str:
        """Extract text from model response based on model family"""
        if 'claude' in model_id.lower():
            return response_body['content'][0]['text']
        elif 'llama' in model_id.lower():
            return response_body['generation']
        elif 'gemma' in model_id.lower():
            return response_body['output']
        elif 'qwen' in model_id.lower():
            return response_body['output']['choices'][0]['message']['content']
        else:
            # Fallback: try common keys
            for key in ['text', 'output', 'generation', 'content']:
                if key in response_body:
                    return response_body[key]
            raise ValueError(f"Cannot extract text from response: {response_body}")


# Global singleton instance
_bedrock_client = None

def get_bedrock_client() -> BedrockClient:
    """Get or create Bedrock client singleton"""
    global _bedrock_client
    if _bedrock_client is None:
        _bedrock_client = BedrockClient()
    return _bedrock_client
```

---

## 📝 FEATURE-BY-FEATURE MIGRATION

### Feature 1: Course Content Generation (NEW)

**Source:** AI_ARCHITECTURE.md  
**Status:** NEW (not in E-USAM)  
**Priority:** 🟡 LOW (admin tool, not MVP-critical)  
**Model:** Qwen3 235B  

**Use Case:** Admin generates full course structure from topic description

**Implementation:** See AI_ARCHITECTURE.md lines 184-371 (already complete)

**Decision:** DEFER TO POST-MVP (Phase 10+)
- Not needed for launch (courses can be created manually)
- Would add ~3 days of work
- Can add later as admin tool

---

### Feature 2: Career Assessment Analysis (MERGE)

**E-USAM Original:**
```python
# services/ai_service.py:69
def analyze_assessment(self, answers: dict) -> dict:
    # Uses Claude Sonnet
    # Returns: skill_level, strengths, gaps, learning_pace, focus_areas
```

**AI_ARCHITECTURE Equivalent:** Diagnostic Questions (different approach)

**NEW UNIFIED APPROACH:**

**File:** `backend/ai/services/assessment_service.py`

```python
"""
Career Assessment Analysis Service
Replaces: services/ai_service.py:analyze_assessment()
Model: Llama 4 Scout 17B (fast + cheap for real-time analysis)
"""

from typing import Dict, List
from ai.bedrock_client import get_bedrock_client
from ai.model_router import ModelRouter
import json
import logging

logger = logging.getLogger(__name__)


ASSESSMENT_SYSTEM_PROMPT = """
You are an expert career counselor and educational psychologist.
Your task is to analyze user responses to career assessment questions and provide insights.

CRITICAL RULES:
1. Return ONLY valid JSON (no markdown, no extra text)
2. Be objective and data-driven in your analysis
3. Provide actionable insights, not generic advice
4. Base conclusions on actual answers, not assumptions

ANALYSIS FRAMEWORK:
- skill_level: Evaluate based on technical depth + experience indicators
- strengths: Identify 3-5 demonstrable skills from answers
- gaps: Identify 3-5 missing/weak areas that need development
- learning_pace: Estimate based on current level + time availability
- focus_areas: Prioritize 3-5 areas that align with their career goal

Return in this exact JSON format:
{
  "skill_level": "beginner" | "intermediate" | "advanced",
  "strengths": ["strength1", "strength2", ...],
  "gaps": ["gap1", "gap2", ...],
  "learning_pace": "slow" | "moderate" | "fast",
  "focus_areas": ["area1", "area2", ...],
  "confidence_score": 0.0-1.0,
  "recommended_start_level": "beginner" | "intermediate" | "advanced"
}
"""

ASSESSMENT_ANALYSIS_PROMPT = """
Analyze this user's career assessment responses:

CAREER GOAL: {career_goal}
TARGET ROLE: {target_role}

ASSESSMENT ANSWERS:
{answers_json}

USER CONTEXT:
- Time availability: {hours_per_week} hours/week
- Current experience: {experience_level}
- Previous education: {education_background}

Provide a comprehensive analysis following the system prompt format.
"""


class AssessmentService:
    """Service for analyzing career assessments"""
    
    def __init__(self):
        self.client = get_bedrock_client()
        self.model_id = ModelRouter.get("assessment_analysis")
    
    def analyze_assessment(
        self,
        answers: Dict[str, any],
        career_goal: str,
        target_role: str = "",
        hours_per_week: int = 10,
        experience_level: str = "beginner",
        education_background: str = "N/A"
    ) -> Dict:
        """
        Analyze user assessment and generate career insights
        
        Args:
            answers: Dict of {question_id: answer_text/value}
            career_goal: User's stated career goal
            target_role: Specific role they're targeting (optional)
            hours_per_week: Available study time
            experience_level: Self-reported experience
            education_background: Educational background
        
        Returns:
            Dict with skill_level, strengths, gaps, learning_pace, focus_areas
        """
        
        # Format answers for prompt
        answers_formatted = json.dumps(answers, indent=2, ensure_ascii=False)
        
        # Build prompt
        prompt = ASSESSMENT_ANALYSIS_PROMPT.format(
            career_goal=career_goal,
            target_role=target_role or "Not specified",
            answers_json=answers_formatted,
            hours_per_week=hours_per_week,
            experience_level=experience_level,
            education_background=education_background
        )
        
        try:
            # Call Bedrock
            response = self.client.invoke_model(
                model_id=self.model_id,
                messages=[{"role": "user", "content": prompt}],
                system=ASSESSMENT_SYSTEM_PROMPT,
                max_tokens=1500,
                temperature=0.3  # Lower temp for more consistent analysis
            )
            
            # Parse JSON response
            result = self._parse_json_response(response)
            
            # Validate required fields
            required = ['skill_level', 'strengths', 'gaps', 'learning_pace', 'focus_areas']
            if not all(k in result for k in required):
                raise ValueError(f"Missing required fields in response: {result.keys()}")
            
            logger.info(
                f"Assessment analyzed: {career_goal} → {result['skill_level']} "
                f"({len(result['strengths'])} strengths, {len(result['gaps'])} gaps)"
            )
            
            return result
            
        except Exception as e:
            logger.error(f"Assessment analysis failed: {e}")
            # Return safe fallback
            return {
                "skill_level": "intermediate",
                "strengths": [],
                "gaps": [],
                "learning_pace": "moderate",
                "focus_areas": [],
                "confidence_score": 0.0,
                "recommended_start_level": "intermediate",
                "error": str(e)
            }
    
    def _parse_json_response(self, response: str) -> dict:
        """Parse JSON from AI response, handling markdown code blocks"""
        response = response.strip()
        
        # Remove markdown code blocks if present
        if response.startswith("```json"):
            response = response[7:]
        if response.startswith("```"):
            response = response[3:]
        if response.endswith("```"):
            response = response[:-3]
        
        response = response.strip()
        
        try:
            return json.loads(response)
        except json.JSONDecodeError as e:
            logger.error(f"JSON parse error: {e}\nResponse: {response[:500]}")
            raise ValueError(f"Invalid JSON response from AI: {e}")
```

**Cost Estimate:**
- Input: ~800 tokens (assessment + context)
- Output: ~400 tokens (analysis)
- Total: ~1,200 tokens × ($0.17 + $0.66) / 1M = **$0.0010 per assessment**
- vs Anthropic Claude: ~$0.018 per assessment (18x more expensive)

---

### Feature 3: Learning Path Generation (MERGE)

**E-USAM Original:**
```python
# services/ai_service.py:100 (was empty stub)
def recommend_path(self, user_profile, career_goal, skill_level):
    pass  # TODO: Implement
```

**AI_ARCHITECTURE Equivalent:** Bundle Recommendation (similar concept)

**NEW UNIFIED APPROACH:**

**File:** `backend/ai/services/path_service.py`

```python
"""
Learning Path Generation Service
Replaces: services/path_service.py (was empty)
Model: Llama 4 Maverick 17B (smart recommendations)
"""

from typing import Dict, List
from ai.bedrock_client import get_bedrock_client
from ai.model_router import ModelRouter
import json
import logging

logger = logging.getLogger(__name__)


PATH_SYSTEM_PROMPT = """
You are an expert learning path designer and career coach.
Your task is to create personalized learning roadmaps based on user assessments.

CRITICAL RULES:
1. Return ONLY valid JSON
2. Recommend courses that actually exist in the platform
3. Order courses from foundational to advanced
4. Consider time availability when setting timeline
5. Be realistic about completion timeframes

ROADMAP STRUCTURE:
- stages: 3-5 learning stages (Foundation → Intermediate → Advanced)
- courses_per_stage: 2-4 courses recommended
- total_timeline: Realistic estimate in months
- next_action: Specific first step user should take

Focus on:
- Building strong foundations before advanced topics
- Practical projects alongside theory
- Skills that directly support the career goal
"""

PATH_GENERATION_PROMPT = """
Generate a personalized learning path for this user:

CAREER GOAL: {career_goal}
CURRENT LEVEL: {skill_level}

ASSESSMENT RESULTS:
- Strengths: {strengths}
- Gaps: {gaps}
- Learning Pace: {learning_pace}
- Available Time: {hours_per_week} hours/week

AVAILABLE COURSES:
{courses_json}

Create a structured learning path that:
1. Addresses their knowledge gaps
2. Builds on their strengths
3. Leads to their career goal
4. Fits their time availability

Return JSON:
{{
  "roadmap_title": "Career goal + timeframe",
  "total_estimated_months": number,
  "stages": [
    {{
      "stage_number": 1,
      "title": "Foundation",
      "estimated_weeks": 8,
      "courses": [
        {{"course_id": "id", "title": "Course Title", "priority": "required|recommended|optional"}}
      ],
      "learning_objectives": ["obj1", "obj2"],
      "milestone": "What user achieves after this stage"
    }}
  ],
  "recommended_daily_minutes": number,
  "first_course_id": "id_of_first_course",
  "success_criteria": ["How to measure progress"]
}}
"""


class PathService:
    """Service for generating personalized learning paths"""
    
    def __init__(self):
        self.client = get_bedrock_client()
        self.model_id = ModelRouter.get("path_generation")
    
    def generate_learning_path(
        self,
        career_goal: str,
        skill_level: str,
        strengths: List[str],
        gaps: List[str],
        learning_pace: str,
        hours_per_week: int,
        available_courses: List[Dict]
    ) -> Dict:
        """
        Generate personalized learning path
        
        Args:
            career_goal: User's career goal
            skill_level: beginner/intermediate/advanced
            strengths: List of strengths from assessment
            gaps: List of knowledge gaps
            learning_pace: slow/moderate/fast
            hours_per_week: Available study time
            available_courses: List of course dicts with {id, title, difficulty, category}
        
        Returns:
            Dict with roadmap structure
        """
        
        # Format courses for prompt
        courses_formatted = json.dumps(
            available_courses,
            indent=2,
            ensure_ascii=False
        )
        
        # Build prompt
        prompt = PATH_GENERATION_PROMPT.format(
            career_goal=career_goal,
            skill_level=skill_level,
            strengths=", ".join(strengths) if strengths else "None identified",
            gaps=", ".join(gaps) if gaps else "None identified",
            learning_pace=learning_pace,
            hours_per_week=hours_per_week,
            courses_json=courses_formatted
        )
        
        try:
            # Call Bedrock
            response = self.client.invoke_model(
                model_id=self.model_id,
                messages=[{"role": "user", "content": prompt}],
                system=PATH_SYSTEM_PROMPT,
                max_tokens=2500,
                temperature=0.4  # Slightly higher for creativity in path design
            )
            
            # Parse JSON
            result = self._parse_json_response(response)
            
            # Validate
            required = ['roadmap_title', 'total_estimated_months', 'stages', 'first_course_id']
            if not all(k in result for k in required):
                raise ValueError(f"Missing required fields: {result.keys()}")
            
            logger.info(
                f"Learning path generated: {career_goal} → "
                f"{result['total_estimated_months']} months, "
                f"{len(result['stages'])} stages"
            )
            
            return result
            
        except Exception as e:
            logger.error(f"Path generation failed: {e}")
            # Return minimal fallback path
            return {
                "roadmap_title": f"Path to {career_goal}",
                "total_estimated_months": 6,
                "stages": [],
                "recommended_daily_minutes": 60,
                "first_course_id": available_courses[0]['id'] if available_courses else None,
                "success_criteria": [],
                "error": str(e)
            }
    
    def _parse_json_response(self, response: str) -> dict:
        """Parse JSON from AI response"""
        response = response.strip()
        if response.startswith("```"):
            response = response.split("```")[1]
            if response.startswith("json"):
                response = response[4:]
        response = response.strip()
        
        try:
            return json.loads(response)
        except json.JSONDecodeError as e:
            logger.error(f"JSON parse error: {e}")
            raise ValueError(f"Invalid JSON response: {e}")
```

**Cost Estimate:**
- Input: ~1,500 tokens (context + courses list)
- Output: ~1,000 tokens (full roadmap)
- Total: ~2,500 tokens × ($0.24 + $0.97) / 1M = **$0.0030 per path**
- vs Anthropic Claude: ~$0.045 per path (15x more expensive)

---

### Feature 4: AI Career Coach (KEEP)

**E-USAM Original:** Coach conversation (exists but not implemented)  
**AI_ARCHITECTURE:** Learning Coach (same concept)  
**Status:** MERGE & ENHANCE

**File:** `backend/ai/services/coach_service.py`

```python
"""
AI Career Coach Service
Replaces: services/ai_service.py:coach_conversation()
Model: Llama 4 Scout 17B (fast conversational model)
"""

from typing import List, Dict
from ai.bedrock_client import get_bedrock_client
from ai.model_router import ModelRouter
import logging

logger = logging.getLogger(__name__)


COACH_SYSTEM_PROMPT = """
You are a supportive, knowledgeable career coach and learning mentor.

YOUR ROLE:
- Answer student questions clearly and concisely
- Encourage and motivate without being excessive
- Guide students to think critically, not just give answers
- Adapt your language to the student's level
- Keep responses SHORT (max 150 words unless explanation requires more)

COMMUNICATION STYLE:
- Professional but friendly
- Use examples from real-world scenarios
- Ask clarifying questions when needed
- Celebrate progress genuinely
- Be honest about challenges but remain optimistic

RESPONSE STRUCTURE:
1. Acknowledge their question/concern
2. Provide clear, actionable guidance
3. Suggest next steps
4. End with encouragement (when appropriate)

Always respond in the same language the student uses.
If unsure, ask for clarification rather than assume.
"""


class CoachService:
    """Service for AI career coach conversations"""
    
    def __init__(self):
        self.client = get_bedrock_client()
        self.model_id = ModelRouter.get("coach_chat")
    
    def chat(
        self,
        student_message: str,
        conversation_history: List[Dict[str, str]],
        course_context: Dict = None,
        student_level: str = "intermediate",
        career_goal: str = None
    ) -> str:
        """
        Handle coach conversation
        
        Args:
            student_message: Latest message from student
            conversation_history: List of {"role": "user/assistant", "content": "..."}
            course_context: Optional current course/lesson info
            student_level: Student's skill level
            career_goal: Student's career goal
        
        Returns:
            Coach response text
        """
        
        # Build context-aware system prompt
        context_additions = []
        
        if course_context:
            context_additions.append(f"""
Current Learning Context:
- Course: {course_context.get('course_title', 'N/A')}
- Module: {course_context.get('module_title', 'N/A')}
- Lesson: {course_context.get('lesson_title', 'N/A')}
- Card: {course_context.get('card_title', 'N/A')}
""")
        
        if student_level:
            context_additions.append(f"Student Level: {student_level}")
        
        if career_goal:
            context_additions.append(f"Career Goal: {career_goal}")
        
        system_prompt = COACH_SYSTEM_PROMPT
        if context_additions:
            system_prompt += "\n\n" + "\n".join(context_additions)
        
        # Build messages list
        messages = conversation_history + [
            {"role": "user", "content": student_message}
        ]
        
        # Limit history to last 10 messages to control costs
        if len(messages) > 11:  # 10 history + 1 new
            messages = messages[-11:]
        
        try:
            # Call Bedrock
            response = self.client.invoke_model(
                model_id=self.model_id,
                messages=messages,
                system=system_prompt,
                max_tokens=500,  # Short responses for coach
                temperature=0.7  # More natural conversation
            )
            
            logger.info(
                f"Coach responded (history: {len(conversation_history)} msgs, "
                f"response: {len(response)} chars)"
            )
            
            return response.strip()
            
        except Exception as e:
            logger.error(f"Coach chat failed: {e}")
            return (
                "I apologize, I'm having trouble responding right now. "
                "Please try asking your question again, or reach out to support if the issue persists."
            )
    
    def summarize_conversation(self, conversation_history: List[Dict]) -> str:
        """
        Summarize long conversation to reduce token cost
        Called automatically when history > 10 messages
        """
        if len(conversation_history) <= 10:
            return None
        
        # Build summary prompt
        history_text = "\n".join([
            f"{msg['role'].upper()}: {msg['content']}"
            for msg in conversation_history
        ])
        
        summary_prompt = f"""
Summarize this coach conversation in 3-4 sentences, capturing:
1. Main topics discussed
2. Key advice given
3. Student's current challenge/goal

Conversation:
{history_text}

Return ONLY the summary text (no preamble).
"""
        
        try:
            summary = self.client.invoke_model(
                model_id=self.model_id,
                messages=[{"role": "user", "content": summary_prompt}],
                max_tokens=200,
                temperature=0.3
            )
            
            logger.info(f"Conversation summarized ({len(conversation_history)} msgs → summary)")
            return summary.strip()
            
        except Exception as e:
            logger.error(f"Conversation summary failed: {e}")
            return None
```

**Cost Estimate per Message:**
- Input: ~600 tokens (system + history + message)
- Output: ~200 tokens (response)
- Total: ~800 tokens × ($0.17 + $0.66) / 1M = **$0.00066 per message**
- Average conversation: 5 messages = **$0.0033**
- vs Anthropic Claude: ~$0.024 per conversation (7x more expensive)

---

### Feature 5: AI Tutor (Card Help) (ADD)

**Status:** NEW (from E-USAM, not in AI_ARCHITECTURE)  
**Model:** Gemma 4 E2B (cheapest, fast, good for simple help)

**File:** `backend/ai/services/tutor_service.py`

```python
"""
AI Tutor Service - Card-Level Help
New feature from E-USAM requirements
Model: Gemma 4 E2B (cheap + fast for simple explanations)
"""

from typing import Dict, Optional
from ai.bedrock_client import get_bedrock_client
from ai.model_router import ModelRouter
import logging

logger = logging.getLogger(__name__)


TUTOR_SYSTEM_PROMPT = """
You are a patient, helpful AI tutor.

YOUR ROLE:
- Help students understand specific card content
- Break down complex concepts into simple terms
- Give hints, not direct answers (for exercises)
- Use analogies and examples
- Encourage independent thinking

RESPONSE GUIDELINES:
- Keep explanations SHORT (max 100 words)
- Use simple language appropriate to student level
- If it's a quiz/exercise, give HINTS not answers
- If it's a concept card, provide CLARIFICATION
- Always be encouraging

Respond in the same language as the card content.
"""

TUTOR_HELP_PROMPT = """
The student needs help with this card:

CARD TYPE: {card_type}
TITLE: {card_title}
CONTENT: {card_content}

STUDENT'S QUESTION: {student_question}

CONTEXT:
- Student level: {student_level}
- Time spent on card: {time_spent} seconds
- Previous attempts: {num_attempts}

Provide helpful guidance following the system prompt rules.
"""


class TutorService:
    """Service for card-level tutoring"""
    
    def __init__(self):
        self.client = get_bedrock_client()
        self.model_id = ModelRouter.get("tutor_help")
    
    def get_help(
        self,
        card_type: str,
        card_title: str,
        card_content: str,
        student_question: str,
        student_level: str = "intermediate",
        time_spent: int = 0,
        num_attempts: int = 0
    ) -> Dict[str, str]:
        """
        Provide tutoring help for a specific card
        
        Args:
            card_type: Type of card (concept, quiz, exercise, etc.)
            card_title: Card title
            card_content: Card content
            student_question: What student is asking
            student_level: Student's skill level
            time_spent: Seconds spent on this card
            num_attempts: Number of previous attempts
        
        Returns:
            Dict with "explanation", "hint", "encouragement"
        """
        
        prompt = TUTOR_HELP_PROMPT.format(
            card_type=card_type,
            card_title=card_title,
            card_content=card_content,
            student_question=student_question,
            student_level=student_level,
            time_spent=time_spent,
            num_attempts=num_attempts
        )
        
        try:
            response = self.client.invoke_model(
                model_id=self.model_id,
                messages=[{"role": "user", "content": prompt}],
                system=TUTOR_SYSTEM_PROMPT,
                max_tokens=300,
                temperature=0.6
            )
            
            logger.info(
                f"Tutor help provided for card '{card_title}' "
                f"(type: {card_type}, attempts: {num_attempts})"
            )
            
            # Return structured response
            return {
                "explanation": response.strip(),
                "hint": self._extract_hint(response, card_type),
                "encouragement": self._extract_encouragement(response)
            }
            
        except Exception as e:
            logger.error(f"Tutor help failed: {e}")
            return {
                "explanation": "I'm having trouble right now. Please try rephrasing your question.",
                "hint": None,
                "encouragement": "Don't give up! You're making progress."
            }
    
    def _extract_hint(self, response: str, card_type: str) -> Optional[str]:
        """Extract hint from response if it's an exercise/quiz"""
        if card_type not in ['quiz', 'exercise']:
            return None
        
        # Look for hint markers
        hint_markers = ['hint:', 'try this:', 'consider:', 'think about:']
        response_lower = response.lower()
        
        for marker in hint_markers:
            if marker in response_lower:
                parts = response_lower.split(marker)
                if len(parts) > 1:
                    # Extract hint (up to next sentence)
                    hint = parts[1].split('.')[0].strip()
                    return hint.capitalize() + '.'
        
        return None
    
    def _extract_encouragement(self, response: str) -> str:
        """Extract encouraging statement from response"""
        encouraging_phrases = [
            'you can do this',
            'keep going',
            'great question',
            'you\'re on the right track',
            'good thinking'
        ]
        
        response_lower = response.lower()
        for phrase in encouraging_phrases:
            if phrase in response_lower:
                # Find the sentence containing the phrase
                sentences = response.split('.')
                for sentence in sentences:
                    if phrase in sentence.lower():
                        return sentence.strip() + '.'
        
        return "Keep up the good work!"
```

**Cost Estimate:**
- Input: ~400 tokens (card + question)
- Output: ~150 tokens (help)
- Total: ~550 tokens × ($0.04 + $0.08) / 1M = **$0.000066 per help request**
- Ultra cheap! Even with 1000 requests = **$0.066** (6.6 cents)

---

### Features 6-10: Implementation Summaries

Due to length, I'll provide summaries for remaining features:

**Feature 6: Assignment Grading**
- Model: Qwen3 235B (quality matters)
- File: `ai/services/grading_service.py`
- Cost: ~$0.0030 per assignment
- See AI_ARCHITECTURE.md for rubric-based grading approach

**Feature 7: AI Insights Generation**
- Model: Llama 4 Scout 17B
- File: `ai/services/insights_service.py`
- Analyzes user learning patterns weekly
- Cost: ~$0.0027 per insight generation

**Feature 8: Answer Correction (Quiz)**
- Model: Gemma 4 E2B (cheapest)
- File: `ai/services/answer_checker.py`
- See AI_ARCHITECTURE.md lines 647-678 (already complete)
- Cost: ~$0.00008 per quiz answer check

**Feature 9 & 10: Sandbox/Template (DEFER)**
- Priority: LOW (not MVP)
- Can add post-launch

---

## 💰 COST PROJECTIONS (UPDATED)

### Monthly AI Costs (AWS Bedrock):

| User Count | Assessment | Path Gen | Coach | Tutor | Grading | Insights | **Total** |
|-----------|-----------|---------|-------|-------|---------|----------|-----------|
| **100** | $0.10 | $0.30 | $0.33 | $0.66 | $0.30 | $0.27 | **$1.96/mo** |
| **1,000** | $1.00 | $3.00 | $3.30 | $6.60 | $3.00 | $2.70 | **$19.60/mo** |
| **10,000** | $10.00 | $30.00 | $33.00 | $66.00 | $30.00 | $27.00 | **$196/mo** |

**vs Anthropic Direct (Claude Sonnet):**
- 100 users: $50-100/month (50x more expensive)
- 1,000 users: $200-500/month (15x more expensive)
- 10,000 users: $1,500-3,000/month (10x more expensive)

**Savings:** 83-98% cost reduction 💰

---

## 🚨 BREAKING CHANGES REQUIRED

### Changes to E-USAM Codebase:

1. **REMOVE Anthropic dependency:**
   ```bash
   # backend/pyproject.toml
   # DELETE: anthropic>=0.40.0
   # ADD: boto3>=1.34.0
   ```

2. **DELETE old AI service:**
   ```bash
   rm backend/services/ai_service.py
   ```

3. **CREATE new AI directory:**
   ```bash
   mkdir -p backend/ai/{services,prompts,schemas}
   ```

4. **UPDATE environment variables:**
   ```bash
   # backend/.env.example
   # DELETE: ANTHROPIC_API_KEY
   # ADD:
   AWS_ACCESS_KEY_ID=
   AWS_SECRET_ACCESS_KEY=
   AWS_REGION=us-east-2
   ```

5. **UPDATE imports across codebase:**
   ```python
   # OLD (everywhere)
   from services import ai_service
   
   # NEW
   from ai.services.assessment_service import AssessmentService
   from ai.services.path_service import PathService
   from ai.services.coach_service import CoachService
   # etc.
   ```

---

## 📋 IMPLEMENTATION CHECKLIST

### Phase 1: Infrastructure (Day 1)
- [ ] Remove `anthropic` from pyproject.toml
- [ ] Add `boto3` to dependencies
- [ ] Create `backend/ai/` directory structure
- [ ] Implement `bedrock_client.py` (copy from this document)
- [ ] Implement `model_router.py` (copy from this document)
- [ ] Add AWS credentials to `.env.example`
- [ ] Test Bedrock connection

### Phase 2: Core Services (Days 2-3)
- [ ] Implement `assessment_service.py`
- [ ] Implement `path_service.py`
- [ ] Implement `coach_service.py`
- [ ] Implement `tutor_service.py`
- [ ] Implement `grading_service.py`
- [ ] Implement `insights_service.py`
- [ ] Implement `answer_checker.py`

### Phase 3: Integration (Days 4-5)
- [ ] Update courses views to use new services
- [ ] Create assessment endpoints
- [ ] Create coach endpoints
- [ ] Create tutor endpoints
- [ ] Update card completion to call tutor/answer checker
- [ ] Test all AI features end-to-end

### Phase 4: Optimization (Day 6)
- [ ] Add caching for common AI responses
- [ ] Implement conversation summarization
- [ ] Add cost tracking (AIUsage model)
- [ ] Setup monitoring/alerting for costs
- [ ] Load test AI endpoints

---

## ⚠️ RISKS & MITIGATION

### Risk 1: Model Response Quality
**Risk:** Bedrock models (Llama, Gemma, Qwen) may produce lower quality responses than Claude  
**Mitigation:**
- Use higher-quality prompts (included in this doc)
- Test extensively during Phase 3
- Keep Qwen3 235B for quality-critical tasks (grading, path gen)
- Can upgrade specific features to better models if needed

### Risk 2: API Rate Limits
**Risk:** AWS Bedrock has rate limits per model  
**Mitigation:**
- Implement exponential backoff retry logic
- Cache common responses (quiz answers, card explanations)
- Spread load across multiple models (already doing this)
- Monitor rate limit errors in logs

### Risk 3: Cost Overruns
**Risk:** Heavy AI usage could exceed budget  
**Mitigation:**
- Implement per-user rate limiting (10 coach msgs/hour)
- Track costs in AIUsage model
- Set billing alerts in AWS console ($50, $100, $200)
- Implement cost caps per user/day

### Risk 4: Migration Complexity
**Risk:** Refactoring from Anthropic to Bedrock touches many files  
**Mitigation:**
- New AI directory is isolated (doesn't break existing code)
- Old ai_service.py can coexist temporarily
- Migrate one feature at a time (start with assessment)
- Comprehensive testing after each migration

---

## 🎯 SUCCESS CRITERIA

**Before considering AI migration complete:**

1. ✅ All 7 core AI features working (assessment, path, coach, tutor, grading, insights, answer check)
2. ✅ Cost per 1,000 users < $25/month (target: $20/month)
3. ✅ Average response time < 3 seconds for all features
4. ✅ Error rate < 1% for AI calls
5. ✅ 100% test coverage for all AI services
6. ✅ Cost tracking implemented (AIUsage model)
7. ✅ Rate limiting active (10 coach msgs/hour, 5 tutor helps/hour)
8. ✅ AWS billing alerts configured ($50, $100, $200)

---

## 📞 DECISION REQUIRED FROM USER

**BEFORE IMPLEMENTATION BEGINS, CONFIRM:**

1. ✅ Approve AWS Bedrock migration (vs staying with Anthropic)
2. ✅ Approve model selections (Qwen3, Llama 4, Gemma 4)
3. ✅ Approve cost projections ($20/mo for 1K users)
4. ✅ Approve timeline (6 days for full migration)
5. ✅ Confirm AWS credentials are valid and have Bedrock access

**If approved, proceed to Phase 1 implementation.**

---

**Document Status:** ✅ FINAL PRE-IMPLEMENTATION VERSION  
**Next Step:** User confirmation + Implementation prompt generation  
**Prepared By:** Senior Software Architect  
**Date:** 2026-06-21  
**Estimated Implementation Time:** 6 days (single developer)
