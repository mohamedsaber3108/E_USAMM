# 🗺️ ROADMAP INTEGRATION DESIGN

## Overview

This document outlines the design for Phase 4.3: Roadmap Integration with Simulations.

---

## 🎯 OBJECTIVES

1. **Simulation Checkpoints** - Simulations appear as milestones in learning roadmaps
2. **Progress Tracking** - Track simulation completion as roadmap progress
3. **Gated Progression** - Optional simulation-based gating for next phases
4. **UI Integration** - Display simulations in roadmap visualization

---

## 🏗️ CURRENT ARCHITECTURE

### Existing Models

```python
# backend/api/careers/models.py

class RoadmapMilestone(models.Model):
    """Specific milestone within a roadmap stage"""
    
    stage = models.ForeignKey(RoadmapStage, ...)
    
    # Linked resources
    course = models.ForeignKey(
        "courses.Course",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="roadmap_milestones",
    )
    
    # Phase 1: Dynamic Simulation Integration
    simulation = models.ForeignKey(
        "simulations.SimulationTemplate",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="roadmap_milestones",
        help_text="Required simulation for this milestone"
    )
    
    milestone_type = models.CharField(
        max_length=20,
        default='course',
        choices=[
            ('course', 'Complete Course'),
            ('simulation', 'Complete Simulation'),
            ('both', 'Course + Simulation'),
        ],
        help_text="What's required to complete this milestone"
    )
    
    xp_reward = models.PositiveIntegerField(default=100)
```

### Current State
- ✅ `RoadmapMilestone` has `simulation` ForeignKey
- ✅ `milestone_type` field supports 'course', 'simulation', 'both'
- ✅ `UserCareerGoal.completed_milestones` tracks completed milestones
- ⚠️ Frontend doesn't display simulation milestones differently

---

## 🎨 INTEGRATION APPROACH

### Chosen Approach: **Hybrid Gating**

**Rationale:**
1. **User Progression Philosophy** - Balance between guidance and autonomy
2. **Current Roadmap Structure** - Existing milestones already support simulations
3. **Simulation Completion Rates** - Gating increases completion without being restrictive

**Implementation:**
- **Required Milestones** - Must complete to advance (course or simulation)
- **Optional Practice** - Additional simulations for reinforcement
- **Progress Tracking** - Track both course and simulation progress

---

## 📊 ROADMAP STRUCTURE

### Example: "Full-Stack Developer" Roadmap

```
Roadmap: "Full-Stack Developer"
├─ Phase 1: Frontend Basics (Foundations)
│  ├─ Milestone 1: HTML/CSS Fundamentals (Course)
│  ├─ Milestone 2: JavaScript Basics (Course)
│  └─ Milestone 3: Build a Landing Page (Simulation - Checkpoint)
│
├─ Phase 2: React Development (Intermediate)
│  ├─ Milestone 1: React Fundamentals (Course)
│  ├─ Milestone 2: State Management (Course)
│  └─ Milestone 3: Debug React Performance (Simulation - Checkpoint)
│
└─ Phase 3: Backend & APIs (Advanced)
   ├─ Milestone 1: Node.js Fundamentals (Course)
   ├─ Milestone 2: Database Design (Course)
   └─ Milestone 3: Build REST API (Simulation - Capstone)
```

### Milestone Types

| Type | Description | Progress Impact |
|------|-------------|-----------------|
| `course` | Complete a course | 100% course progress |
| `simulation` | Complete a simulation | 100% simulation progress |
| `both` | Complete course AND simulation | Both must be completed |

---

## 🔧 BACKEND CHANGES

### 1. Serializer Updates

#### File: `backend/api/careers/serializers.py`

**Update RoadmapMilestoneSerializer:**

```python
class RoadmapMilestoneSerializer(serializers.ModelSerializer):
    """Serializer for roadmap milestones"""
    
    course = CourseSerializer(read_only=True)
    simulation = SimulationTemplateSerializer(read_only=True)
    milestone_type_display = serializers.CharField(source='get_milestone_type_display', read_only=True)
    
    class Meta:
        model = RoadmapMilestone
        fields = [
            'id',
            'title',
            'title_ar',
            'description',
            'description_ar',
            'position',
            'course',
            'simulation',
            'milestone_type',
            'milestone_type_display',
            'xp_reward',
            'is_completed',
        ]
```

