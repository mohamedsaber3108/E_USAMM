# E-USAM Admin Control Center - Implementation Roadmap

## ✅ Phase 1: Core Infrastructure (COMPLETED)

### What's Built
1. **AdminLayout** (`frontend/src/pages/admin/AdminLayout.tsx`)
   - Professional sidebar navigation with 11 sections
   - Mobile responsive (slide-out sidebar)
   - User profile display with logout
   - Dark mode support
   - Permission guard (redirects non-staff users)

2. **AdminDashboardV2** (`frontend/src/pages/admin/AdminDashboardV2.tsx`)
   - Real API integration (not fake data)
   - Animated stat cards with gradient accents
   - User growth area chart (last 30 days)
   - Top courses performance bar chart + table
   - Platform health metrics
   - Quick stats bar (online now, new today, XP, enrollments)
   - System status indicator with live pulse
   - Refresh button for manual data reload

### Backend APIs Connected
✅ `GET /api/v1/analytics/overview/` - Platform metrics  
✅ `GET /api/v1/analytics/users/?period=month` - User growth data  
✅ `GET /api/v1/analytics/courses/?limit=10&sort_by=enrollments` - Course performance  

### Routes Added
- `/admin` → New admin control center
- `/admin/simulations/generate` → AI simulation generator
- `/admin/challenges` → Challenge management
- `/admin-old` → Legacy dashboard (temporary, will remove)

---

## 🚧 Phase 2: Platform Management (NEXT)

### 2.1 Users Management
**Page**: `/admin/users`

**Features Needed**:
- [ ] User list table with search & filters
- [ ] Pagination (50 users per page)
- [ ] Bulk actions (activate/deactivate, export)
- [ ] User detail view (modal or side panel)
- [ ] Edit user (email, name, role, status)
- [ ] Delete user (with confirmation)
- [ ] User activity history
- [ ] XP adjustment tool
- [ ] Reset password link

**Backend APIs to Use**:
- `GET /api/v1/analytics/users/list/?search=&role=&limit=50` (already exists)
- `PATCH /api/v1/users/{id}/` (need to verify admin permissions)
- `DELETE /api/v1/users/{id}/` (need to create)
- `GET /api/v1/users/{id}/activity/` (may need to create)

### 2.2 Courses Management
**Page**: `/admin/courses`

**Features Needed**:
- [ ] Course list with search, filters (category, difficulty, status)
- [ ] Create course (manual or AI-assisted)
- [ ] Edit course (title, description, category, difficulty, pricing)
- [ ] Publish/Unpublish toggle
- [ ] Delete course (with warning)
- [ ] Preview course
- [ ] Duplicate course
- [ ] Bulk publish/unpublish
- [ ] Export course data

**Backend APIs to Use**:
- `GET /api/v1/courses/` (ViewSet - already exists)
- `POST /api/v1/courses/` (create)
- `PATCH /api/v1/courses/{id}/` (update)
- `DELETE /api/v1/courses/{id}/` (delete)
- `POST /api/v1/courses/generate-ai/` (AI generation - exists)
- `POST /api/v1/courses/generate-ai/bulk/` (bulk generation - exists)

### 2.3 Bundles Management
**Page**: `/admin/bundles`

**Features**: Similar to courses but for bundles
- [ ] List, create, edit, delete bundles
- [ ] Add/remove courses from bundle
- [ ] Set bundle pricing & discount
- [ ] Publish/unpublish

**Backend APIs**:
- `GET /api/v1/bundles/` (check if admin endpoints exist)
- Need to verify bundle CRUD permissions

### 2.4 Categories & Domains
**Page**: `/admin/categories` or `/admin/settings` (as a sub-section)

**Features**:
- [ ] List all categories & domains
- [ ] Create new category/domain
- [ ] Edit category (name, description, icon)
- [ ] Delete category (with course reassignment warning)
- [ ] Reorder categories

