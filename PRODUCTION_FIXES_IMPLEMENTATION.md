# PRODUCTION FIXES - IMPLEMENTATION GUIDE

**Complete step-by-step instructions to fix all critical and high-priority issues**

---

## CRITICAL FIXES (DO THESE FIRST)

### ✅ FIX #1: Replace SQLite with PostgreSQL

**File:** `m:/E-USAM/backend/config/settings/production.py`

**Current Issue:** Base settings use SQLite

**Steps:**

1. **Install PostgreSQL dependencies:**
```bash
cd m:/E-USAM/backend
uv add psycopg2-binary  # or psycopg[binary]
```

2. **Update production.py database config:**
```python
# Replace or add DATABASES configuration
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": os.getenv("POSTGRES_DB", "eusam_db"),
        "USER": os.getenv("POSTGRES_USER", "eusam_user"),
        "PASSWORD": os.getenv("POSTGRES_PASSWORD", "changeme"),
        "HOST": os.getenv("POSTGRES_HOST", "localhost"),
        "PORT": os.getenv("POSTGRES_PORT", "5432"),
        "CONN_MAX_AGE": 600,
        "OPTIONS": {
            "connect_timeout": 10,
        }
    }
}
```

3. **Add to .env.production:**
```env
POSTGRES_DB=eusam_production
POSTGRES_USER=eusam_user
POSTGRES_PASSWORD=<strong-password>
POSTGRES_HOST=db
POSTGRES_PORT=5432
```

4. **Test connection:**
```bash
python manage.py check --settings=config.settings.production
```

---

### ✅ FIX #2: Secure SECRET_KEY

**File:** `m:/E-USAM/backend/config/settings/base.py`

**Current Issue:** Line 32 has weak default fallback

**Steps:**

1. **Generate strong SECRET_KEY:**
```bash
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

2. **Update base.py (remove default):**
```python
# OLD (line 32):
SECRET_KEY = os.getenv("SECRET_KEY", default="secret_key")

# NEW:
SECRET_KEY = os.getenv("SECRET_KEY")
if not SECRET_KEY:
    raise ValueError("SECRET_KEY environment variable must be set")
```

3. **Update .env:**
```env
SECRET_KEY=<paste-generated-key-here>
```

4. **Update .env.example:**
```env
SECRET_KEY=django-insecure-REPLACE-WITH-REAL-KEY-IN-PRODUCTION
```

---

### ✅ FIX #3: Deploy and Configure Redis

**Issue:** Redis not running, breaks caching, rate limiting, background jobs

**Steps:**

1. **Install Redis:**

**Option A: Docker (Recommended)**
```bash
docker run -d --name redis-eusam -p 6379:6379 redis:7-alpine
```

**Option B: Windows (Memurai)**
```bash
# Download from https://www.memurai.com/
# Or use WSL: wsl --install, then: sudo apt install redis-server
```

**Option C: Linux**
```bash
sudo apt update
sudo apt install redis-server
sudo systemctl start redis
```

2. **Test Redis connection:**
```bash
redis-cli ping
# Should return: PONG
```

3. **Verify Django can connect:**
```bash
cd m:/E-USAM/backend
python manage.py shell
```
```python
from django.core.cache import cache
cache.set('test', 'working', 30)
print(cache.get('test'))  # Should print: working
```

4. **Configure Redis URL in .env:**
```env
REDIS_URL=redis://localhost:6379/0
```

5. **Verify settings in base.py:**
```python
# Should already be configured at lines 398-412
CACHES = {
    'default': {
        'BACKEND': 'django_redis.cache.RedisCache',
        'LOCATION': os.getenv('REDIS_URL', 'redis://127.0.0.1:6379/0'),
        'OPTIONS': {
            'CLIENT_CLASS': 'django_redis.client.DefaultClient',
        }
    }
}

