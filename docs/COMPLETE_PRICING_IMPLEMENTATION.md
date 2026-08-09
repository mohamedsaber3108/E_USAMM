# 🎯 Complete Pricing System Implementation

## **Current Status:**

### ✅ **Completed:**
1. Logo visibility fix (theme-adaptive logos)
2. Navigation animations (enhanced)
3. Footer & loading screens fixed
4. Database models updated (pricing fields added)
5. Migration file created (needs dependency fix)

### ⚠️ **Blocking Issue:**
**Migration Dependency Error:**
```
Migration gamification.0005_add_badge_rarity dependencies reference nonexistent parent node ('gamification', '0004_weeklygoal')
```

**Fix Required:**
```bash
# Find actual latest migration
python manage.py showmigrations courses | tail -5

# Update 0099_add_bundle_pricing.py line 10:
dependencies = [
    ('courses', 'ACTUAL_LATEST_MIGRATION_HERE'),
]
```

---

## **🚀 Complete Implementation Checklist**

### **Phase 1: Fix Migration** ⚠️ **URGENT**
- [ ] Identify actual latest courses migration
- [ ] Update `0099_add_bundle_pricing.py` dependency
- [ ] Run `python manage.py migrate`
- [ ] Verify pricing fields exist

### **Phase 2: Backend API**
- [ ] Create `backend/api/courses/views_pricing.py`
  - CoursePricingViewSet
  - BundlePricingViewSet  
  - BulkPricingUpdateView
- [ ] Update `backend/api/courses/urls.py`
  - `/api/v1/courses/<id>/pricing/`
  - `/api/v1/bundles/<id>/pricing/`
  - `/api/v1/admin/pricing/bulk-update/`
- [ ] Create `backend/api/courses/serializers_pricing.py` ✅ **DONE**

### **Phase 3: Admin Pricing Management**
- [ ] Update `backend/api/courses/admin.py`
  - Add pricing fields to Course admin
  - Add pricing fields to Bundle admin
  - Create bulk pricing action
- [ ] Test in Django admin panel

### **Phase 4: Frontend Pricing Page**
- [ ] Create `frontend/src/pages/PricingPage.tsx`
- [ ] Create `frontend/src/components/PricingCard.tsx`
- [ ] Add route to `frontend/src/App.tsx`
- [ ] Add "Pricing" to Navbar

### **Phase 5: Integration**
- [ ] Update `frontend/src/components/CourseCard.tsx`
  - Show price badge
  - Format currency
- [ ] Update `frontend/src/components/BundleCard.tsx`
  - Show price badge
  - Show savings
- [ ] Add API hooks `frontend/src/hooks/usePricing.ts`

### **Phase 6: Testing & Deployment**
- [ ] Test all pricing operations
- [ ] Verify real-time sync
- [ ] Deploy to production
- [ ] Test on live site

---

## **📝 Detailed Implementation**

### **1. Fix Migration Dependency**

**File:** `backend/api/courses/migrations/0099_add_bundle_pricing.py`

**Current (Line 10):**
```python
dependencies = [
    ('courses', '0098_auto_20240720_0000'),  # Wrong!
]
```

**Fix:**
```bash
# Find latest migration
python manage.py showmigrations courses | grep "\[X\]" | tail -1

# Example output: [X] 0091_some_migration
# Update line 10 to:
dependencies = [
    ('courses', '0091_some_migration'),  # Use actual latest
]
```

---

### **2. Backend API Views**

**File:** `backend/api/courses/views_pricing.py` (NEW)

