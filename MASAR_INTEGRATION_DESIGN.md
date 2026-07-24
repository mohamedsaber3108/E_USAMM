# 🤖 MASAR INTEGRATION DESIGN

## Overview

This document outlines the design for Phase 4.2: Masar AI Simulation Recommendations.

---

## 🎯 OBJECTIVES

1. **Simulation Recommendations** - Masar can recommend simulations based on user goals
2. **Context-Aware Suggestions** - Recommendations based on user's current course, progress, and learning goals
3. **Conversation Integration** - Natural language simulation recommendations in Masar chat
4. **Actionable CTAs** - Direct "Start Simulation" buttons from Masar responses

---

## 🏗️ ARCHITECTURE

### Current State

```
User → Masar Chat → AI Response
                    ↓
              Course Recommendations
```

### Target State

```
User → Masar Chat → AI Response
                    ↓
              Course + Simulation Recommendations
                    ↓
              Direct "Start Simulation" CTA
```

---

## 🧠 RECOMMENDATION ALGORITHM

### Pseudo-Code

```python
def recommend_simulations(user_goal: str, user_level: str, context: dict) -> list:
    """
    Recommend simulations based on user's learning goal and level.
    
    Args:
        user_goal: User's expressed learning goal (e.g., "learn performance marketing")
        user_level: User's current skill level (beginner/intermediate/advanced)
        context: Additional context (current course, progress, etc.)
    
    Returns:
        List of recommended SimulationTemplate objects
    """
    from api.simulations.models import SimulationTemplate
    from api.courses.models import Course, Domain
    
    # Step 1: Parse user goal to extract domain/skill
    domain_name, skill = parse_learning_goal(user_goal)
    
    # Step 2: Map user level to difficulty
    difficulty = map_level_to_difficulty(user_level)
    
    # Step 3: Find matching domain
    domain = Domain.objects.filter(
        name__iexact=domain_name
    ).first() if domain_name else None
    
    # Step 4: Query simulations
    if domain:
        # Domain-specific search
        simulations = SimulationTemplate.objects.filter(
            domain=domain,
            difficulty=difficulty,
            is_active=True
        )
    else:
        # General search - look for keywords in title/description
        simulations = SimulationTemplate.objects.filter(
            difficulty=difficulty,
            is_active=True
        ).filter(
            models.Q(title__icontains=skill) |
            models.Q(description__icontains=skill)
        )
    
    # Step 5: Rank by relevance
    simulations = rank_by_relevance(
        simulations=simulations,
        skill=skill,
        user_level=user_level,
        context=context
    )
    
    # Step 6: Return top 3 recommendations
    return simulations[:3]


def parse_learning_goal(user_goal: str) -> tuple:
    """
    Extract domain and skill from user's learning goal.
    
    Returns:
        Tuple of (domain_name, skill)
    """
    # Domain keywords mapping
    domain_keywords = {
        'marketing': ['marketing', 'ads', 'social media', 'branding'],
        'programming': ['programming', 'coding', 'python', 'javascript', 'web'],
        'data': ['data', 'analytics', 'excel', 'sql', 'visualization'],
        'business': ['business', 'strategy', 'management', 'finance'],
        'cybersecurity': ['security', 'hacking', 'network', 'penetration'],
        'soft skills': ['communication', 'leadership', 'time management'],
    }
    
    # Check for domain match
    for domain, keywords in domain_keywords.items():
        for keyword in keywords:
            if keyword in user_goal.lower():
                return domain, extract_skill(user_goal, keywords)
    
    # Default to general
    return None, user_goal


def extract_skill(user_goal: str, domain_keywords: list) -> str:
    """Extract specific skill from user goal."""
    # Remove domain keywords to get specific skill
    skill = user_goal
    for keyword in domain_keywords:
        skill = skill.replace(keyword, '')
    return skill.strip()


def map_level_to_difficulty(user_level: str) -> str:
    """Map user level to simulation difficulty."""
    level_mapping = {
        'beginner': 'beginner',
        'intermediate': 'intermediate',
        'advanced': 'advanced',
        'novice': 'beginner',
        'expert': 'advanced',
    }
    return level_mapping.get(user_level.lower(), 'intermediate')


def rank_by_relevance(simulations, skill: str, user_level: str, context: dict) -> list:
    """
    Rank simulations by relevance to user's goal.
    
    Ranking factors:
    1. Keyword match in title/description
    2. User's past completions (boost similar simulations)
    3. Domain specialization match
    4. Experience type relevance
    """
    from django.db.models import Q, F
    
    ranked = []
    
    for sim in simulations:
        score = 0
        
        # Keyword match (0-30 points)
        if skill:
            title_score = len([w for w in skill.split() if w in sim.title.lower()])
            desc_score = len([w for w in skill.split() if w in sim.description.lower()])
            score += min(30, (title_score * 15) + (desc_score * 10))
        
        # Domain match (0-20 points)
        if context.get('domain') and sim.domain_id == context['domain']:
            score += 20
        
        # Specialization match (0-20 points)
        if context.get('specialization') and sim.specialization_id == context['specialization']:
            score += 20
        
        # Past completions boost (0-30 points)
        completed_sim_ids = context.get('completed_simulations', [])
        if sim.id in completed_sim_ids:
            score += 30  # User already completed this simulation
        
        # Difficulty match (0-10 points)
        if sim.difficulty == user_level:
            score += 10
        
        ranked.append((sim, score))
    
    # Sort by score descending
    ranked.sort(key=lambda x: x[1], reverse=True)
    
    return [sim for sim, score in ranked[:3]]
```