RQ_QUEUES = {
    'default': {
        'URL': os.getenv('REDIS_URL', 'redis://127.0.0.1:6379/0'),
    }
}
```

---

### ✅ FIX #4: Configure Email Service

**Issue:** No email credentials configured

**Choose ONE option:**

#### **Option A: Brevo (Easiest)**

1. **Get Brevo API key:**
   - Sign up at https://www.brevo.com/ (free 300 emails/day)
   - Go to SMTP & API → API Keys
   - Create new API key

2. **Update .env:**
```env
BREVO_API_KEY=xkeysib-your-api-key-here
DEFAULT_FROM_EMAIL=career@usamif.com
```

3. **Test email:**
```bash
python manage.py shell
```
```python
from django.core.mail import send_mail
send_mail(
    'Test Email',
    'Email service is working!',
    'career@usamif.com',
    ['your-test-email@example.com'],
    fail_silently=False,
)
```

#### **Option B: Gmail OAuth2 (More Complex)**

1. **Prerequisites:**
   - Gmail credentials file already exists (user mentioned it's provided)
   - File location: `m:/E-USAM/backend/gmail_credentials.json`

2. **Run OAuth2 flow:**
```bash
cd m:/E-USAM/backend
python manage.py shell
```
```python
from services.email_service import EmailService
service = EmailService()
# Follow browser prompts to authorize
```

3. **Update .env:**
```env
GMAIL_CLIENT_SECRETS_FILE=backend/gmail_credentials.json
GMAIL_SENDER_EMAIL=career@usamif.com
DEFAULT_FROM_EMAIL=career@usamif.com
```

4. **Test:**
```python
from services.email_service import EmailService
service = EmailService()
service.send_email(
    to='test@example.com',
    subject='Test',
    body='Working!'
)
```

#### **Option C: AWS SES**

1. **Install boto3** (already in pyproject.toml)

2. **Update .env:**
```env
AWS_ACCESS_KEY_ID=your-key
AWS_SECRET_ACCESS_KEY=your-secret
AWS_REGION=us-east-1
AWS_SES_REGION=us-east-1
DEFAULT_FROM_EMAIL=career@usamif.com
```

3. **Update production.py:**
```python
EMAIL_BACKEND = 'django_ses.SESBackend'
AWS_SES_REGION_NAME = os.getenv('AWS_SES_REGION', 'us-east-1')
AWS_SES_REGION_ENDPOINT = f"email.{AWS_SES_REGION_NAME}.amazonaws.com"
```

**Recommendation:** Use **Brevo** for fastest setup.

---

### ✅ FIX #5: Configure AWS Bedrock (Optional but Recommended)

**Issue:** Only Anthropic API configured, no AWS Bedrock

**User mentioned they have AWS Bedrock credentials.**

**Steps:**

1. **Update .env:**
```env
# Keep existing
ANTHROPIC_API_KEY=your-anthropic-key

# Add AWS Bedrock
AWS_ACCESS_KEY_ID=your-aws-key
AWS_SECRET_ACCESS_KEY=your-aws-secret
AWS_REGION=us-east-1
AWS_BEDROCK_REGION=us-east-1

# Choose AI provider (anthropic or bedrock)
AI_PROVIDER=bedrock
AI_MODEL=anthropic.claude-3-5-sonnet-20241022-v2:0
```

2. **Update AIService to support Bedrock:**

**File:** `m:/E-USAM/backend/services/ai_service.py`

**Add to __init__ method:**
```python
def __init__(self):
    self.api_key = getattr(settings, 'ANTHROPIC_API_KEY', os.environ.get('ANTHROPIC_API_KEY', ''))
    self.model = getattr(settings, 'AI_MODEL', 'claude-sonnet-4-6')
    self.provider = getattr(settings, 'AI_PROVIDER', 'anthropic')  # NEW
    self._client = None
    self._bedrock_client = None  # NEW
```

**Add new method:**
```python
@property
def bedrock_client(self):
    """Lazy initialization of AWS Bedrock client"""
    if self._bedrock_client is None:
        try:
            import boto3
            self._bedrock_client = boto3.client(
                service_name='bedrock-runtime',
                region_name=os.getenv('AWS_BEDROCK_REGION', 'us-east-1'),
                aws_access_key_id=os.getenv('AWS_ACCESS_KEY_ID'),
                aws_secret_access_key=os.getenv('AWS_SECRET_ACCESS_KEY')
            )
        except Exception as e:
            logger.error(f"Failed to initialize Bedrock client: {e}")
    return self._bedrock_client
```

**Update _call_api method:**
```python
def _call_api(self, prompt: str, max_tokens: int = 1000) -> str:
    """Make API call to Claude (Anthropic or Bedrock)"""
    if self.provider == 'bedrock' and self.bedrock_client:
        return self._call_bedrock(prompt, max_tokens)
    elif self.client:
        return self._call_anthropic(prompt, max_tokens)
    else:
        logger.warning("No AI client available")
        return ""

