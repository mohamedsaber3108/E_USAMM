# File Structure & Development Rules

## File Structure

```
backend/
├── app/
│   ├── ai/
│   │   ├── __init__.py
│   │   ├── model_router.py          # ModelRouter class, ModelTask enum
│   │   └── prompts.py                # All system prompts & templates
│   │
│   ├── services/
│   │   ├── course_generator.py      # CourseGeneratorService
│   │   ├── learning_coach.py        # LearningCoachService
│   │   ├── bundle_recommender.py    # BundleRecommenderService
│   │   └── answer_checker.py        # AnswerCheckerService
│   │
│   ├── schemas/
│   │   └── course.py                 # Course, Module, Lesson, Card models
│   │
│   ├── api/
│   │   └── v1/
│   │       ├── courses.py            # Course generation endpoints
│   │       ├── learning.py           # Learning coach endpoints
│   │       └── bundles.py            # Bundle recommendation endpoints
│   │
│   └── core/
│       └── config.py                 # AWS credentials & settings
│
└── .env                              # AWS_ACCESS_KEY_ID, AWS_SECRET_ACCESS_KEY
```

## Golden Rules

### 1. **Never Change the Schema Without Migration**
The Course schema is the contract between AI and database. Changing it breaks:
- Existing saved courses
- Frontend rendering
- Progress tracking

**If you must change it:**
1. Create a migration script
2. Version the schema (`CourseV2`)
3. Update all services
4. Migrate existing data

### 2. **Always Validate AI Output**
AI can hallucinate or produce invalid JSON. Always:
```python
try:
    course = Course(**ai_response)  # Pydantic validation
    validate_structure(course)       # Business logic validation
except ValidationError as e:
    # Log error, retry, or fallback
```

### 3. **Never Hardcode Model IDs**
Use `ModelRouter` for all AI calls:
```python
# ✓ CORRECT
response = model_router.invoke(ModelTask.COURSE_GENERATION, prompt)

# ✗ WRONG
client.invoke_model(modelId="us.anthropic.claude-3-5-sonnet-...")
```

### 4. **Log All AI Calls**
Track costs and debug issues:
```python
logger.info(f"AI call: {task.value}, tokens_in={tokens_in}, tokens_out={tokens_out}, cost=${cost}")
```

### 5. **Test Prompts in Isolation**
Before deploying:
1. Test prompt in AWS Bedrock console
2. Validate JSON output format
3. Check edge cases (empty topic, special characters, etc.)

## Cost Estimation

| Feature | Model | Tokens/Call | Cost/Call | Calls/User/Month | Total/User/Month |
|---------|-------|-------------|-----------|------------------|------------------|
| Course Generation | Sonnet 3.5 | 15,000 | $0.25 | 2 | $0.50 |
| Learning Coach | Haiku 3 | 2,000 | $0.003 | 50 | $0.15 |
| Answer Checking | Sonnet 3.5 | 1,500 | $0.05 | 20 | $1.00 |
| Bundle Recommendation | Sonnet 3.5 | 3,000 | $0.08 | 1 | $0.08 |
| **TOTAL** | | | | | **$1.73/user/month** |

## How to Add a New Course (Future)

When you want to add a pre-generated course to the platform:

1. **Generate the course JSON**
   ```python
   from app.services.course_generator import CourseGeneratorService
   
   request = CourseGenerationRequest(
       topic="Your Topic",
       difficulty=DifficultyLevel.INTERMEDIATE,
       num_modules=3,
       lessons_per_module=4
   )
   
   course = await generator.generate_course(request)
   ```

2. **Save to database**
   ```python
   # Add to courses table
   db.courses.insert_one(course.dict())
   ```

3. **Validate structure**
   ```bash
   python scripts/validate_course.py --course-id <uuid>
   ```

4. **Add to frontend catalog**
   - Update `frontend/src/data/courses.ts`
   - Add thumbnail image
   - Set visibility and pricing

## Quick Reference

- **AWS Region**: `us-east-1`
- **Primary Model**: Claude 3.5 Sonnet
- **Fast Model**: Claude 3 Haiku
- **Max Tokens**: 16,000 (course gen), 1,024 (coach)
- **Temperature**: 1.0 (creative), 0.5 (evaluation)
