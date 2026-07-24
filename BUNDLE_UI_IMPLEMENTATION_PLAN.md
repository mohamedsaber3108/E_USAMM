# Bundle UI Implementation Plan

## Overview
This document outlines the implementation plan for showing simulations within course bundles on the E-USAM platform.

## Current State Analysis

### Backend Status ✅
- **Bundle Model**: Already has `simulations` ManyToMany field
- **BundleSerializer**: Already includes simulations in both list and detail views
- **UserBundle**: Already tracks simulation completion with `completed_simulations` JSON field
- **Views**: Already have simulation completion endpoints (`complete_simulation` action)

### Frontend Status ✅
- **BundleDetail.tsx**: Updated with tabbed interface for courses and simulations
- **Bundles.tsx**: Updated to show simulation count in bundle cards
- **API Types**: Updated with `SimulationInBundle` interface

## UI Component Tree

```
BundleDetailPage
├── HeroSection
│   ├── BundleTitle
│   ├── BundleDescription
│   ├── BundleStats (courses, simulations, hours)
│   └── ProgressTracker (if enrolled)
├── BundleContentTabs
│   ├── CoursesTab
│   │   └── CourseCard (xN)
│   ├── SimulationsTab (if simulations exist)
│   │   └── SimulationCard (xN)
│   └── LearningPathTab
│       └── BundleLearningPath
└── BundleProgress (if enrolled)

BundleCard (Catalog View)
├── BundleImage
├── BundleTitle
├── BundleStats
│   ├── CourseCount
│   ├── SimulationCount (NEW)
│   └── EstimatedHours
└── BundlePrice
```

## File Changes

### Backend (No Changes Required)
The backend already has full simulation support:
- `backend/api/bundles/models.py` - Bundle.simulations ManyToMany field exists
- `backend/api/bundles/serializers.py` - Simulations included in BundleDetailSerializer
- `backend/api/bundles/views.py` - Simulation completion tracking endpoints

### Frontend Changes

#### 1. `frontend/src/api/index.ts`
**Changes**: Added `SimulationInBundle` interface
```typescript
export interface SimulationInBundle {
  id: number;
  slug: string;
  title: string;
  title_ar: string;
  thumbnail: string | null;
  difficulty: string;
  experience_type: string;
  estimated_minutes: number;
  xp_reward: number;
  is_completed?: boolean;
  score?: number;
}

export interface CourseBundle {
  // ... existing fields
  simulations?: SimulationInBundle[];
  simulation_count?: number;
  // ... existing fields
}
```

#### 2. `frontend/src/pages/Bundles.tsx`
**Changes**: 
- Added `Gamepad2` icon import
- Added simulation count display in BundleCard meta info

```tsx
{bundle.simulation_count && bundle.simulation_count > 0 && (
  <span className="inline-flex items-center gap-1">
    <Gamepad2 className="w-3.5 h-3.5" />
    {t('bundles.card.simulations', { count: bundle.simulation_count })}
  </span>
)}
```

#### 3. `frontend/src/pages/BundleDetail.tsx`
**Changes**:
- Added `Tabs` component import
- Added `Gamepad2` icon import
- Replaced courses list with tabbed interface
- Added Simulations tab with SimulationCard components

**New UI Structure**:
```tsx
<Tabs defaultValue="courses">
  <TabsList>
    <TabsTrigger value="courses">
      <BookOpen className="w-4 h-4" />
      {t('bundles.courses')} ({bundle.courses.length})
    </TabsTrigger>
    {bundle.simulations && bundle.simulations.length > 0 && (
      <TabsTrigger value="simulations">
        <Gamepad2 className="w-4 h-4" />
        {t('bundles.simulations')} ({bundle.simulations.length})
      </TabsTrigger>
    )}
  </TabsList>
  
  <TabsContent value="courses">
    {/* Course cards */}
  </TabsContent>
  
  <TabsContent value="simulations">
    {/* Simulation cards */}
  </TabsContent>
</Tabs>
```

## API Changes (None Required)

The existing API already provides simulation data:
- `GET /api/v1/bundles/{id}/` - Returns bundle with simulations
- `GET /api/v1/bundles/` - Returns bundles with simulation counts

## Testing Checklist

### Backend Testing
- [x] Verify Bundle model has simulations ManyToMany field
- [x] Verify BundleSerializer includes simulations
- [x] Verify UserBundleSerializer tracks simulation completion
- [x] Test API endpoint `/api/v1/bundles/{id}/` includes simulations

### Frontend Testing
- [ ] Verify bundle card shows simulation count
- [ ] Verify bundle detail page has simulation tab
- [ ] Verify simulation cards display correctly
- [ ] Verify simulation progress tracking works
- [ ] Verify "Start Simulation" CTA works from bundle page
- [ ] Test responsive design on mobile

## Translation Keys Needed

Add to `frontend/src/i18n/en.json`:
```json
{
  "bundles": {
    "simulations": "Simulations",
    "bundleContent": "Bundle Content",
    "startSimulation": "Start Simulation",
    "completedBadge": "Completed",
    "completed": "Completed"
  }
}
```

Add to `frontend/src/i18n/ar.json`:
```json
{
  "bundles": {
    "simulations": "محاكاة",
    "bundleContent": "محتوى الحزمة",
    "startSimulation": "بدء المحاكاة",
    "completedBadge": "مكتمل",
    "completed": "مكتمل"
  }
}
```

## Estimated Effort

| Task | Time |
|------|------|
| Backend verification | 15 minutes |
| Frontend component updates | 30 minutes |
| Testing | 30 minutes |
| Documentation | 15 minutes |
| **Total** | **1.5 hours** |

## Implementation Status

- [x] Backend verification complete
- [x] BundleDetail.tsx updated with tabbed interface
- [x] Bundles.tsx updated with simulation count
- [x] API types updated
- [ ] Translation keys added
- [ ] Testing completed
- [ ] Documentation finalized

## Next Steps

1. Add translation keys for simulations
2. Test the implementation with real data
3. Verify responsive design on mobile devices
4. Test simulation progress tracking
5. Deploy to production