def _call_anthropic(self, prompt: str, max_tokens: int = 1000) -> str:
    """Call Anthropic API directly"""
    try:
        response = self.client.messages.create(
            model=self.model,
            max_tokens=max_tokens,
            messages=[{"role": "user", "content": prompt}]
        )
        return response.content[0].text
    except Exception as e:
        logger.error(f"Anthropic API call failed: {e}")
        return ""

def _call_bedrock(self, prompt: str, max_tokens: int = 1000) -> str:
    """Call AWS Bedrock"""
    import json
    try:
        body = json.dumps({
            "anthropic_version": "bedrock-2023-05-31",
            "max_tokens": max_tokens,
            "messages": [{"role": "user", "content": prompt}]
        })
        
        response = self.bedrock_client.invoke_model(
            modelId=self.model,
            body=body
        )
        
        response_body = json.loads(response.get('body').read())
        return response_body.get('content', [{}])[0].get('text', '')
    except Exception as e:
        logger.error(f"Bedrock API call failed: {e}")
        return ""
```

3. **Add to config/settings/base.py:**
```python
# AI Configuration
AI_PROVIDER = os.getenv('AI_PROVIDER', 'anthropic')  # anthropic or bedrock
AI_MODEL = os.getenv('AI_MODEL', 'claude-sonnet-4-6')
ANTHROPIC_API_KEY = os.getenv('ANTHROPIC_API_KEY', '')
AWS_BEDROCK_REGION = os.getenv('AWS_BEDROCK_REGION', 'us-east-1')
```

4. **Test:**
```bash
python manage.py shell
```
```python
from services.ai_service import get_ai_service
service = get_ai_service()
result = service.analyze_assessment([
    {'question_id': 1, 'answer': 'A', 'correct': True, 'difficulty': 'easy'}
])
print(result)
```

---

### ✅ FIX #6: Create docker-compose.yml

**Issue:** No docker-compose for multi-container deployment

**File:** `m:/E-USAM/docker-compose.yml`

**Create:**
```yaml
version: '3.9'