### 2. Progress Tracking Logic

#### File: `backend/api/careers/services.py` (new)

```python
class RoadmapProgressService:
    """Service for tracking roadmap progress"""
    
    @staticmethod
    def calculate_milestone_progress(user, milestone):
        """
        Calculate progress for a milestone.
        
        Returns:
            {
                'completed': bool,
                'progress': float (0-100),
                'requirements': {
                    'course': {'completed': bool, 'progress': float},
                    'simulation': {'completed': bool, 'progress': float}
                }
            }
        """
        progress = {
            'completed': False,
            'progress': 0,
            'requirements': {
                'course': {'completed': False, 'progress': 0},
                'simulation': {'completed': False, 'progress': 0}
            }
        }
        
        # Check course completion
        if milestone.course:
            from api.courses.models import CourseEnrollment
            try:
                enrollment = CourseEnrollment.objects.get(
                    user=user,
                    course=milestone.course
                )
                progress['requirements']['course'] = {
                    'completed': enrollment.status == 'completed',
                    'progress': enrollment.progress_percentage
                }
            except CourseEnrollment.DoesNotExist:
                pass
        
        # Check simulation completion
        if milestone.simulation:
            from api.simulations.models import SimulationResult
            try:
                result = SimulationResult.objects.get(
                    user=user,
                    template=milestone.simulation
                )
                progress['requirements']['simulation'] = {
                    'completed': True,
                    'progress': 100  # Simulation is all-or-nothing
                }
            except SimulationResult.DoesNotExist:
                pass
        
        # Calculate overall progress
        if milestone.milestone_type == 'course':
            progress['progress'] = progress['requirements']['course']['progress']
            progress['completed'] = progress['requirements']['course']['completed']
        elif milestone.milestone_type == 'simulation':
            progress['progress'] = progress['requirements']['simulation']['progress']
            progress['completed'] = progress['requirements']['simulation']['completed']
        elif milestone.milestone_type == 'both':
            course_progress = progress['requirements']['course']['progress']
            sim_progress = progress['requirements']['simulation']['progress']
            progress['progress'] = (course_progress + sim_progress) / 2
            progress['completed'] = (
                progress['requirements']['course']['completed'] and
                progress['requirements']['simulation']['completed']
            )
        
        return progress
    
    @staticmethod
    def calculate_stage_progress(user, stage):
        """Calculate progress for a stage"""
        milestones = stage.milestones.all()
        if not milestones:
            return {'completed': False, 'progress': 0}
        
        total_progress = 0
        completed_count = 0
        
        for milestone in milestones:
            mp = RoadmapProgressService.calculate_milestone_progress(user, milestone)
            total_progress += mp['progress']
            if mp['completed']:
                completed_count += 1
        
        return {
            'completed': completed_count == len(milestones),
            'progress': total_progress / len(milestones),
            'completed_count': completed_count,
            'total_count': len(milestones)
        }
    
    @staticmethod
    def calculate_roadmap_progress(user, roadmap):
        """Calculate progress for entire roadmap"""
        stages = roadmap.stages.all()
        if not stages:
            return {'completed': False, 'progress': 0}
        
        total_progress = 0
        completed_count = 0
        
        for stage in stages:
            sp = RoadmapProgressService.calculate_stage_progress(user, stage)
            total_progress += sp['progress']
            if sp['completed']:
                completed_count += 1
        
        return {
            'completed': completed_count == len(stages),
            'progress': total_progress / len(stages),
            'completed_stages': completed_count,
            'total_stages': len(stages)
        }
```

### 3. API Endpoints

#### File: `backend/api/careers/urls.py`

**Add progress endpoints:**

```python
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register(r'roadmaps', views.RoadmapViewSet)
router.register(r'paths', views.CareerPathViewSet)

urlpatterns = [
    path('', include(router.urls)),
    
    # Progress tracking
    path('milestones/<int:milestone_id>/progress/', views.MilestoneProgressView.as_view(),
         name='milestone-progress'),
    path('stages/<int:stage_id>/progress/', views.StageProgressView.as_view(),
         name='stage-progress'),
    path('roadmaps/<slug:slug>/progress/', views.RoadmapProgressView.as_view(),
         name='roadmap-progress'),
]
```

#### File: `backend/api/careers/views.py`