---

## 💬 CONVERSATION FLOWS

### Flow 1: Learning Goal Expression

```
User: "I want to learn performance marketing"

Masar: "Great! I can help you with that. I recommend starting with these courses:
       
       📚 Recommended Courses:
       - [Facebook Ads Mastery]
       - [Google Ads Certification]
       
       You can also practice immediately with these simulations:
       🎮 Facebook Ads Campaign Setup (Beginner, 20min)
       🎮 Google Ads Campaign Setup (Beginner, 25min)
       
       Would you like to try a simulation now or start with a course?"
```

**AI Prompt Extension:**

```python
def get_recommendation_prompt(user_goal: str, courses: list, simulations: list) -> str:
    """Generate prompt for AI to include recommendations."""
    
    course_list = "\n".join([
        f"- {c['title']} ({c['difficulty']})"
        for c in courses[:3]
    ])
    
    sim_list = "\n".join([
        f"- {s['title']} ({s['difficulty']}, {s['estimated_minutes']}min)"
        for s in simulations[:3]
    ])
    
    return f"""
Based on the user's goal: "{user_goal}"

Recommended Courses:
{course_list}

Recommended Simulations:
{sim_list}

When responding:
1. Mention 1-2 courses that match the user's goal
2. Mention 1-2 simulations that allow practice
3. Ask if the user wants to try a simulation or start with a course
4. Keep response concise and encouraging
5. Use emojis for visual appeal (📚 for courses, 🎮 for simulations)
"""
```

### Flow 2: Practice Request

```
User: "How do I get better at debugging?"

Masar: "Let me recommend some practice:
       
       🔧 Debug Challenges:
       - API Authentication Flow (Intermediate)
       - Memory Leak Investigation (Advanced)
       
       These simulations will give you hands-on debugging experience.
       Try one and I'll be here to help if you get stuck!"
```

### Flow 3: Course Completion Follow-up

```
User: [Completed "Python for Beginners" course]

Masar: "🎉 Congratulations on completing Python for Beginners!
       
       Ready to apply your skills? Try these practice simulations:
       🎮 Python Debug Challenge (Beginner)
       🎮 Python Project Simulation (Intermediate)
       
       Which one would you like to try?"
```

### Flow 4: Stuck on Concept

```
User: "I don't understand how APIs work"

Masar: "Let me recommend some resources to help you understand:
       
       📚 Recommended Course:
       - [API Development Fundamentals]
       
       🎮 Practice Simulation:
       - [API Authentication Flow]
       
       Start with the course to learn the concepts, then practice with the simulation!"
```

---

## 🔌 INTEGRATION POINTS

### 1. AI Service Enhancement

#### File: `backend/services/ai_service.py`

**Add simulation recommendation method:**