services:
  # PostgreSQL Database
  db:
    image: postgres:15-alpine
    container_name: eusam-db
    environment:
      POSTGRES_DB: ${POSTGRES_DB:-eusam_db}
      POSTGRES_USER: ${POSTGRES_USER:-eusam_user}
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD:-changeme}
      PGDATA: /var/lib/postgresql/data/pgdata
    volumes:
      - postgres_data:/var/lib/postgresql/data
    ports:
      - "5432:5432"
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U eusam_user"]
      interval: 10s
      timeout: 5s
      retries: 5
    networks:
      - eusam-network

  # Redis Cache
  redis:
    image: redis:7-alpine
    container_name: eusam-redis
    command: redis-server --appendonly yes
    volumes:
      - redis_data:/data
    ports:
      - "6379:6379"
    healthcheck:
      test: ["CMD", "redis-cli", "ping"]
      interval: 10s
      timeout: 3s
      retries: 5
    networks:
      - eusam-network

  # Django Backend
  backend:
    build:
      context: ./backend
      dockerfile: Dockerfile
    container_name: eusam-backend
    command: >
      sh -c "python manage.py migrate &&
             python manage.py collectstatic --noinput &&
             python manage.py loaddata fixtures/*.json || true &&
             gunicorn config.wsgi:application --bind 0.0.0.0:8000 --workers 3 --timeout 120"
    volumes:
      - ./backend:/app
      - static_volume:/app/staticfiles
      - media_volume:/app/media
    ports:
      - "8000:8000"
    environment:
      - DJANGO_SETTINGS_MODULE=config.settings.production
      - SECRET_KEY=${SECRET_KEY}
      - DEBUG=False
      - POSTGRES_DB=${POSTGRES_DB:-eusam_db}
      - POSTGRES_USER=${POSTGRES_USER:-eusam_user}
      - POSTGRES_PASSWORD=${POSTGRES_PASSWORD:-changeme}
      - POSTGRES_HOST=db
      - POSTGRES_PORT=5432
      - REDIS_URL=redis://redis:6379/0
      - ANTHROPIC_API_KEY=${ANTHROPIC_API_KEY}
      - AWS_ACCESS_KEY_ID=${AWS_ACCESS_KEY_ID}
      - AWS_SECRET_ACCESS_KEY=${AWS_SECRET_ACCESS_KEY}
      - AWS_REGION=${AWS_REGION:-us-east-1}
      - BREVO_API_KEY=${BREVO_API_KEY}
      - DEFAULT_FROM_EMAIL=${DEFAULT_FROM_EMAIL:-career@usamif.com}
      - FRONTEND_URL=${FRONTEND_URL:-http://localhost:3000}
    depends_on:
      db:
        condition: service_healthy
      redis:
        condition: service_healthy
    networks:
      - eusam-network

  # RQ Worker (Background Jobs)
  rq-worker:
    build:
      context: ./backend
      dockerfile: Dockerfile
    container_name: eusam-rq-worker
    command: python manage.py rqworker default
    volumes:
      - ./backend:/app
      - media_volume:/app/media
    environment:
      - DJANGO_SETTINGS_MODULE=config.settings.production
      - SECRET_KEY=${SECRET_KEY}
      - POSTGRES_DB=${POSTGRES_DB:-eusam_db}
      - POSTGRES_USER=${POSTGRES_USER:-eusam_user}
      - POSTGRES_PASSWORD=${POSTGRES_PASSWORD:-changeme}
      - POSTGRES_HOST=db
      - REDIS_URL=redis://redis:6379/0
      - ANTHROPIC_API_KEY=${ANTHROPIC_API_KEY}
      - AWS_ACCESS_KEY_ID=${AWS_ACCESS_KEY_ID}
      - AWS_SECRET_ACCESS_KEY=${AWS_SECRET_ACCESS_KEY}
    depends_on:
      - backend
      - redis
    networks:
      - eusam-network

  # Next.js Frontend
  frontend:
    build:
      context: ./frontend
      dockerfile: Dockerfile
    container_name: eusam-frontend
    ports:
      - "3000:3000"
    environment:
      - NEXT_PUBLIC_API_URL=http://backend:8000/api/v1
      - NODE_ENV=production
    depends_on:
      - backend
    networks:
      - eusam-network

  # Nginx Reverse Proxy
  nginx:
    image: nginx:alpine
    container_name: eusam-nginx
    volumes:
      - ./nginx.conf:/etc/nginx/nginx.conf:ro
      - static_volume:/var/www/static
      - media_volume:/var/www/media
    ports:
      - "80:80"
      - "443:443"
    depends_on:
      - backend
      - frontend
    networks:
      - eusam-network

volumes:
  postgres_data:
  redis_data:
  static_volume:
  media_volume:

networks:
  eusam-network:
    driver: bridge
```

**Also create .env file:**
```env
# Database
POSTGRES_DB=eusam_production
POSTGRES_USER=eusam_user
POSTGRES_PASSWORD=change-this-strong-password

# Django
SECRET_KEY=generate-with-django-command
DEBUG=False
DJANGO_SETTINGS_MODULE=config.settings.production

# Redis
REDIS_URL=redis://redis:6379/0

# AI
ANTHROPIC_API_KEY=your-key
AI_PROVIDER=anthropic
AI_MODEL=claude-sonnet-4-6

# AWS (Optional)
AWS_ACCESS_KEY_ID=your-key
AWS_SECRET_ACCESS_KEY=your-secret
AWS_REGION=us-east-1

# Email
BREVO_API_KEY=your-key
DEFAULT_FROM_EMAIL=career@usamif.com

# Frontend
FRONTEND_URL=http://localhost:3000
```

**Test:**
```bash
cd m:/E-USAM
docker-compose up -d
docker-compose logs -f backend
```

---

### ✅ FIX #7: Fix or Remove Translation System

**Issue:** `modeltranslation` installed but not configured

**Option A: Remove (Quickest)**

1. **Remove from INSTALLED_APPS:**

**File:** `m:/E-USAM/backend/config/settings/base.py`

```python
INSTALLED_APPS = [
    # core apps
    # "modeltranslation",  # REMOVE THIS LINE
    "unfold",
    ...
]
```

2. **Keep `*_ar` fields** (already in models, fixtures work)

3. **Test:**
```bash
python manage.py check
# Should have no modeltranslation warnings
```

**Option B: Implement (Proper Bilingual Support)**

1. **Create translation.py for each app:**

**File:** `m:/E-USAM/backend/api/courses/translation.py`
```python
from modeltranslation.translator import translator, TranslationOptions
from .models import Domain, CourseCategory, Course

class DomainTranslationOptions(TranslationOptions):
    fields = ('name', 'description')

class CourseCategoryTranslationOptions(TranslationOptions):
    fields = ('name', 'description')

class CourseTranslationOptions(TranslationOptions):
    fields = ('title', 'description', 'what_you_will_learn')

translator.register(Domain, DomainTranslationOptions)
translator.register(CourseCategory, CourseCategoryTranslationOptions)
translator.register(Course, CourseTranslationOptions)
```

2. **Create for all apps** (careers, gamification, etc.)

3. **Run update_translation_fields:**
```bash
python manage.py sync_translation_fields --noinput
```

4. **Add language switcher to base.py:**
```python
LANGUAGES = [
    ('en', 'English'),
    ('ar', 'Arabic'),
]

LANGUAGE_CODE = 'en'

MODELTRANSLATION_DEFAULT_LANGUAGE = 'en'
MODELTRANSLATION_LANGUAGES = ('en', 'ar')
MODELTRANSLATION_FALLBACK_LANGUAGES = ('en',)
```

**Recommendation:** **Option A (Remove)** for fastest deployment. Add proper translation post-MVP.

---

## HIGH PRIORITY FIXES

### ✅ FIX #8: Complete Frontend API Client

**File:** `m:/E-USAM/frontend/src/api/index.ts`

**Add missing endpoints:**

```typescript
// Analytics API (MISSING)
export interface UserActivity {
  id: number;
  activity_type: string;
  metadata: Record<string, any>;
  created_at: string;
}

export interface LearningStats {
  total_minutes: number;
  current_streak: number;
  longest_streak: number;
  total_xp: number;
  level: number;
  courses_completed: number;
  courses_in_progress: number;
}

const analyticsApi = {
  async getMyActivity(): Promise<UserActivity[]> {
    const response = await fetch(`${API_URL}/analytics/my-activity/`, {
      headers: { Authorization: `Bearer ${getToken()}` },
    });
    return response.json();
  },

  async getMyStats(): Promise<LearningStats> {
    const response = await fetch(`${API_URL}/analytics/my-stats/`, {
      headers: { Authorization: `Bearer ${getToken()}` },
    });
    return response.json();
  },
};

// AI Coach - Complete Endpoints
const aiCoachApi = {
  // Existing
  async sendMessage(message: string, history: ChatMessage[], context?: any) {
    const response = await fetch(`${API_URL}/ai-coach/chat/`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        Authorization: `Bearer ${getToken()}`,
      },
      body: JSON.stringify({ message, history, context }),
    });
    return response.json();
  },

  // NEW: Assessment Analysis
  async analyzeAssessment(answers: any[]): Promise<AssessmentAnalysis> {
    const response = await fetch(`${API_URL}/ai-coach/analyze-assessment/`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        Authorization: `Bearer ${getToken()}`,
      },
      body: JSON.stringify({ answers }),
    });
    return response.json();
  },

  // NEW: Path Recommendation
  async getPathRecommendation(profile: any, careerGoal: string, skillLevel: string) {
    const response = await fetch(`${API_URL}/ai-coach/path-recommendation/`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        Authorization: `Bearer ${getToken()}`,
      },
      body: JSON.stringify({ profile, career_goal: careerGoal, skill_level: skillLevel }),
    });
    return response.json();
  },

  // NEW: Tutor Help
  async getTutorHelp(question: string, cardContent: string) {
    const response = await fetch(`${API_URL}/ai-coach/tutor-help/`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        Authorization: `Bearer ${getToken()}`,
      },
      body: JSON.stringify({ question, card_content: cardContent }),
    });
    return response.json();
  },

  // NEW: Evaluate Submission
  async evaluateSubmission(instructions: string, submission: string, rubric: any) {
    const response = await fetch(`${API_URL}/ai-coach/evaluate-submission/`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        Authorization: `Bearer ${getToken()}`,
      },
      body: JSON.stringify({ instructions, submission, rubric }),
    });
    return response.json();
  },
};

// Badge Progress (MISSING)
const badgeProgressApi = {
  async getBadgeProgress(badgeId: number) {
    const response = await fetch(`${API_URL}/gamification/badges/${badgeId}/progress/`, {
      headers: { Authorization: `Bearer ${getToken()}` },
    });
    return response.json();
  },
};

// Export all
export { analyticsApi, aiCoachApi, badgeProgressApi };
```

---

### ✅ FIX #9: Add Admin Configuration Models

**Create singleton models for system configuration**

**File:** `m:/E-USAM/backend/api/core/models.py`

**Add:**
```python
from solo.models import SingletonModel

class AIConfiguration(SingletonModel):
    """Singleton model for AI configuration"""
    
    PROVIDER_CHOICES = [
        ('anthropic', 'Anthropic API'),
        ('bedrock', 'AWS Bedrock'),
    ]
    
    provider = models.CharField(
        max_length=20,
        choices=PROVIDER_CHOICES,
        default='anthropic',
        help_text='AI provider to use'
    )
    
    anthropic_api_key = models.CharField(
        max_length=255,
        blank=True,
        help_text='Anthropic API key'
    )
    
    aws_access_key_id = models.CharField(
        max_length=255,
        blank=True,
        help_text='AWS Access Key ID'
    )
    
    aws_secret_access_key = models.CharField(
        max_length=255,
        blank=True,
        help_text='AWS Secret Access Key'
    )
    
    aws_region = models.CharField(
        max_length=50,
        default='us-east-1',
        help_text='AWS Region'
    )
    
    model_name = models.CharField(
        max_length=255,
        default='claude-sonnet-4-6',
        help_text='Model identifier'
    )
    
    max_tokens = models.IntegerField(
        default=1000,
        help_text='Maximum tokens per API call'
    )
    
    temperature = models.FloatField(
        default=0.7,
        help_text='Model temperature (0.0-1.0)'
    )
    
    is_enabled = models.BooleanField(
        default=True,
        help_text='Enable AI features'
    )
    
    class Meta:
        verbose_name = 'AI Configuration'

    def __str__(self):
        return f"AI Config ({self.provider})"


class RateLimitConfiguration(SingletonModel):
    """Singleton model for rate limit configuration"""
    
    auth_login_limit = models.IntegerField(
        default=10,
        help_text='Login attempts per 5 minutes'
    )
    
    auth_register_limit = models.IntegerField(
        default=5,
        help_text='Registration attempts per hour'
    )
    
    ai_coach_limit = models.IntegerField(
        default=50,
        help_text='AI coach requests per hour'
    )
    
    api_general_limit = models.IntegerField(
        default=300,
        help_text='General API requests per hour'
    )
    
    is_enabled = models.BooleanField(
        default=True,
        help_text='Enable rate limiting'
    )
    
    class Meta:
        verbose_name = 'Rate Limit Configuration'

    def __str__(self):
        return "Rate Limit Config"


class EmailConfiguration(SingletonModel):
    """Singleton model for email configuration"""
    
    PROVIDER_CHOICES = [
        ('brevo', 'Brevo (Sendinblue)'),
        ('gmail', 'Gmail OAuth2'),
        ('ses', 'AWS SES'),
    ]
    
    provider = models.CharField(
        max_length=20,
        choices=PROVIDER_CHOICES,
        default='brevo'
    )
    
    brevo_api_key = models.CharField(
        max_length=255,
        blank=True
    )
    
    from_email = models.EmailField(
        default='career@usamif.com'
    )
    
    from_name = models.CharField(
        max_length=100,
        default='E-USAM'
    )
    
    is_enabled = models.BooleanField(
        default=True,
        help_text='Enable email sending'
    )
    
    test_mode = models.BooleanField(
        default=False,
        help_text='Log emails instead of sending'
    )
    
    class Meta:
        verbose_name = 'Email Configuration'

    def __str__(self):
        return f"Email Config ({self.provider})"
```

**File:** `m:/E-USAM/backend/api/core/admin.py`

**Add:**
```python
from solo.admin import SingletonModelAdmin
from .models import AIConfiguration, RateLimitConfiguration, EmailConfiguration

@admin.register(AIConfiguration)
class AIConfigurationAdmin(SingletonModelAdmin):
    fieldsets = (
        ('Provider', {
            'fields': ('provider', 'is_enabled')
        }),
        ('Anthropic', {
            'fields': ('anthropic_api_key',),
            'classes': ('collapse',)
        }),
        ('AWS Bedrock', {
            'fields': ('aws_access_key_id', 'aws_secret_access_key', 'aws_region'),
            'classes': ('collapse',)
        }),
        ('Model Settings', {
            'fields': ('model_name', 'max_tokens', 'temperature')
        }),
    )

@admin.register(RateLimitConfiguration)
class RateLimitConfigurationAdmin(SingletonModelAdmin):
    fieldsets = (
        (None, {
            'fields': ('is_enabled',)
        }),
        ('Limits', {
            'fields': ('auth_login_limit', 'auth_register_limit', 'ai_coach_limit', 'api_general_limit')
        }),
    )

@admin.register(EmailConfiguration)
class EmailConfigurationAdmin(SingletonModelAdmin):
    fieldsets = (
        (None, {
            'fields': ('provider', 'is_enabled', 'test_mode')
        }),
        ('Settings', {
            'fields': ('from_email', 'from_name')
        }),
        ('Brevo', {
            'fields': ('brevo_api_key',),
            'classes': ('collapse',)
        }),
    )
```

**Run migrations:**
```bash
python manage.py makemigrations
python manage.py migrate
```

---

### ✅ FIX #10: Certificate Generation

**Option A: Remove Field (Quickest)**

**File:** `m:/E-USAM/backend/api/courses/models.py`

Find `has_certificates` field and remove or comment out:
```python
# has_certificates = models.BooleanField(default=False)  # REMOVED - not implemented
```

**Option B: Implement (Complete Feature)**

1. **Create Certificate model:**

**File:** `m:/E-USAM/backend/api/courses/models.py`

```python
class Certificate(models.Model):
    """Course completion certificate"""
    user = models.ForeignKey(
        'users.User',
        on_delete=models.CASCADE,
        related_name='certificates'
    )
    course = models.ForeignKey(
        'Course',
        on_delete=models.CASCADE,
        related_name='certificates'
    )
    certificate_id = models.CharField(
        max_length=100,
        unique=True,
        editable=False
    )
    issued_date = models.DateTimeField(auto_now_add=True)
    pdf_file = models.FileField(
        upload_to='certificates/',
        blank=True,
        null=True
    )
    
    class Meta:
        unique_together = [['user', 'course']]
        ordering = ['-issued_date']
    
    def __str__(self):
        return f"Certificate {self.certificate_id}"
    
    def save(self, *args, **kwargs):
        if not self.certificate_id:
            self.certificate_id = f"EUSAM-{self.course.id}-{self.user.id}-{timezone.now().strftime('%Y%m%d')}"
        super().save(*args, **kwargs)
```

2. **Create certificate generation service:**

**File:** `m:/E-USAM/backend/services/certificate_service.py`

```python
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter
from django.core.files.base import ContentFile
import io

def generate_certificate_pdf(certificate):
    """Generate certificate PDF"""
    buffer = io.BytesIO()
    p = canvas.Canvas(buffer, pagesize=letter)
    
    # Draw certificate
    p.setFont("Helvetica-Bold", 36)
    p.drawCentredString(300, 650, "Certificate of Completion")
    
    p.setFont("Helvetica", 24)
    p.drawCentredString(300, 550, f"{certificate.user.get_full_name()}")
    
    p.setFont("Helvetica", 18)
    p.drawCentredString(300, 450, "Has successfully completed")
    
    p.setFont("Helvetica-Bold", 20)
    p.drawCentredString(300, 400, f"{certificate.course.title}")
    
    p.setFont("Helvetica", 14)
    p.drawCentredString(300, 300, f"Certificate ID: {certificate.certificate_id}")
    p.drawCentredString(300, 250, f"Issued: {certificate.issued_date.strftime('%B %d, %Y')}")
    
    p.showPage()
    p.save()
    
    pdf = buffer.getvalue()
    buffer.close()
    return pdf
```

3. **Trigger on course completion:**

**File:** `m:/E-USAM/backend/api/courses/views.py`

In `complete_card` action:
```python
# After marking enrollment as completed
if enrollment.is_completed and course.has_certificates:
    from services.certificate_service import generate_certificate_pdf
    from api.courses.models import Certificate
    
    # Check if certificate already exists
    cert, created = Certificate.objects.get_or_create(
        user=request.user,
        course=course
    )
    
    if created:
        # Generate PDF
        pdf_content = generate_certificate_pdf(cert)
        cert.pdf_file.save(
            f'certificate_{cert.certificate_id}.pdf',
            ContentFile(pdf_content),
            save=True
        )
        
        # Send notification
        notification_service.send_certificate_earned(
            user=request.user,
            certificate=cert
        )
```

---

### ✅ FIX #11: Split CORS Configuration

**File:** `m:/E-USAM/backend/config/settings/dev.py`

**Add:**
```python
# Development CORS (allow all localhost)
CORS_ALLOWED_ORIGINS = [
    "http://localhost:3000",
    "http://localhost:5173",
    "http://localhost:8080",
    "http://127.0.0.1:3000",
    "http://127.0.0.1:5173",
    "http://127.0.0.1:8080",
]

CORS_ALLOW_ALL_ORIGINS = False
```

**File:** `m:/E-USAM/backend/config/settings/production.py`

**Add:**
```python
# Production CORS (strict)
CORS_ALLOWED_ORIGINS = [
    "https://eusam.com",
    "https://www.eusam.com",
    "https://app.eusam.com",
]

CORS_ALLOW_ALL_ORIGINS = False
CORS_ALLOW_CREDENTIALS = True
```

**File:** `m:/E-USAM/backend/config/settings/base.py`

**Remove CORS config** (move to dev.py and production.py):
```python
# REMOVE lines 429-436
# CORS_ALLOWED_ORIGINS = [...]
```

---

## TESTING ALL FIXES

### 1. Database Connection Test
```bash
cd m:/E-USAM/backend
python manage.py check --settings=config.settings.production
python manage.py migrate --settings=config.settings.production
```

### 2. Redis Test
```bash
redis-cli ping
python manage.py shell
```
```python
from django.core.cache import cache
cache.set('test', 'working', 30)
assert cache.get('test') == 'working'
print("✅ Redis working")
```

### 3. Email Test
```bash
python manage.py shell
```
```python
from django.core.mail import send_mail
send_mail(
    'Test',
    'Testing email',
    'career@usamif.com',
    ['your-email@example.com'],
    fail_silently=False
)
print("✅ Check your email")
```

### 4. AI Service Test
```python
from services.ai_service import get_ai_service
service = get_ai_service()
result = service.analyze_assessment([
    {'question_id': 1, 'answer': 'A', 'correct': True, 'difficulty': 'easy'}
])
print(result)
print("✅ AI service working")
```

### 5. Docker Compose Test
```bash
cd m:/E-USAM
docker-compose up -d
docker-compose ps
# All services should be "Up"
docker-compose logs backend | tail -50
```

### 6. Full Integration Test
```bash
# Start all services
docker-compose up -d

# Check health
curl http://localhost:8000/api/v1/health/
curl http://localhost:3000/

# Check admin
open http://localhost:8000/admin/
```

---

## SUMMARY CHECKLIST

After completing all fixes:

- [ ] ✅ PostgreSQL configured and migrations applied
- [ ] ✅ SECRET_KEY secure with no default fallback
- [ ] ✅ Redis running and connected
- [ ] ✅ Email service configured (Brevo/Gmail/SES)
- [ ] ✅ AWS Bedrock configured (optional)
- [ ] ✅ docker-compose.yml created and tested
- [ ] ✅ Translation system removed OR implemented
- [ ] ✅ Frontend API client completed
- [ ] ✅ Admin config models added
- [ ] ✅ Certificate generation implemented OR field removed
- [ ] ✅ CORS split to dev/prod
- [ ] ✅ All tests passing

**Estimated Time:** 
- Critical fixes: 3-5 days
- High priority: 2-3 days
- **Total: 5-8 days to production-ready**

---

## NEXT STEPS AFTER FIXES

1. **Load Testing** - Test with 100+ concurrent users
2. **Security Audit** - Run `python manage.py check --deploy`
3. **Monitoring** - Add Sentry, APM
4. **Backups** - Automated database backups
5. **Documentation** - Update deployment docs
6. **Staging Environment** - Test before production
7. **Launch!** 🚀