**Add progress views:**

```python
from rest_framework import views
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from .services import RoadmapProgressService

class MilestoneProgressView(views.APIView):
    """Get progress for a specific milestone"""
    
    permission_classes = [IsAuthenticated]
    
    def get(self, request, milestone_id):
        from .models import RoadmapMilestone
        
        try:
            milestone = RoadmapMilestone.objects.get(id=milestone_id)
        except RoadmapMilestone.DoesNotExist:
            return Response({'error': 'Milestone not found'}, status=404)
        
        progress = RoadmapProgressService.calculate_milestone_progress(
            request.user, milestone
        )
        
        return Response({
            'milestone': {
                'id': milestone.id,
                'title': milestone.title,
                'milestone_type': milestone.milestone_type,
            },
            'progress': progress
        })

class StageProgressView(views.APIView):
    """Get progress for a stage"""
    
    permission_classes = [IsAuthenticated]
    
    def get(self, request, stage_id):
        from .models import RoadmapStage
        
        try:
            stage = RoadmapStage.objects.get(id=stage_id)
        except RoadmapStage.DoesNotExist:
            return Response({'error': 'Stage not found'}, status=404)
        
        progress = RoadmapProgressService.calculate_stage_progress(request.user, stage)
        
        return Response({
            'stage': {
                'id': stage.id,
                'title': stage.title,
                'position': stage.position,
            },
            'progress': progress
        })

class RoadmapProgressView(views.APIView):
    """Get progress for entire roadmap"""
    
    permission_classes = [IsAuthenticated]
    
    def get(self, request, slug):
        from .models import Roadmap
        
        try:
            roadmap = Roadmap.objects.get(slug=slug)
        except Roadmap.DoesNotExist:
            return Response({'error': 'Roadmap not found'}, status=404)
        
        progress = RoadmapProgressService.calculate_roadmap_progress(request.user, roadmap)
        
        return Response({
            'roadmap': {
                'id': roadmap.id,
                'title': roadmap.title,
                'total_stages': roadmap.stages.count(),
            },
            'progress': progress
        })
```

---

## 🎨 FRONTEND CHANGES

### 1. Milestone Card Update

#### File: `frontend/src/pages/RoadmapDetail.tsx`

**Update MilestoneCard to show simulations:**

```tsx
function MilestoneCard({ milestone, colorHex, isCompleted }: { 
  milestone: Milestone; 
  colorHex: string;
  isCompleted?: boolean;
}) {
  const isSimulation = milestone.milestone_type === 'simulation';
  const isBoth = milestone.milestone_type === 'both';
  
  return (
    <div className={`flex items-start gap-3 p-3 rounded-lg transition ${
      isCompleted 
        ? 'bg-green-50 dark:bg-green-900/20 border border-green-200 dark:border-green-800' 
        : 'bg-gray-50 dark:bg-gray-900 hover:bg-gray-100 dark:bg-gray-800'
    }`}>
      <div 
        className={`w-8 h-8 rounded-full flex items-center justify-center text-sm font-medium shrink-0 ${
          isCompleted 
            ? 'bg-green-500 text-white' 
            : 'bg-gray-200 dark:bg-gray-700 text-gray-600 dark:text-gray-300'
        }`}
      >
        {isCompleted ? '✓' : milestone.position}
      </div>
      <div className="flex-1 min-w-0">
        <div className="flex items-center gap-2">
          <h4 className="font-medium text-gray-900 dark:text-white text-sm">{milestone.title}</h4>
          {isSimulation && <span className="text-xs bg-purple-100 text-purple-800 px-2 py-0.5 rounded">🎮</span>}
          {isBoth && <span className="text-xs bg-blue-100 text-blue-800 px-2 py-0.5 rounded">📚+🎮</span>}
        </div>
        
        {milestone.course && (
          <Link 
            to={`/courses/${milestone.course.slug}`}
            className="text-xs text-teal-600 hover:underline mt-1 block"
          >
            📚 {milestone.course.title}
          </Link>
        )}
        
        {milestone.simulation && (
          <div className="mt-1">
            <Link 
              to={`/simulations/${milestone.simulation.slug}`}
              className="text-xs text-purple-600 hover:underline flex items-center gap-1"
            >
              <span>🎮</span>
              {milestone.simulation.title}
            </Link>
            {milestone.simulation.description && (
              <p className="text-xs text-gray-500 dark:text-gray-400 mt-0.5">
                {milestone.simulation.description}
              </p>
            )}
          </div>
        )}
        
        {milestone.description && !milestone.course && !milestone.simulation && (
          <p className="text-xs text-gray-500 dark:text-gray-400 mt-1">{milestone.description}</p>
        )}
      </div>
      <div className="text-right shrink-0">
        <span className="text-xs font-medium text-amber-600">+{milestone.xp_reward} XP</span>
        {isCompleted && (
          <span className="block text-xs text-green-600 mt-1">✓ Completed</span>
        )}
      </div>
    </div>
  );
}
```

