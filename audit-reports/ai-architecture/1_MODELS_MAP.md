# AI Models Map & Configuration

## AWS Bedrock Credentials Setup

```python
# .env file
AWS_ACCESS_KEY_ID=your_access_key
AWS_SECRET_ACCESS_KEY=your_secret_key
AWS_REGION=us-east-1
```

```python
# backend/app/core/config.py
import os
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    aws_access_key_id: str = os.getenv("AWS_ACCESS_KEY_ID")
    aws_secret_access_key: str = os.getenv("AWS_SECRET_ACCESS_KEY")
    aws_region: str = os.getenv("AWS_REGION", "us-east-1")

settings = Settings()
```

## Models Table

| Task | Model | Model ID | Cost/1M Tokens | Why This Model |
|------|-------|----------|----------------|----------------|
| Course Generation | Claude 3.5 Sonnet | `us.anthropic.claude-3-5-sonnet-20241022-v2:0` | $3 input / $15 output | Best balance of quality + cost for structured output |
| Diagnostic Questions | Claude 3 Haiku | `us.anthropic.claude-3-haiku-20240307-v1:0` | $0.25 input / $1.25 output | Fast, cheap, good enough for question generation |
| Bundle Recommendation | Claude 3.5 Sonnet | `us.anthropic.claude-3-5-sonnet-20241022-v2:0` | $3 input / $15 output | Needs reasoning about user goals |
| Learning Coach | Claude 3 Haiku | `us.anthropic.claude-3-haiku-20240307-v1:0` | $0.25 input / $1.25 output | Real-time chat, cost-sensitive |
| Answer Correction | Claude 3.5 Sonnet | `us.anthropic.claude-3-5-sonnet-20241022-v2:0` | $3 input / $15 output | Needs pedagogical understanding |

## Model Router Implementation

```python
# backend/app/ai/model_router.py
from enum import Enum
import boto3
from typing import Dict, Any

class ModelTask(str, Enum):
    COURSE_GENERATION = "course_generation"
    DIAGNOSTIC_QUESTIONS = "diagnostic_questions"
    BUNDLE_RECOMMENDATION = "bundle_recommendation"
    LEARNING_COACH = "learning_coach"
    ANSWER_CORRECTION = "answer_correction"

class ModelRouter:
    """Routes AI tasks to the appropriate AWS Bedrock model"""
    
    MODEL_MAP = {
        ModelTask.COURSE_GENERATION: "us.anthropic.claude-3-5-sonnet-20241022-v2:0",
        ModelTask.DIAGNOSTIC_QUESTIONS: "us.anthropic.claude-3-haiku-20240307-v1:0",
        ModelTask.BUNDLE_RECOMMENDATION: "us.anthropic.claude-3-5-sonnet-20241022-v2:0",
        ModelTask.LEARNING_COACH: "us.anthropic.claude-3-haiku-20240307-v1:0",
        ModelTask.ANSWER_CORRECTION: "us.anthropic.claude-3-5-sonnet-20241022-v2:0",
    }
    
    def __init__(self, aws_access_key: str, aws_secret_key: str, region: str = "us-east-1"):
        self.bedrock_client = boto3.client(
            service_name="bedrock-runtime",
            region_name=region,
            aws_access_key_id=aws_access_key,
            aws_secret_access_key=aws_secret_key,
        )
    
    def get_model_id(self, task: ModelTask) -> str:
        """Get the appropriate model ID for a task"""
        return self.MODEL_MAP[task]
    
    def invoke(self, task: ModelTask, prompt: str, **kwargs) -> Dict[str, Any]:
        """Invoke a model for a specific task"""
        model_id = self.get_model_id(task)
        
        response = self.bedrock_client.invoke_model(
            modelId=model_id,
            body={
                "anthropic_version": "bedrock-2023-05-31",
                "messages": [{"role": "user", "content": prompt}],
                "max_tokens": kwargs.get("max_tokens", 4096),
                "temperature": kwargs.get("temperature", 1.0),
            }
        )
        
        return response