```python
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAdminUser, IsAuthenticated
from django.shortcuts import get_object_or_404
from .models import Course, CourseBundle
from .serializers_pricing import (
    CoursePricingSerializer,
    BundlePricingSerializer,
    PricingUpdateSerializer,
    BulkPricingUpdateSerializer
)


class CoursePricingViewSet(viewsets.ReadOnlyModelViewSet):
    """Public pricing information for courses"""
    queryset = Course.objects.filter(status='published')
    serializer_class = CoursePricingSerializer
    permission_classes = [IsAuthenticated]

    @action(detail=True, methods=['patch'], permission_classes=[IsAdminUser])
    def update_pricing(self, request, pk=None):
        """Update course pricing (admin only)"""
        course = self.get_object()
        serializer = PricingUpdateSerializer(data=request.data)

        if serializer.is_valid():
            for key, value in serializer.validated_data.items():
                setattr(course, key, value)
            course.save()

            return Response(CoursePricingSerializer(course).data)

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class BundlePricingViewSet(viewsets.ReadOnlyModelViewSet):
    """Public pricing information for bundles"""
    queryset = CourseBundle.objects.filter(is_active=True, is_official=True)
    serializer_class = BundlePricingSerializer
    permission_classes = [IsAuthenticated]

    @action(detail=True, methods=['patch'], permission_classes=[IsAdminUser])
    def update_pricing(self, request, pk=None):
        """Update bundle pricing (admin only)"""
        bundle = self.get_object()
        serializer = PricingUpdateSerializer(data=request.data)

        if serializer.is_valid():
            for key, value in serializer.validated_data.items():
                setattr(bundle, key, value)
            bundle.save()

            return Response(BundlePricingSerializer(bundle).data)

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class BulkPricingUpdateView(viewsets.ViewSet):
    """Bulk pricing updates (admin only)"""
    permission_classes = [IsAdminUser]

    def create(self, request):
        """Bulk update pricing for multiple items"""
        serializer = BulkPricingUpdateSerializer(data=request.data)

        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        data = serializer.validated_data
        item_type = data['item_type']
        item_ids = data['item_ids']

        # Select model
        Model = Course if item_type == 'course' else CourseBundle
        items = Model.objects.filter(id__in=item_ids)

        # Update pricing
        update_fields = {}
        if 'pricing_type' in data:
            update_fields['pricing_type'] = data['pricing_type']
        if 'price' in data:
            update_fields['price'] = data['price']
        if 'currency' in data:
            update_fields['currency'] = data['currency']

        updated_count = items.update(**update_fields)

        return Response({
            'success': True,
            'updated_count': updated_count,
            'item_type': item_type
        })
```

---

### **3. Update URLs**

**File:** `backend/api/courses/urls.py`

Add these routes:
```python
from .views_pricing import CoursePricingViewSet, BundlePricingViewSet, BulkPricingUpdateView

router.register(r'courses/pricing', CoursePricingViewSet, basename='course-pricing')
router.register(r'bundles/pricing', BundlePricingViewSet, basename='bundle-pricing')
router.register(r'admin/pricing/bulk', BulkPricingUpdateView, basename='bulk-pricing')
```

---

### **4. Update Admin**

**File:** `backend/api/courses/admin.py`

Add to `CourseAdmin`:
```python
list_display = [..., 'pricing_type', 'price', 'currency']
list_filter = [..., 'pricing_type', 'currency']
fieldsets = [
    (...),
    ('Pricing', {
        'fields': ('pricing_type', 'price', 'currency')
    }),
]

@admin.action(description='Set as Free')
def make_free(self, request, queryset):
    queryset.update(pricing_type='free', price=0)

@admin.action(description='Set as Paid')
def make_paid(self, request, queryset):
    # Open form to set price
    pass

actions = [..., make_free, make_paid]
```

---

## **🎨 Frontend Implementation**

### **5. Pricing Page**

**File:** `frontend/src/pages/PricingPage.tsx` (NEW)

[Full React component - too long for here, will create separately]

### **6. Pricing Card Component**

**File:** `frontend/src/components/PricingCard.tsx` (NEW)

[Full component - will create separately]

### **7. Update Navbar**

**File:** `frontend/src/components/Navbar.tsx`

Add to navigation links:
```typescript
{
  to: '/pricing',
  label: t('nav.pricing'),
  show: true,
  icon: DollarSign
}
```

---

## **🔧 Quick Fix Commands**

### **On Server:**

```bash
# 1. Find latest migration
cd ~/.openclaw/workspace-architect/E-USAM/backend
python manage.py showmigrations courses | grep "\[X\]" | tail -1

# 2. Edit migration file (replace 0098_auto_20240720_0000 with actual)
nano api/courses/migrations/0099_add_bundle_pricing.py

# 3. Run migration
python manage.py migrate

# 4. Verify fields
python manage.py shell -c "from api.courses.models import Course; c = Course.objects.first(); print(hasattr(c, 'currency'))"

# 5. Pull new code when ready
git pull origin main
bash deploy.sh
```

---

## **✅ Success Criteria**

- [ ] Migration runs without errors
- [ ] Currency field exists on Course
- [ ] Pricing fields exist on CourseBundle
- [ ] API endpoints accessible
- [ ] Admin can update prices
- [ ] Pricing page displays correctly
- [ ] Prices show on course/bundle cards
- [ ] Changes sync instantly

---

## **📊 Priority Order**

1. **URGENT:** Fix migration dependency
2. **HIGH:** Complete backend API
3. **HIGH:** Update admin interface
4. **MEDIUM:** Create pricing page
5. **MEDIUM:** Update course/bundle cards
6. **LOW:** Polish and optimization

---

**Next Immediate Step:**  
Run `python manage.py showmigrations courses | tail -10` and share the output!
