# 📋 COURSE INTEGRATION PLAN

## Overview

This document outlines the implementation plan for Phase 4.1: Course-Simulation Integration.

---

## 🎯 OBJECTIVES

1. **Bidirectional Links** - Create and maintain links between courses and simulations
2. **UI Integration** - Display linked simulations on course pages
3. **Masar Awareness** - Enable Masar to recommend simulations based on course context
4. **Roadmap Integration** - Include simulations in career journey roadmaps

---

## 🏗️ ARCHITECTURE

### Current State

```
Course (Course model)
  ↓ (simulations reverse relation)
SimulationTemplate (has course FK)
  ↓ (phases)
SimulationPhase
  ↓ (sessions)
SimulationSession
```

### Target State

```
Course (Course model)
  ↓ (simulations reverse relation)
SimulationTemplate (has course FK + link_type + is_capstone)
  ↓ (phases)
SimulationPhase
  ↓ (sessions)
SimulationSession
```

---

## 🔧 BACKEND CHANGES

### 1. Serializer Updates

#### File: `backend/api/courses/serializers.py`

**Add simulations to CourseSerializer:**

```python
class CourseSerializer(serializers.ModelSerializer):
    """Serializer for Course model with simulations"""
    
    simulations = SimulationTemplateSerializer(many=True, read_only=True)
    capstone_simulation = serializers.SerializerMethodField()
    
    class Meta:
        model = Course
        fields = [
            # ... existing fields ...
            'simulations',
            'capstone_simulation',
        ]
    
    def get_capstone_simulation(self, obj):
        """Get capstone simulation for course"""
        capstone = obj.simulations.filter(is_capstone=True, is_active=True).first()
        if capstone:
            return SimulationTemplateSerializer(capstone).data
        return None
```

#### File: `backend/api/simulations/serializers.py`

**Add course info to SimulationTemplateSerializer:**

```python
class SimulationTemplateSerializer(serializers.ModelSerializer):
    """Serializer for SimulationTemplate model"""
    
    course = CourseSerializer(read_only=True)
    link_type = serializers.SerializerMethodField()
    
    class Meta:
        model = SimulationTemplate
        fields = [
            # ... existing fields ...
            'course',
            'link_type',
        ]
    
    def get_link_type(self, obj):
        """Determine link type based on simulation characteristics"""
        if obj.is_capstone:
            return 'capstone'
        elif obj.experience_type in ['debug', 'conversation']:
            return 'practice'
        return 'optional'
```

### 2. API Endpoints

#### File: `backend/api/courses/urls.py`

**Add simulation endpoints:**

```python
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register(r'courses', views.CourseViewSet)
router.register(r'categories', views.CourseCategoryViewSet)

urlpatterns = [
    path('', include(router.urls)),
    
    # Course-Simulation Integration
    path('courses/<slug:slug>/simulations/', views.CourseSimulationsView.as_view(), 
         name='course-simulations'),
    path('simulations/by-course/<int:course_id>/', views.SimulationsByCourseView.as_view(),
         name='simulations-by-course'),
]
```

#### File: `backend/api/courses/views.py`

**Add simulation views:**

```python
from rest_framework import views, status
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from .models import Course
from api.simulations.models import SimulationTemplate
from .serializers import SimulationTemplateSerializer

class CourseSimulationsView(views.APIView):
    """Get simulations linked to a course"""
    
    permission_classes = [IsAuthenticated]
    
    def get(self, request, slug):
        try:
            course = Course.objects.get(slug=slug)
        except Course.DoesNotExist:
            return Response(
                {'error': 'Course not found'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        simulations = SimulationTemplate.objects.filter(
            course=course,
            is_active=True
        ).order_by('-is_capstone', 'difficulty')
        
        serializer = SimulationTemplateSerializer(simulations, many=True)
        
        return Response({
            'course': {
                'id': course.id,
                'title': course.title,
                'slug': course.slug,
            },
            'simulations': serializer.data,
            'total': len(serializer.data),
        })

class SimulationsByCourseView(views.APIView):
    """Get all simulations for a course (for Masar recommendations)"""
    
    permission_classes = [IsAuthenticated]
    
    def get(self, request, course_id):
        try:
            course = Course.objects.get(id=course_id)
        except Course.DoesNotExist:
            return Response(
                {'error': 'Course not found'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        simulations = SimulationTemplate.objects.filter(
            course=course,
            is_active=True
        )
        
        serializer = SimulationTemplateSerializer(simulations, many=True)
        
        return Response({
            'course': {
                'id': course.id,
                'title': course.title,
            },
            'simulations': serializer.data,
        })
```

### 3. Signal Handlers

#### File: `backend/api/courses/signals.py`

**Add signal for course-simulation sync:**

