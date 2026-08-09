# USAM — Master Implementation Plan

> Final production upgrade plan for Cline to execute. Each phase is self-contained with specific files, changes, and acceptance criteria.

---

## Project Context

- **Stack**: Django 5.2 + DRF backend, React 18 + TypeScript + Vite frontend
- **i18n**: i18next (fallback: Arabic), all user-visible text must use `t()` keys
- **Animation**: framer-motion already integrated
- **Styling**: Tailwind CSS with custom design tokens in `tailwind.config.ts`
- **Server**: Ubuntu, systemd service `eusam-backend.service`, Nginx, Redis, PostgreSQL
- **Deploy path**: `/home/ubuntu/.openclaw/workspace-architect/E-USAM/`

---

## Completed Phases (DO NOT REDO)

### Phase 2: Critical Fixes ✅
- Course cache key includes page_size, lang, user identity
- Category filter uses Q objects for parent + subcategory courses
- Cache invalidation signal on Course save/delete
- MyCareerPath useQuery fixed

### Phase 4: Favicon & Branding ✅
- SVG favicon with USAM branding (`frontend/public/favicon.svg`)
- Logo with actual colors + dark mode CSS media query (`frontend/public/logo.svg`)
- Navbar uses `<img src="/logo.svg">` instead of text

### Phase 6 (Partial): i18n ✅
- Footer fully translated
- Landing testimonials bilingual
- Course card badges (Featured, difficulty, pricing) translated
- CourseDetail card type labels use i18n
- FAQ page with full bilingual translations
- Navigation structure updated per spec

---

## Phase 5: Smart Learning Assistant (Masar Enhancement)

### Current State
- `WelcomeAssistant.tsx` — floating widget that shows marketing messages from `/marketing/welcome/`
- `AICoach.tsx` — full-page AI chat at `/ai-coach`
- `MasarIcon.tsx` — SVG icon component

### Required Changes

#### 5.1 Contextual Floating Assistant
**File**: `frontend/src/components/SmartAssistant.tsx` (new)

Create a contextual companion that appears based on user behavior:
- Shows after 30s on course detail page: "Need help choosing? I can recommend based on your goals"
- Shows on first visit to dashboard: "Welcome back! You have X courses in progress"
- Shows after completing a card: "Great work! Want to try a challenge card next?"
- Never shows if dismissed in last 24h (localStorage)
- Position: bottom-right, above footer
- Design: glass card with Masar icon, short message, dismiss X, optional CTA button

```tsx
// Triggers based on route + user state
interface AssistantTrigger {
  route: string | RegExp;
  condition: (ctx: { user: User; enrollment?: Enrollment }) => boolean;
  messageKey: string; // i18n key
  ctaKey?: string;
  ctaAction?: () => void;
  delay: number; // ms before showing
}
```

#### 5.2 Replace WelcomeAssistant
- Remove `WelcomeAssistant.tsx` usage from `App.tsx`
- Replace with `SmartAssistant` that uses the same `/marketing/welcome/` endpoint but with contextual logic
- Keep the dismiss/localStorage pattern from WelcomeAssistant

#### 5.3 Translation Keys
Add to `en.json` and `ar.json`:
```json
"assistant": {
  "courseRecommend": "Need help choosing? I can recommend courses based on your goals.",
  "welcomeBack": "Welcome back! You have {{count}} courses in progress.",
  "cardComplete": "Great work! Want to try a challenge card next?",
  "explore": "Explore with Masar",
  "dismiss": "Not now"
}
```

---

## Phase 7: Reference Analysis (Arabic UX)

### Study: claude.nagdy.me/ar/ Patterns
Apply these Arabic-first UX principles:

#### 7.1 RTL Improvements
**Files**: All components using directional styles