### 2. Progress Visualization

**Add progress bar to stage:**

```tsx
function StageCard({ stage, colorHex, isLast, userProgress }: { 
  stage: Stage; 
  colorHex: string; 
  isLast: boolean;
  userProgress?: any;
}) {
  const stageProgress = userProgress?.stages?.find((s: any) => s.id === stage.id);
  const progressPercent = stageProgress?.progress || 0;
  
  return (
    <div className="relative">
      {!isLast && (
        <div 
          className="absolute start-6 top-16 bottom-0 w-0.5 bg-gray-200"
          style={{ height: 'calc(100% - 2rem)' }}
        />
      )}
      
      <div className="flex items-start gap-4">
        {/* Stage number circle */}
        <div 
          className={`w-12 h-12 rounded-full flex items-center justify-center text-white font-bold text-lg shrink-0 relative z-10 ${
            progressPercent >= 100 ? 'bg-green-500' : 'bg-gradient-to-br from-teal-500 to-cyan-600'
          }`}
        >
          {progressPercent >= 100 ? '✓' : stage.position}
        </div>
        
        {/* Stage content */}
        <div className="flex-1 bg-white dark:bg-gray-800 rounded-xl border border-gray-200 dark:border-gray-700 shadow-sm overflow-hidden">
          {/* Stage header */}
          <div 
            className="px-4 py-3 border-b"
            style={{ backgroundColor: `${colorHex}10` }}
          >
            <div className="flex items-center justify-between">
              <h3 className="font-semibold text-gray-900 dark:text-white">{stage.title}</h3>
              <div className="flex items-center gap-2">
                <span className="text-xs text-gray-500 dark:text-gray-400 bg-white dark:bg-gray-800 px-2 py-1 rounded">
                  {stage.estimated_weeks} weeks
                </span>
                <span className="text-xs text-gray-500 dark:text-gray-400">
                  {Math.round(progressPercent)}%
                </span>
              </div>
            </div>
            <p className="text-sm text-gray-600 dark:text-gray-300 mt-1">{stage.description}</p>
            
            {/* Progress bar */}
            <div className="mt-3 h-2 bg-gray-200 dark:bg-gray-700 rounded-full overflow-hidden">
              <div 
                className={`h-full rounded-full transition-all duration-500 ${
                  progressPercent >= 100 ? 'bg-green-500' : 'bg-gradient-to-r from-teal-500 to-cyan-600'
                }`}
                style={{ width: `${progressPercent}%` }}
              />
            </div>
          </div>
          
          {/* Milestones */}
          <div className="p-4 space-y-3">
            {stage.milestones.map(milestone => (
              <MilestoneCard 
                key={milestone.id} 
                milestone={milestone} 
                colorHex={colorHex}
                isCompleted={milestone.is_completed}
              />
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
```

### 3. Roadmap Detail Page Updates

**Add progress fetching:**

```tsx
export default function RoadmapDetail() {
  // ... existing code ...
  
  const { data, isLoading, error } = useQuery({
    queryKey: ['roadmap', slug],
    queryFn: () => careersApi.fetchRoadmap(slug!),
    enabled: !!slug,
  });
  
  // Fetch user progress
  const { data: progressData } = useQuery({
    queryKey: ['roadmap-progress', slug],
    queryFn: () => careersApi.getRoadmapProgress(slug!),
    enabled: !!slug,
  });
  
  const roadmap = data?.data;
  const userProgress = progressData?.data;
  
  // ... rest of component ...
  
  // Update StageCard call
  {roadmap.stages.map((stage, index) => (
    <StageCard 
      key={stage.id} 
      stage={stage} 
      colorHex={roadmap.color_hex}
      isLast={index === roadmap.stages.length - 1}
      userProgress={userProgress}
    />
  ))}
}
```