```python
from django.db.models.signals import post_save
from django.dispatch import receiver
from .models import Course

@receiver(post_save, sender=Course)
def update_simulations_on_course_save(sender, instance, created, **kwargs):
    """
    Update simulation course reference when course is saved.
    Only updates if simulation has matching domain and difficulty.
    """
    if created:
        # For new courses, find matching unlinked simulations
        from api.simulations.models import SimulationTemplate
        
        matching_sims = SimulationTemplate.objects.filter(
            domain=instance.category.domain,
            difficulty=instance.difficulty,
            is_active=True,
            course__isnull=True
        )[:3]
        
        for sim in matching_sims:
            sim.course = instance
            sim.is_capstone = sim.experience_type in ['scenario', 'case_study', 'audit']
            sim.save()
```

---

## 🎨 FRONTEND CHANGES

### 1. Course Detail Page

#### File: `frontend/src/pages/CourseDetail.tsx`

**Add simulations section:**

```tsx
// Add import
import { Link } from 'react-router-dom';

// Add after learning outcomes section (around line 333)
{course.simulations && course.simulations.length > 0 && (
  <motion.div
    initial={{ opacity: 0, y: 10 }}
    animate={{ opacity: 1, y: 0 }}
    transition={{ delay: 0.3 }}
  >
    <h2 className="text-xl font-bold text-foreground mb-4">
      {t('courseDetail.simulations')}
    </h2>
    <p className="text-muted-foreground mb-6">
      {t('courseDetail.simulationsDesc')}
    </p>
    <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
      {course.simulations.map((sim: any) => (
        <motion.div
          key={sim.id}
          whileHover={{ scale: 1.02 }}
          className="border border-border rounded-xl p-4 hover:shadow-md transition-shadow"
        >
          <div className="flex items-center gap-2 mb-2">
            <span className="text-2xl">🎮</span>
            <span className={`text-xs font-bold px-2 py-0.5 rounded ${
              sim.link_type === 'capstone' 
                ? 'bg-amber-100 text-amber-800 dark:bg-amber-900 dark:text-amber-200'
                : 'bg-blue-100 text-blue-800 dark:bg-blue-900 dark:text-blue-200'
            }`}>
              {sim.link_type === 'capstone' ? t('courseDetail.capstone') : t('courseDetail.practice')}
            </span>
          </div>
          <h3 className="font-semibold text-foreground">{sim.title}</h3>
          <p className="text-sm text-muted-foreground mt-1">{sim.description}</p>
          <div className="flex items-center gap-2 mt-3 text-xs text-muted-foreground">
            <span>{sim.difficulty}</span>
            <span>•</span>
            <span>{sim.estimated_minutes} min</span>
          </div>
          <Link
            to={`/simulations/${sim.slug}`}
            className="mt-3 inline-flex items-center gap-1 text-sm text-primary hover:underline"
          >
            {t('courseDetail.startSimulation')} →
          </Link>
        </motion.div>
      ))}
    </div>
  </motion.div>
)}
```

**Add translations to i18n files:**

#### File: `frontend/src/i18n/en.json`

```json
{
  "courseDetail": {
    // ... existing translations ...
    "simulations": "Practice Simulations",
    "simulationsDesc": "Apply what you've learned with hands-on simulations",
    "capstone": "Capstone",
    "practice": "Practice",
    "startSimulation": "Start Simulation"
  }
}
```

#### File: `frontend/src/i18n/ar.json`

```json
{
  "courseDetail": {
    // ... existing translations ...
    "simulations": "محاكاة تطبيقية",
    "simulationsDesc": "طبّق ما تعلمته مع محاكاة عملية",
    "capstone": "محاكاة ختامية",
    "practice": "محاكاة تدريبية",
    "startSimulation": "ابدأ المحاكاة"
  }
}
```

### 2. Course Player Page

#### File: `frontend/src/pages/CoursePlayer.tsx`

**Add simulation prompt after lesson completion:**

```tsx
// Add after lesson completion check
{lessonCompleted && !simulationPromptShown && (
  <motion.div
    initial={{ opacity: 0, y: 20 }}
    animate={{ opacity: 1, y: 0 }}
    className="fixed bottom-5 end-5 z-50 max-w-sm"
  >
    <div className="bg-gradient-to-br from-primary/10 to-primary/5 dark:from-primary/20 dark:to-primary/10 rounded-2xl shadow-lg border border-primary/20 dark:border-primary/30 p-4 backdrop-blur-sm">
      <div className="flex items-start gap-3">
        <div className="w-10 h-10 rounded-full bg-primary flex items-center justify-center flex-shrink-0">
          <span className="text-2xl">🎮</span>
        </div>
        <div className="flex-1">
          <h4 className="font-semibold text-foreground">
            {t('coursePlayer.simulationReady')}
          </h4>
          <p className="text-sm text-muted-foreground mt-1">
            {t('coursePlayer.practiceWhatYouLearned')}
          </p>
          <button
            onClick={() => {
              navigate(`/simulations/${lesson.simulation_slug}`);
              setSimulationPromptShown(true);
            }}
            className="mt-3 inline-flex items-center gap-1.5 text-sm font-medium text-primary hover:text-primary/80"
          >
            {t('coursePlayer.startSimulation')}
            <ArrowRight className="w-4 h-4 rtl:rotate-180" />
          </button>
        </div>
        <button
          onClick={() => setSimulationPromptShown(true)}
          className="w-6 h-6 rounded-full hover:bg-muted flex items-center justify-center"
        >
          <X className="w-4 h-4" />
        </button>
      </div>
    </div>
  </motion.div>
)}
```