- Replace all `ml-*` / `mr-*` with `ms-*` / `me-*` (logical properties)
- Replace `left-*` / `right-*` in absolute positioning with `start-*` / `end-*`
- Ensure all arrow icons flip in RTL (add `rtl:rotate-180` class)
- Check `flex-row` doesn't break in RTL (use `gap` instead of margin for spacing)

**Audit command**:
```bash
grep -rn "ml-\|mr-\|left-\|right-" frontend/src/components/ frontend/src/pages/ --include="*.tsx" | grep -v "node_modules"
```

#### 7.2 Arabic Typography
**File**: `frontend/src/index.css` or `tailwind.config.ts`

```css
[dir="rtl"] {
  font-family: 'IBM Plex Sans Arabic', 'Noto Sans Arabic', sans-serif;
  letter-spacing: 0 !important; /* Arabic doesn't use letter-spacing */
}

[dir="rtl"] .tracking-tight,
[dir="rtl"] .tracking-wider,
[dir="rtl"] .tracking-widest {
  letter-spacing: 0;
}
```

Add font import to `index.html`:
```html
<link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Sans+Arabic:wght@300;400;500;600;700&display=swap" rel="stylesheet">
```

#### 7.3 RTL-Aware Animations
**File**: `frontend/src/pages/Landing.tsx`

- `RevealSlide` direction should auto-flip based on `i18n.language`
- Parallax scroll indicator should work in both directions

---

## Phase 8: Motion Design

### Current State
Already has: Reveal, RevealScale, RevealSlide, FloatingOrbs, useCountUp, parallax hero, AnimatePresence on mobile menu, spring-based nav indicator.

### Enhancements

#### 8.1 Page Transitions
**File**: `frontend/src/App.tsx`

Wrap `<Routes>` with AnimatePresence and add page transition:
```tsx
import { useLocation } from 'react-router-dom';

function AnimatedRoutes() {
  const location = useLocation();
  return (
    <AnimatePresence mode="wait">
      <motion.div
        key={location.pathname}
        initial={{ opacity: 0, y: 8 }}
        animate={{ opacity: 1, y: 0 }}
        exit={{ opacity: 0, y: -8 }}
        transition={{ duration: 0.2, ease: [0.22, 1, 0.36, 1] }}
      >
        <Routes location={location}>
          {/* existing routes */}
        </Routes>
      </motion.div>
    </AnimatePresence>
  );
}
```

#### 8.2 Staggered List Animations
**File**: `frontend/src/pages/CourseCatalog.tsx`, `MyLearning.tsx`

Add stagger animation to course grid items:
```tsx
const container = {
  hidden: {},
  show: { transition: { staggerChildren: 0.06 } }
};
const item = {
  hidden: { opacity: 0, y: 20 },
  show: { opacity: 1, y: 0, transition: { duration: 0.4, ease: [0.22, 1, 0.36, 1] } }
};
```

#### 8.3 Micro-interactions
**Files**: Button components, cards

- Button press: `whileTap={{ scale: 0.97 }}`
- Card hover lift: already done on landing, apply to CourseCatalog cards
- Tab switching: layoutId animation (already on navbar, apply to course detail tabs)

#### 8.4 Skeleton Loading States
**File**: `frontend/src/components/SkeletonCard.tsx` (new)

Create a shimmer skeleton that matches CourseCard dimensions:
```tsx
function SkeletonCard() {
  return (
    <div className="bg-card rounded-2xl border border-border/60 overflow-hidden animate-pulse">
      <div className="aspect-[16/10] bg-muted" />
      <div className="p-5 space-y-3">
        <div className="h-3 bg-muted rounded w-1/4" />
        <div className="h-4 bg-muted rounded w-3/4" />
        <div className="h-3 bg-muted rounded w-1/2" />
      </div>
    </div>
  );
}
```

---

## Phase 9: Icons & Visual Identity

### 9.1 Animated Category Icons
**File**: `frontend/src/components/CategoryIcon.tsx` (new)

Replace static SVG icons in the landing categories section with animated variants:

```tsx
import { motion } from 'framer-motion';

const iconVariants = {
  rest: { scale: 1, rotate: 0 },
  hover: { scale: 1.15, rotate: [0, -5, 5, 0], transition: { duration: 0.4 } }
};

export function CategoryIcon({ type, className }: { type: string; className?: string }) {
  const Icon = iconMap[type] || DefaultIcon;
  return (
    <motion.div variants={iconVariants} initial="rest" whileHover="hover" className={className}>
      <Icon />
    </motion.div>
  );
}
```

Map each category slug to a unique icon with a color accent.

### 9.2 Loading States
Replace the generic `LoadingSpinner` with a branded USAM logo pulse:
**File**: `frontend/src/components/LoadingSpinner.tsx`

```tsx
<motion.div
  animate={{ opacity: [0.4, 1, 0.4], scale: [0.95, 1, 0.95] }}
  transition={{ duration: 1.5, repeat: Infinity, ease: 'easeInOut' }}
>
  <img src="/logo.svg" alt="" className="h-10 w-auto" />
</motion.div>
```

---

## Phase 10: Typography & Cards

### 10.1 Typography Scale
**File**: `frontend/src/index.css`

Add consistent typography classes:
```css
.heading-xl { @apply text-4xl md:text-5xl lg:text-6xl font-bold leading-[1.08] tracking-tight; }
.heading-lg { @apply text-3xl md:text-[2.5rem] font-bold leading-tight; }
.heading-md { @apply text-2xl md:text-3xl font-bold leading-tight; }
.heading-sm { @apply text-xl font-bold; }
.body-lg { @apply text-lg leading-relaxed; }
.body-md { @apply text-base leading-relaxed; }
.body-sm { @apply text-sm leading-relaxed; }
.caption { @apply text-xs font-medium text-muted-foreground; }
```

### 10.2 Card System
**File**: `frontend/src/index.css`

```css
.card-interactive {
  @apply bg-card rounded-2xl border border-border/60 dark:border-white/8
    transition-all duration-300 hover:border-primary/20 hover:shadow-xl
    hover:shadow-primary/5 hover:-translate-y-1;
}

.card-glass {
  @apply bg-card/80 backdrop-blur-xl border border-border/80
    dark:border-white/10 rounded-2xl shadow-xl shadow-black/5;
}
```

### 10.3 Consistent Spacing
Apply to all section headers across pages:
- Badge (uppercase label): `text-xs font-semibold text-primary uppercase tracking-[0.2em] mb-4`
- Title: heading-lg class
- Subtitle: `text-muted-foreground max-w-md mx-auto mt-2`
- Section padding: `py-24 md:py-32` (standard), `py-28 md:py-36` (spacious)

---

## Phase 11: Performance Optimization

### 11.1 Image Optimization
**File**: `backend/api/courses/models.py`

Ensure django-imagekit processors are applied to course thumbnails:
```python
from imagekit.models import ImageSpecField
from imagekit.processors import ResizeToFill, SmartResize

class Course(models.Model):
    thumbnail = models.ImageField(upload_to='courses/thumbnails/', blank=True)
    thumbnail_sm = ImageSpecField(source='thumbnail', processors=[SmartResize(400, 250)], format='WEBP', options={'quality': 80})
    thumbnail_md = ImageSpecField(source='thumbnail', processors=[SmartResize(800, 500)], format='WEBP', options={'quality': 85})
```

Update serializer to include `thumbnail_sm` and `thumbnail_md` URLs.

### 11.2 Bundle Splitting
**File**: `frontend/vite.config.ts`

Already has vendor chunking. Verify these chunks are separate:
- `react-vendor` (react, react-dom, react-router)
- `query-vendor` (tanstack/react-query)
- `ui-vendor` (radix, shadcn components)
- `framer-motion` (animation library)