---

## 📊 DATA MIGRATION

### Script: Link Simulations to Existing Milestones

```python
# backend/api/careers/management/commands/link_simulations_to_milestones.py

from django.core.management.base import BaseCommand
from api.careers.models import RoadmapMilestone
from api.simulations.models import SimulationTemplate
from api.courses.models import Course

class Command(BaseCommand):
    help = 'Link simulations to roadmap milestones based on domain and difficulty'
    
    def add_arguments(self, parser):
        parser.add_argument('--domain', type=str, help='Filter by domain slug')
    
    def handle(self, *args, **kwargs):
        domain_slug = kwargs.get('domain')
        
        # Get milestones without simulations
        milestones = RoadmapMilestone.objects.filter(
            simulation__isnull=True,
            course__isnull=False
        )
        
        if domain_slug:
            milestones = milestones.filter(
                course__category__domain__slug=domain_slug
            )
        
        self.stdout.write(f'Found {milestones.count()} milestones to process')
        
        for milestone in milestones:
            if not milestone.course:
                continue
            
            # Find matching simulation
            try:
                sim = SimulationTemplate.objects.filter(
                    domain=milestone.course.category.domain,
                    difficulty=milestone.course.difficulty,
                    is_active=True
                ).first()
                
                if sim:
                    milestone.simulation = sim
                    milestone.milestone_type = 'both'  # Course + Simulation
                    milestone.save()
                    
                    self.stdout.write(
                        f"Linked '{sim.title}' to milestone '{milestone.title}'"
                    )
            except Exception as e:
                self.stderr.write(f"Error processing milestone {milestone.id}: {e}")
        
        self.stdout.write(self.style.SUCCESS('Linking complete!'))
```

**Run the migration:**

```bash
python manage.py link_simulations_to_milestones
python manage.py link_simulations_to_milestones --domain=marketing
```

---

## 🧪 TESTING

### Test Cases

1. **Simulation Milestone Display**
   - [ ] Simulation milestones show with 🎮 icon
   - [ ] Simulation title and description display
   - [ ] Link to simulation works correctly

2. **Progress Tracking**
   - [ ] Progress bar updates when simulation completed
   - [ ] Stage progress calculates correctly
   - [ ] Roadmap progress calculates correctly

3. **Milestone Completion**
   - [ ] 'both' type requires course AND simulation
   - [ ] 'simulation' type only requires simulation
   - [ ] XP awarded correctly

4. **API Endpoints**
   - [ ] `/milestones/{id}/progress/` returns correct progress
   - [ ] `/stages/{id}/progress/` returns correct progress
   - [ ] `/roadmaps/{slug}/progress/` returns correct progress

---

## 📋 IMPLEMENTATION CHECKLIST

### Phase 1: Backend (Week 1)
- [ ] Update RoadmapMilestoneSerializer
- [ ] Create RoadmapProgressService
- [ ] Add progress API endpoints
- [ ] Create migration script
- [ ] Run migration script
- [ ] Test API endpoints

### Phase 2: Frontend (Week 2)
- [ ] Update MilestoneCard component
- [ ] Add progress visualization
- [ ] Update StageCard with progress
- [ ] Add progress fetching
- [ ] Test UI components

### Phase 3: Integration Testing (Week 3)
- [ ] Test simulation milestones
- [ ] Test progress tracking
- [ ] Test completion flow
- [ ] Performance testing
- [ ] Accessibility testing

---

## 📈 SUCCESS METRICS

- [ ] 50% of roadmap milestones have simulation checkpoints
- [ ] 25% of roadmap completions include simulation milestones
- [ ] User satisfaction score > 4.0 for roadmap experience
- [ ] 20% increase in simulation completion rate
- [ ] 15% increase in roadmap completion rate

---

## 🔄 FUTURE ENHANCEMENTS

1. **Simulation Difficulty Gating** - Require specific difficulty level
2. **Simulation Score Requirements** - Minimum score for milestone completion
3. **Simulation Analytics** - Track which simulations users complete
4. **AI-Powered Milestones** - Generate simulation milestones based on user progress
5. **Social Milestones** - Compare progress with peers