```python
class AIService:
    # ... existing code ...
    
    def recommend_simulations(
        self,
        user_goal: str,
        user_level: str,
        context: dict,
        user=None
    ) -> dict:
        """
        Get simulation recommendations based on user goal.
        
        Returns:
            {
                'simulations': [SimulationSerializer data],
                'courses': [CourseSerializer data],
                'prompt_extension': str
            }
        """
        from api.simulations.models import SimulationTemplate
        from api.courses.models import Course
        from api.simulations.serializers import SimulationTemplateSerializer
        from api.courses.serializers import CourseSerializer
        
        # Get matching simulations
        simulations = self._find_matching_simulations(
            user_goal=user_goal,
            user_level=user_level,
            context=context
        )
        
        # Get matching courses
        courses = self._find_matching_courses(
            user_goal=user_goal,
            user_level=user_level,
            context=context
        )
        
        # Generate prompt extension
        prompt_extension = self._generate_recommendation_prompt(
            user_goal=user_goal,
            courses=courses,
            simulations=simulations
        )
        
        return {
            'simulations': SimulationTemplateSerializer(simulations, many=True).data,
            'courses': CourseSerializer(courses, many=True).data,
            'prompt_extension': prompt_extension,
        }
    
    def _find_matching_simulations(self, user_goal: str, user_level: str, context: dict) -> list:
        """Find simulations matching user goal."""
        # Implementation of recommendation algorithm
        pass
    
    def _find_matching_courses(self, user_goal: str, user_level: str, context: dict) -> list:
        """Find courses matching user goal."""
        # Implementation of course matching
        pass
    
    def _generate_recommendation_prompt(self, user_goal: str, courses: list, simulations: list) -> str:
        """Generate prompt extension for AI."""
        # Implementation of prompt generation
        pass
```

### 2. AI Context Enhancement

#### File: `backend/services/ai_context.py`

**Add simulation context:**

```python
class AIContextService:
    # ... existing code ...
    
    def get_coach_context(self, user_id: int) -> dict:
        """
        Get comprehensive context for Masar.
        
        Adds simulation recommendations to context.
        """
        context = super().get_coach_context(user_id)
        
        # Add user's completed simulations
        from api.simulations.models import SimulationResult
        
        completed_simulations = SimulationResult.objects.filter(
            user_id=user_id
        ).values_list('template_id', flat=True)
        
        context['completed_simulations'] = list(completed_simulations)
        
        # Add user's active course
        from api.courses.models import CourseEnrollment
        
        active_enrollment = CourseEnrollment.objects.filter(
            user_id=user_id,
            status='active'
        ).select_related('course').first()
        
        if active_enrollment:
            context['active_course'] = {
                'id': active_enrollment.course.id,
                'title': active_enrollment.course.title,
                'domain': active_enrollment.course.category.domain_id if active_enrollment.course.category else None,
            }
        
        return context
```

### 3. AI Coach View Enhancement

#### File: `backend/api/ai_coach/views.py`

**Add simulation recommendations to response:**

```python
class CoachChatView(APIView):
    # ... existing code ...
    
    def post(self, request):
        # ... existing code ...
        
        # Use enhanced method with course detection
        result = ai_service.coach_respond_with_course_detection(
            session_history=session_history,
            user_message=message,
            context=merged_context,
            user=request.user,
        )
        
        # Add simulation recommendations
        if 'learning' in message.lower() or 'practice' in message.lower() or 'how to' in message.lower():
            recommendations = ai_service.recommend_simulations(
                user_goal=message,
                user_level=merged_context.get('skill_level', 'intermediate'),
                context=merged_context,
                user=request.user,
            )
            
            result['simulations'] = recommendations['simulations']
            result['courses'] = recommendations['courses']
        
        # ... existing code ...
        
        return Response({
            'response': result.get('response', ''),
            # ... existing fields ...
            'simulations': result.get('simulations', []),
            'courses': result.get('courses', []),
        })
```

### 4. Frontend UI Enhancement

#### File: `frontend/src/components/SmartAssistant.tsx`

**Add simulation recommendations display:**

