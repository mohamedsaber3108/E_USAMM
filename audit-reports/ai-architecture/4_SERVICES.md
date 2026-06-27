# AI Services Implementation

## 1. Course Generator Service

```python
# backend/app/services/course_generator.py
from app.ai.model_router import ModelRouter, ModelTask
from app.schemas.course import Course, CourseGenerationRequest
import json
import time

class CourseGeneratorService:
    """Generates complete courses using AI"""
    
    def __init__(self, model_router: ModelRouter):
        self.router = model_router
    
    async def generate_course(self, request: CourseGenerationRequest) -> Course:
        """Generate a complete course structure"""
        start_time = time.time()
        
        # Build prompt
        prompt = self._build_prompt(request)
        
        # Invoke Claude 3.5 Sonnet via Bedrock
        response = self.router.invoke(
            task=ModelTask.COURSE_GENERATION,
            prompt=prompt,
            max_tokens=16000,
            temperature=1.0
        )
        
        # Parse JSON response
        course_data = json.loads(response["body"])
        course = Course(**course_data)
        
        # Validate structure
        self._validate_course(course, request)
        
        generation_time = time.time() - start_time
        
        return course, {
            "generation_time": generation_time,
            "model_used": "claude-3-5-sonnet",
            "estimated_cost": self._estimate_cost(response)
        }
    
    def _build_prompt(self, request: CourseGenerationRequest) -> str:
        """Build the course generation prompt"""
        from app.ai.prompts import COURSE_GENERATION_SYSTEM_PROMPT, COURSE_GENERATION_USER_PROMPT
        
        system = COURSE_GENERATION_SYSTEM_PROMPT.format(
            num_modules=request.num_modules,
            lessons_per_module=request.lessons_per_module,
            difficulty=request.difficulty,
            topic=request.topic,
            user_context=request.user_context or ""
        )
        
        user = COURSE_GENERATION_USER_PROMPT.format(
            topic=request.topic,
            difficulty=request.difficulty,
            num_modules=request.num_modules,
            lessons_per_module=request.lessons_per_module,
            user_context=request.user_context or ""
        )
        
        return f"{system}\n\n{user}"
    
    def _validate_course(self, course: Course, request: CourseGenerationRequest):
        """Validate generated course structure"""
        assert len(course.modules) == request.num_modules, "Wrong number of modules"
        
        for module in course.modules:
            assert len(module.lessons) == request.lessons_per_module, f"Wrong lessons in {module.title}"
            
            for lesson in module.lessons:
                assert len(lesson.cards) >= 4, f"Too few cards in {lesson.title}"
                
                # Check at least one quiz card per lesson
                quiz_cards = [c for c in lesson.cards if c.type == "quiz"]
                assert len(quiz_cards) >= 1, f"No quiz in {lesson.title}"
```

## 2. Learning Coach Service

```python
# backend/app/services/learning_coach.py
from app.ai.model_router import ModelRouter, ModelTask

class LearningCoachService:
    """Provides real-time learning support via chat"""
    
    def __init__(self, model_router: ModelRouter):
        self.router = model_router
    
    async def answer_question(
        self,
        question: str,
        course_context: dict,
        lesson_context: dict
    ) -> dict:
        """Answer student question with coaching approach"""
        
        prompt = self._build_coaching_prompt(question, course_context, lesson_context)
        
        # Use Haiku for fast, cost-effective responses
        response = self.router.invoke(
            task=ModelTask.LEARNING_COACH,
            prompt=prompt,
            max_tokens=1024,
            temperature=0.7
        )
        
        return {
            "response": response["body"]["content"],
            "model": "claude-3-haiku"
        }
    
    def _build_coaching_prompt(self, question: str, course_ctx: dict, lesson_ctx: dict) -> str:
        """Build coaching prompt with context"""
        from app.ai.prompts import LEARNING_COACH_SYSTEM_PROMPT, LEARNING_COACH_USER_PROMPT
        
        system = LEARNING_COACH_SYSTEM_PROMPT.format(
            course_title=course_ctx.get("title", ""),
            lesson_title=lesson_ctx.get("title", ""),
            student_question=question
        )
        
        user = LEARNING_COACH_USER_PROMPT.format(
            question=question,
            lesson_context=json.dumps(lesson_ctx, indent=2)
        )
        
        return f"{system}\n\n{user}"
```

## 3. Bundle Recommender Service

```python
# backend/app/services/bundle_recommender.py
from typing import List
from app.schemas.course import Course

class BundleRecommenderService:
    """Recommends personalized course bundles"""
    
    def __init__(self, model_router: ModelRouter):
        self.router = model_router
    
    async def recommend_bundle(
        self,
        user_goals: str,
        current_level: str,
        available_courses: List[Course]
    ) -> dict:
        """Generate personalized course recommendations"""
        
        prompt = self._build_recommendation_prompt(
            user_goals,
            current_level,
            available_courses
        )
        
        response = self.router.invoke(
            task=ModelTask.BUNDLE_RECOMMENDATION,
            prompt=prompt,
            max_tokens=2048,
            temperature=0.8
        )
        
        recommendations = json.loads(response["body"])
        
        return recommendations
    
    def _build_recommendation_prompt(self, goals: str, level: str, courses: List[Course]) -> str:
        """Build bundle recommendation prompt"""
        from app.ai.prompts import BUNDLE_RECOMMENDATION_SYSTEM_PROMPT, BUNDLE_RECOMMENDATION_USER_PROMPT
        
        courses_json = json.dumps([
            {
                "id": c.id,
                "title": c.title,
                "description": c.description,
                "difficulty": c.difficulty,
                "estimated_hours": c.estimated_hours
            }
            for c in courses
        ], indent=2)
        
        system = BUNDLE_RECOMMENDATION_SYSTEM_PROMPT.format(courses_json=courses_json)
        user = BUNDLE_RECOMMENDATION_USER_PROMPT.format(
            user_goals=goals,
            current_level=level,
            user_background=""
        )
        
        return f"{system}\n\n{user}"
```

## 4. Answer Checker Service

```python
# backend/app/services/answer_checker.py

class AnswerCheckerService:
    """Evaluates student answers and provides feedback"""
    
    def __init__(self, model_router: ModelRouter):
        self.router = model_router
    
    async def check_answer(
        self,
        question: str,
        correct_answer: str,
        student_answer: str
    ) -> dict:
        """Check student answer and provide pedagogical feedback"""
        
        prompt = self._build_check_prompt(question, correct_answer, student_answer)
        
        response = self.router.invoke(
            task=ModelTask.ANSWER_CORRECTION,
            prompt=prompt,
            max_tokens=1024,
            temperature=0.5
        )
        
        result = json.loads(response["body"])
        
        return result
    
    def _build_check_prompt(self, question: str, correct: str, student: str) -> str:
        """Build answer checking prompt"""
        from app.ai.prompts import ANSWER_CORRECTION_SYSTEM_PROMPT, ANSWER_CORRECTION_USER_PROMPT
        
        user = ANSWER_CORRECTION_USER_PROMPT.format(
            question=question,
            correct_answer=correct,
            student_answer=student
        )
        
        return f"{ANSWER_CORRECTION_SYSTEM_PROMPT}\n\n{user}"
```