Add if missing:
```ts
manualChunks: {
  'react-vendor': ['react', 'react-dom', 'react-router-dom'],
  'query-vendor': ['@tanstack/react-query'],
  'motion-vendor': ['framer-motion'],
}
```

### 11.3 Lazy Loading Below-Fold
**File**: `frontend/src/pages/Landing.tsx`

The landing page sections below the fold (stats, how-it-works, features, categories, courses, testimonials, CTA) are already using `whileInView` which prevents animation computation until visible. 

Add `loading="lazy"` to all course thumbnail `<img>` tags (already done).

### 11.4 Service Worker / PWA
**File**: `frontend/src/components/PWAPrompt.tsx` (already exists)

Verify the service worker caches:
- Static assets (JS, CSS, fonts)
- Course thumbnails (stale-while-revalidate)
- API responses (network-first with 5s timeout fallback to cache)

### 11.5 Preload Critical Assets
**File**: `frontend/index.html`

```html
<link rel="preload" href="/logo.svg" as="image" />
<link rel="preconnect" href="https://fonts.googleapis.com" />
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
```

---

## Remaining i18n Gaps (from audit)

### Files needing `t()` conversion:

1. **`About.tsx`** — Uses inline `isAr ? arabic : english` pattern. Convert to proper `t()` keys.
2. **`Contact.tsx`** — Same pattern as About. Convert to `t()` keys.
3. **`MyLearning.tsx` line 60** — Hardcoded fallback `'Learner'`. Use `t('common.learner')`.
4. **`CourseDetail.tsx` line 112** — SEO description uses template literal. Use `t('courseDetail.seoDesc', { title: course.title })`.

---

## Navigation Spec (ENFORCED)

### Public (unauthenticated):
- Home (`/`)
- About (`/about`)
- Categories (`/courses`)
- FAQ (`/faq`)
- Contact (`/contact`)
- Auth buttons: Sign In | Get Started

### Authenticated:
- Dashboard (`/dashboard`)
- My Learning (`/my-learning`)
- Courses (`/courses`)
- AI Assistant / Masar (`/ai-coach`)
- Certificates (`/certificates`)
- Profile link + Logout button

### Removed (confirm not in nav):
- Events (never existed)
- Pricing (route exists but not in nav)
- Leaderboard (route exists but not in nav)
- Notifications (route exists but not in nav)
- Careers (route exists but not in nav)

---

## Deploy Commands

After all changes:
```bash
# On the server
cd /home/ubuntu/.openclaw/workspace-architect/E-USAM
git pull origin main
cd frontend && npm run build
sudo cp -r dist/* /var/www/eusam/
cd ../backend && source ~/.virtualenvs/django-app/bin/activate
python manage.py collectstatic --noinput
sudo systemctl restart eusam-backend
sudo systemctl reload nginx
echo "✅ Deployed!"
```

---

## Priority Order

1. ~~Phase 7.1 (RTL logical properties)~~ ✅ DONE
2. ~~Phase 5 (Smart Assistant)~~ ✅ DONE
3. ~~Phase 9.2 (Branded loading spinner)~~ ✅ DONE
4. Phase 7.2 (Arabic font) — quick, high visual impact
5. Phase 8.1-8.3 (Motion enhancements) — polish
6. Phase 10.1-10.2 (Typography/card system) — consistency
7. Phase 9.1 (Animated category icons) — nice-to-have
8. Phase 11 (Performance) — optimization
9. i18n gaps (About, Contact) — cleanup

---

## Acceptance Criteria

- [ ] All pages render in Arabic with proper RTL layout
- [ ] No hardcoded English strings visible to users
- [ ] Page transitions are smooth (no flash of unstyled content)
- [ ] Lighthouse score > 90 (Performance, Accessibility)
- [ ] Mobile responsive: all pages work at 320px width
- [ ] Dark mode: all pages have proper contrast
- [ ] Build passes with zero TypeScript errors
- [ ] No console errors in production build