**Backend APIs**:
- `GET /api/v1/categories/` (ViewSet - exists)
- `POST /api/v1/categories/`
- `PATCH /api/v1/categories/{id}/`
- `DELETE /api/v1/categories/{id}/`

---

## 🚧 Phase 3: AI Control Center

### 3.1 AI Workspace (Chat Interface)
**Page**: `/admin/ai-workspace`

**Backend API**: `POST /api/v1/admin/chat/` (✅ already exists!)

**Service**: `backend/services/admin_ai_service.py` (✅ exists)

**Features Needed**:
- [ ] Chat UI with message history
- [ ] Natural language course generation
  - "Create a course about React hooks"
  - "Generate a bundle with 5 Python courses"
  - "Expand course ID 42 to 30+ cards"
- [ ] Real-time generation progress
- [ ] Preview generated content before publishing
- [ ] Regenerate/refine content
- [ ] Conversation history persistence
- [ ] Example prompts/templates

**Implementation**:
1. Build ChatInterface component with:
   - Message list (user + AI responses)
   - Input field with suggestions
   - Streaming support (if backend supports)
   - Loading states during generation
2. Integrate with `/api/v1/admin/chat/`
3. Add action buttons in AI responses (e.g., "View Course", "Edit", "Publish")
4. Show generation status (generating → reviewing → ready)

### 3.2 Simulation Generator
**Page**: `/admin/simulations` (enhance existing `/admin/simulations/generate`)

**Backend API**: `POST /api/v1/simulations/admin/generate/` (✅ exists)

**Features**:
- [ ] List all simulations (templates + dynamic)
- [ ] Generate new simulation via AI
- [ ] Edit simulation scenarios
- [ ] Test simulation
- [ ] Publish/unpublish
- [ ] View simulation analytics

### 3.3 Content Quality Review
**Page**: `/admin/content-queue`

**Features**:
- [ ] List AI-generated content awaiting review
- [ ] Quality score display
- [ ] Preview content
- [ ] Approve/Reject/Request Changes
- [ ] Bulk approve
- [ ] Auto-publish if quality > threshold

**Backend APIs Needed**:
- `GET /api/v1/courses/?status=draft` (filter drafts)
- `POST /api/v1/courses/{id}/review/` (approve/reject)
- May need to integrate `backend/services/quality_assurance_service.py`

---

## 🚧 Phase 4: Analytics Dashboard

### 4.1 Enhanced Analytics
**Page**: `/admin/analytics`

**Current State**: Basic analytics on main dashboard  
**Upgrade Needed**: Dedicated analytics page

**Features**:
- [ ] User analytics
  - Signups over time (daily/weekly/monthly)
  - Active users trends
  - Retention cohort analysis
  - Geographic distribution (if available)
  - Device/platform breakdown
- [ ] Course analytics
  - Enrollment trends
  - Completion rates by course
  - Average time to complete
  - Drop-off points analysis
- [ ] Engagement analytics
  - Daily/weekly active users
  - Session duration
  - Most visited pages
  - XP earning trends
  - Badge earning trends
- [ ] Revenue analytics (if applicable)
  - Revenue over time
  - Top revenue-generating courses
  - Conversion rates
- [ ] Export reports (CSV, PDF)

**Backend APIs**:
- Extend existing analytics endpoints
- May need: `GET /api/v1/analytics/detailed/`
- Use `backend/services/analytics_service.py`

---

## 🚧 Phase 5: Gamification Control

### 5.1 Global Challenges Management
**Page**: `/admin/challenges` (✅ route exists, enhance page)

**Backend API**: `GET /POST /PATCH /DELETE /api/v1/gamification/admin/global-challenges/` (✅ exists!)

**Features**:
- [ ] List all global challenges
- [ ] Create new challenge
  - Challenge type (XP, completion, streak, custom)
  - Start/end dates & times
  - Timezone handling
  - Target (e.g., "Complete 5 courses", "Earn 1000 XP")
  - Rewards (XP, badges, certificates)
  - Eligibility (all users, specific cohorts)