### 3. Simulation Detail Page

#### File: `frontend/src/pages/SimulationDetail.tsx`

**Add "Part of Course" badge:**

```tsx
// Add after title
{simulation.course && (
  <div className="flex items-center gap-2 mb-4">
    <span className="text-sm text-muted-foreground">
      {t('simulation.partOfCourse')}
    </span>
    <Link
      to={`/courses/${simulation.course.slug}`}
      className="text-primary hover:underline font-medium"
    >
      {simulation.course.title}
    </Link>
  </div>
)}
```

---

## 📊 DATA MIGRATION

### Script: Link Existing Simulations

```python
# backend/api/simulations/management/commands/link_course_simulations.py

from django.core.management.base import BaseCommand
from api.simulations.models import SimulationTemplate
from api.courses.models import Course

class Command(BaseCommand):
    help = 'Link simulations to courses based on domain and difficulty'

    def handle(self, *args, **kwargs):
        courses = Course.objects.filter(status='published')
        
        for course in courses:
            matching_sims = SimulationTemplate.objects.filter(
                domain=course.category.domain,
                difficulty=course.difficulty,
                is_active=True,
                course__isnull=True
            )[:3]
            
            for sim in matching_sims:
                link_type = 'capstone' if sim.experience_type in ['scenario', 'case_study', 'audit'] else 'practice'
                
                sim.course = course
                sim.is_capstone = (link_type == 'capstone')
                sim.save()
                
                self.stdout.write(
                    f"Linked '{sim.title}' to '{course.title}' ({link_type})"
                )
        
        self.stdout.write(self.style.SUCCESS('Linking complete!'))
```

**Run the migration:**

```bash
python manage.py link_course_simulations
```

---

## 🧪 TESTING

### Test Cases

1. **Course with linked simulations**
   - [ ] Simulations display on course detail page
   - [ ] Link type badge shows correctly
   - [ ] Capstone simulations marked appropriately

2. **Course without linked simulations**
   - [ ] No simulations section shown
   - [ ] No errors in console

3. **Simulation detail page**
   - [ ] "Part of Course" badge shows when linked
   - [ ] Link to course works correctly

4. **API endpoints**
   - [ ] `/courses/{slug}/simulations/` returns linked simulations
   - [ ] `/simulations/by-course/{id}/` returns simulations for course

---

## 📋 IMPLEMENTATION CHECKLIST

### Phase 1: Backend (Week 1)
- [ ] Update CourseSerializer to include simulations
- [ ] Update SimulationTemplateSerializer to include course info
- [ ] Add CourseSimulationsView endpoint
- [ ] Add SimulationsByCourseView endpoint
- [ ] Add signal handler for auto-linking
- [ ] Create migration script
- [ ] Run migration script
- [ ] Test API endpoints

### Phase 2: Frontend (Week 2)
- [ ] Add simulations section to CourseDetail
- [ ] Add simulation prompt to CoursePlayer
- [ ] Add "Part of Course" badge to SimulationDetail
- [ ] Add translations for new text
- [ ] Test UI components
- [ ] Test responsive design

### Phase 3: Integration Testing (Week 3)
- [ ] Test bidirectional links
- [ ] Test Masar recommendations
- [ ] Test roadmap integration
- [ ] Test bundle integration
- [ ] Performance testing
- [ ] Accessibility testing

---

## 📈 SUCCESS METRICS

- [ ] 40% of simulations linked to courses
- [ ] 60% of courses have at least 1 simulation
- [ ] 25% of simulation starts come from course pages
- [ ] 15% of course completions include capstone simulation
- [ ] User satisfaction score > 4.0 for integrated experience

---

## 🔄 FUTURE ENHANCEMENTS

1. **Smart Linking** - AI-powered simulation recommendation
2. **Progress Tracking** - Track simulation progress within course
3. **Completion Rewards** - Award course XP for simulation completion
4. **Prerequisite Simulations** - Require simulation completion before course
5. **Simulation Analytics** - Track simulation performance by course