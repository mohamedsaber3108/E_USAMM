# Course Schema (Pydantic Models)

## Core Models

```python
# backend/app/schemas/course.py
from pydantic import BaseModel, Field
from typing import List, Optional
from enum import Enum

class CardType(str, Enum):
    """Types of learning cards"""
    THEORY = "theory"
    EXAMPLE = "example"
    EXERCISE = "exercise"
    QUIZ = "quiz"

class DifficultyLevel(str, Enum):
    """Difficulty levels for content"""
    BEGINNER = "beginner"
    INTERMEDIATE = "intermediate"
    ADVANCED = "advanced"

class Card(BaseModel):
    """Individual learning card within a lesson"""
    id: str = Field(..., description="Unique card identifier")
    type: CardType = Field(..., description="Type of card")
    title: str = Field(..., description="Card title")
    content: str = Field(..., description="Card content (markdown supported)")
    order: int = Field(..., description="Display order within lesson")
    
    # Quiz-specific fields
    question: Optional[str] = Field(None, description="Question text (for quiz cards)")
    options: Optional[List[str]] = Field(None, description="Answer options (for quiz cards)")
    correct_answer: Optional[str] = Field(None, description="Correct answer (for quiz cards)")
    explanation: Optional[str] = Field(None, description="Answer explanation")

class Lesson(BaseModel):
    """Individual lesson within a module"""
    id: str = Field(..., description="Unique lesson identifier")
    title: str = Field(..., description="Lesson title")
    description: str = Field(..., description="Brief lesson overview")
    cards: List[Card] = Field(..., description="Ordered list of cards")
    duration_minutes: int = Field(..., description="Estimated time to complete")
    order: int = Field(..., description="Display order within module")
    
    # Progress tracking (populated at runtime)
    is_completed: bool = Field(default=False, description="Whether user completed this lesson")
    progress_percentage: float = Field(default=0.0, description="Completion percentage")

class Module(BaseModel):
    """Module containing multiple lessons"""
    id: str = Field(..., description="Unique module identifier")
    title: str = Field(..., description="Module title")
    description: str = Field(..., description="Module overview")
    lessons: List[Lesson] = Field(..., description="Ordered list of lessons")
    order: int = Field(..., description="Display order within course")
    
    # Progress tracking
    is_completed: bool = Field(default=False)
    progress_percentage: float = Field(default=0.0)

class Course(BaseModel):
    """Complete course structure"""
    id: str = Field(..., description="Unique course identifier")
    title: str = Field(..., description="Course title")
    description: str = Field(..., description="Course overview")
    difficulty: DifficultyLevel = Field(..., description="Course difficulty level")
    modules: List[Module] = Field(..., description="Ordered list of modules")
    
    # Metadata
    estimated_hours: float = Field(..., description="Total estimated completion time")
    prerequisites: List[str] = Field(default_factory=list, description="Required prior knowledge")
    learning_outcomes: List[str] = Field(..., description="What students will learn")
    
    # Progress tracking
    is_completed: bool = Field(default=False)
    progress_percentage: float = Field(default=0.0)

class CourseGenerationRequest(BaseModel):
    """Request to generate a new course"""
    topic: str = Field(..., description="Course topic", min_length=3, max_length=200)
    difficulty: DifficultyLevel = Field(..., description="Target difficulty level")
    num_modules: int = Field(3, description="Number of modules to generate", ge=1, le=10)
    lessons_per_module: int = Field(4, description="Lessons per module", ge=1, le=10)
    user_context: Optional[str] = Field(None, description="Additional context about learner")

class CourseGenerationResponse(BaseModel):
    """Response containing generated course"""
    course: Course
    generation_time_seconds: float
    model_used: str
    estimated_cost_usd: float
```

## Validation Rules

1. **Never change this schema** without migrating existing courses
2. All IDs must be UUID format
3. `order` fields must be sequential starting from 1
4. Quiz cards must have `question`, `options`, and `correct_answer`
5. Non-quiz cards must have `title` and `content`