- [ ] Edit/Delete challenges
- [ ] View challenge leaderboard
- [ ] View challenge participants & progress
- [ ] Send notifications about challenge
- [ ] Duplicate challenge (for seasonal repeats)

### 5.2 XP & Achievements Configuration
**Page**: `/admin/gamification` or `/admin/settings` (sub-section)

**Features**:
- [ ] XP rules configuration
  - XP per card completion
  - XP per course completion
  - XP per quiz pass
  - XP bonus rules
- [ ] Level thresholds
- [ ] Badge management
  - Create/edit/delete badges
  - Badge unlock conditions
  - Badge design (icon, color)
- [ ] Achievement tracking

**Backend APIs**:
- `GET /api/v1/gamification/badges/` (ViewSet - exists)
- Need admin CRUD endpoints for badges

### 5.3 Leaderboard Management
**Features**:
- [ ] View current leaderboard
- [ ] Configure leaderboard periods (weekly, monthly, all-time)
- [ ] Reset leaderboard
- [ ] Export leaderboard data

---

## 🚧 Phase 6: System Configuration

### 6.1 Platform Settings
**Page**: `/admin/settings`

**Features**:
- [ ] General settings
  - Platform name
  - Default language
  - Timezone
  - Maintenance mode toggle
- [ ] Feature flags
  - Guided tour (on/off)
  - AI Coach (on/off)
  - Simulations (on/off)
  - Career paths (on/off)
  - Certificates (on/off)
- [ ] AI model configuration
  - Primary AI model selection (Nova Lite, DeepSeek, Llama 4)
  - Quality gate threshold
  - Auto-publish toggle
  - Token limits
- [ ] Email settings
  - SMTP configuration
  - Email templates
  - Notification preferences
- [ ] Security settings
  - Session timeout
  - Password requirements
  - Two-factor authentication (if implemented)

**Backend APIs Needed**:
- `GET /api/v1/admin/settings/` (may need to create)
- `PATCH /api/v1/admin/settings/`
- Use `backend/services/admin_settings_service.py` (✅ exists!)

### 6.2 Notifications Management
**Page**: `/admin/notifications`

**Backend API**: `GET /POST /api/v1/notifications/` (✅ exists)

**Features**:
- [ ] Send notification to all users or specific groups
- [ ] Notification templates
- [ ] Schedule notifications
- [ ] View notification history
- [ ] Notification analytics (sent, delivered, read)

---

## 🚧 Phase 7: System Health & Operations

### 7.1 System Health Monitor
**Page**: `/admin/system-health`

**Features**:
- [ ] System status overview
  - Database connection
  - Redis connection (if used)
  - AWS Bedrock API status
  - Email service status
- [ ] Error logs viewer
  - Recent errors
  - Filter by severity
  - Search logs
- [ ] Background jobs monitor
  - Running jobs
  - Failed jobs
  - Job queue status
- [ ] Performance metrics
  - API response times
  - Database query performance
  - Memory usage
  - CPU usage

**Backend APIs Needed**:
- `GET /api/v1/admin/health/` (comprehensive health check)
- `GET /api/v1/admin/logs/` (error logs)
- `GET /api/v1/admin/jobs/` (background jobs)

### 7.2 Audit Logs
**Features**:
- [ ] Track all admin actions
  - Who did what, when
  - User created/edited/deleted
  - Course published/unpublished
  - Settings changed
- [ ] Filter & search audit logs
- [ ] Export audit trail

---

## Backend Services to Leverage

### ✅ Already Available
1. **admin_ai_service.py** - AI chat for course/bundle generation
2. **enhanced_course_generator.py** - Course generation logic
3. **simulation_ai_service.py** - Simulation generation
4. **quality_assurance_service.py** - Content QA
5. **analytics_service.py** - Platform analytics
6. **gamification_service.py** - XP/badges/challenges
7. **notification_service.py** - Notifications
8. **admin_settings_service.py** - Settings management