```tsx
// Add after chat response
{chatMessages.length > 0 && (
  <SimulationRecommendations 
    simulations={chatMessages[chatMessages.length - 1].simulations}
    courses={chatMessages[chatMessages.length - 1].courses}
    onStartSimulation={handleStartSimulation}
  />
)}

// New component
function SimulationRecommendations({ 
  simulations, 
  courses, 
  onStartSimulation 
}: { 
  simulations: any[];
  courses: any[];
  onStartSimulation: (sim: any) => void;
}) {
  if (!simulations || simulations.length === 0) return null;
  
  return (
    <div className="space-y-4 p-3">
      {simulations.length > 0 && (
        <div>
          <h4 className="text-sm font-semibold text-foreground mb-2">
            🎮 Practice Simulations
          </h4>
          <div className="space-y-2">
            {simulations.map((sim) => (
              <div 
                key={sim.id}
                className="flex items-center gap-2 p-2 rounded-lg bg-muted/30"
              >
                <span className="text-xl">🎮</span>
                <div className="flex-1">
                  <p className="text-sm font-medium">{sim.title}</p>
                  <p className="text-xs text-muted-foreground">
                    {sim.difficulty} • {sim.estimated_minutes} min
                  </p>
                </div>
                <button
                  onClick={() => onStartSimulation(sim)}
                  className="text-xs bg-primary text-primary-foreground px-2 py-1 rounded"
                >
                  Start
                </button>
              </div>
            ))}
          </div>
        </div>
      )}
      
      {courses.length > 0 && (
        <div>
          <h4 className="text-sm font-semibold text-foreground mb-2">
            📚 Recommended Courses
          </h4>
          <div className="space-y-2">
            {courses.map((course) => (
              <div 
                key={course.id}
                className="flex items-center gap-2 p-2 rounded-lg bg-muted/30"
              >
                <span className="text-xl">📚</span>
                <div className="flex-1">
                  <p className="text-sm font-medium">{course.title}</p>
                  <p className="text-xs text-muted-foreground">
                    {course.difficulty}
                  </p>
                </div>
                <Link
                  to={`/courses/${course.slug}`}
                  className="text-xs text-primary hover:underline"
                >
                  View
                </Link>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
```

---

## 📊 DATA STRUCTURES

### Simulation Recommendation Response

```json
{
  "simulations": [
    {
      "id": 123,
      "title": "Facebook Ads Campaign Setup",
      "title_ar": "إعداد حملة إعلانات فيسبوك",
      "slug": "facebook-ads-campaign-setup",
      "description": "Learn to create and manage Facebook ad campaigns",
      "description_ar": "تعلم كيفية إنشاء وإدارة حملات إعلانات فيسبوك",
      "difficulty": "beginner",
      "estimated_minutes": 20,
      "experience_type": "campaign",
      "interface_type": "dashboard",
      "domain": {
        "id": 4,
        "name": "Marketing",
        "slug": "marketing"
      },
      "link_type": "practice"
    }
  ],
  "courses": [
    {
      "id": 45,
      "title": "Facebook Ads Mastery",
      "title_ar": "إتقان إعلانات فيسبوك",
      "slug": "facebook-ads-mastery",
      "difficulty": "beginner",
      "category": {
        "id": 12,
        "name": "Digital Marketing",
        "domain": "Marketing"
      }
    }
  ]
}
```

---

## 🧪 TESTING

### Test Cases

1. **Learning Goal Recommendation**
   - [ ] User says "I want to learn marketing"
   - [ ] Masar recommends marketing simulations
   - [ ] Recommendations match user's difficulty level

2. **Practice Request**
   - [ ] User says "How do I practice debugging?"
   - [ ] Masar recommends debugging simulations
   - [ ] Recommendations include multiple difficulty levels

3. **Course Completion Follow-up**
   - [ ] User completes a course
   - [ ] Masar recommends related simulations
   - [ ] Recommendations match course domain

4. **Context-Aware Recommendations**
   - [ ] User in active course
   - [ ] Recommendations match active course domain
   - [ ] Recommendations consider user's completed content

---

## 📋 IMPLEMENTATION CHECKLIST

### Phase 1: Backend (Week 1)
- [ ] Add `recommend_simulations()` method to AIService
- [ ] Add simulation context to AIContextService
- [ ] Update CoachChatView to include recommendations
- [ ] Create recommendation algorithm tests
- [ ] Test recommendation accuracy

### Phase 2: Frontend (Week 2)
- [ ] Add SimulationRecommendations component
- [ ] Update SmartAssistant to display recommendations
- [ ] Add "Start Simulation" CTA functionality
- [ ] Test UI responsiveness
- [ ] Test Arabic language support

### Phase 3: Integration Testing (Week 3)
- [ ] Test conversation flows
- [ ] Test recommendation accuracy
- [ ] Test performance with large datasets
- [ ] Test Arabic language recommendations
- [ ] User acceptance testing

---

## 📈 SUCCESS METRICS

- [ ] 30% of Masar conversations include simulation recommendations
- [ ] 15% of simulation starts come from Masar recommendations
- [ ] User satisfaction score > 4.0 for recommendations
- [ ] 20% increase in simulation completion rate
- [ ] 10% increase in course completion rate

---

## 🔄 FUTURE ENHANCEMENTS

1. **Personalized Recommendations** - Learn user's preferences over time
2. **A/B Testing** - Test different recommendation strategies
3. **Simulation Analytics** - Track which recommendations lead to starts
4. **Gamified Recommendations** - Recommend simulations based on XP goals
5. **Social Recommendations** - Show what peers are practicing