### Backend Endpoints Already Available
✅ Analytics:
- `/api/v1/analytics/overview/`
- `/api/v1/analytics/users/`
- `/api/v1/analytics/courses/`
- `/api/v1/analytics/users/list/`

✅ Admin AI:
- `/api/v1/admin/chat/`
- `/api/v1/admin/dashboard/`
- `/api/v1/admin/analytics/`

✅ Courses:
- `/api/v1/courses/` (ViewSet with CRUD)
- `/api/v1/courses/generate-ai/`
- `/api/v1/courses/generate-ai/bulk/`

✅ Gamification:
- `/api/v1/gamification/admin/global-challenges/` (ViewSet)
- `/api/v1/gamification/badges/` (ViewSet)
- `/api/v1/gamification/xp-history/`

✅ Simulations:
- `/api/v1/simulations/admin/generate/`

✅ Notifications:
- `/api/v1/notifications/` (ViewSet)

---

## Implementation Priority

### HIGH PRIORITY (Complete Next)
1. **AI Workspace** (Phase 3.1)
   - Backend already exists (`/api/v1/admin/chat/`)
   - Just need to build the UI
   - Biggest value-add for admins

2. **Users Management** (Phase 2.1)
   - Core admin functionality
   - Backend mostly exists

3. **Courses Management** (Phase 2.2)
   - Core admin functionality
   - Backend exists via ViewSet

### MEDIUM PRIORITY
4. **Content Queue** (Phase 3.3)
   - Important for quality control
5. **Enhanced Analytics** (Phase 4.1)
   - Extend current dashboard
6. **Challenges Management** (Phase 5.1)
   - Backend exists, enhance UI

### LOW PRIORITY (Nice to Have)
7. **System Health** (Phase 7.1)
8. **Audit Logs** (Phase 7.2)
9. **Advanced Settings** (Phase 6.1)

---

## Next Steps

To continue building:

1. **Run deployment**:
   ```bash
   cd /home/ubuntu/.openclaw/workspace-architect/E-USAM
   git pull
   cd frontend && npm run build
   sudo systemctl reload nginx
   ```

2. **Test new admin**:
   - Go to https://edu.usamif.com/admin
   - Login as staff user
   - Verify dashboard loads with real data

3. **Build AI Workspace next**:
   - Create `/frontend/src/pages/admin/AIWorkspace.tsx`
   - Integrate with `/api/v1/admin/chat/`
   - Add route to AdminLayout

4. **Then build Users Management**:
   - Create `/frontend/src/pages/admin/Users.tsx`
   - Use `/api/v1/analytics/users/list/` for data
   - Add CRUD actions

---

## Technical Notes

### Permission Handling
- All admin routes check `user?.is_staff` in AdminLayout
- Backend endpoints use `@permission_classes([IsAdminUser])`
- Non-staff users redirected to `/login`

### Data Fetching
- Using React Query for caching
- Queries invalidate on mutations
- Loading states for all API calls

### UI Components
- Reusing `@/components/ui/*` from shadcn
- Framer Motion for animations
- Recharts for data visualization
- Tailwind for styling

### Mobile Support
- Sidebar collapses to hamburger menu
- All tables horizontally scrollable
- Touch-friendly button sizes

### Dark Mode
- All components support dark mode
- Uses Tailwind dark: variants

---

## Summary

**Phase 1 is complete** - we have a solid foundation with:
- Professional admin layout with navigation
- Real API integration (not mock data)
- Beautiful, animated dashboard
- Mobile responsive design

**The admin control center is now a real, functional Platform Operating System**, not just a cosmetic UI layer. Every stat, chart, and metric connects to actual backend data.

Ready to build Phase 2 (Users Management) or Phase 3 (AI Workspace) next!
