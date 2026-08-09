# 🚀 Phase B Deployment Guide

## Overview

Phase B adds comprehensive platform management features including Analytics, Roadmaps, Auto/Manual Publishing, and enhanced visual elements in course generation.

---

## 🆕 What's New in Phase B

### 1. **Enhanced Course Generator with Visual Elements**
- Charts (bar, line, pie) with structured data
- Tables for comparisons and specifications
- Timelines for sequential learning
- Flowcharts for processes
- Diagrams for architecture
- Infographics for complex concepts
- 40-60% of knowledge cards include visual aids

### 2. **Analytics Dashboard**
- Real-time platform statistics
- User metrics (total, active, growth)
- Course performance tracking
- Enrollment and completion rates
- AI generation statistics
- Engagement scoring
- **Endpoint:** `/api/v1/admin/analytics/`

### 3. **Roadmap Integration System**
- Search existing courses by relevance
- AI-powered gap analysis
- Intelligent course suggestions
- Automatic learning sequence
- Optional auto-generation of missing courses
- **Command:** `"Create a roadmap for data science"`

### 4. **Auto/Manual Publishing Mode**
- Choose between instant publication or manual review
- Persistent settings per admin
- **Commands:**
  - `"Switch to auto mode"` - Auto-publish all new courses
  - `"Switch to manual mode"` - Review before publishing

### 5. **Course Editing (Foundation)**
- Intent detection ready
- Full implementation coming soon
- **Command:** `"Edit course 73"`

---

## 📦 Deployment Steps

### On Your Server:

```bash
# Navigate to project
cd ~/.openclaw/workspace-architect/E-USAM

# Pull latest changes
git pull origin main

# Activate virtual environment
cd backend
source .venv/bin/activate

# No new dependencies needed (uses existing AWS Bedrock)

# Restart service
sudo systemctl restart eusam-backend.service

# Verify service is running
sudo systemctl status eusam-backend.service
```

---

## ✅ Testing Phase B Features

### 1. **Test Analytics**
```
Open AI Chat: https://edu.usamif.com/api/v1/admin/dashboard/
Type: "Show analytics"
```

Expected Response:
- User statistics
- Course metrics
- Enrollment data
- Bundle counts

### 2. **Test Roadmap Creation**
```
Type: "Create a roadmap for Python programming"
```

Expected Response:
- Existing courses found
- Identified gaps
- Suggested new courses
- Learning sequence
- Total estimated hours

### 3. **Test Publishing Mode**
```
Type: "Switch to auto mode"
Then: "Create a course about JavaScript basics"
```

Expected Behavior:
- Course created and published automatically
- Status shows "published"

```
Type: "Switch to manual mode"
Then: "Create a course about React hooks"
```

Expected Behavior:
- Course created as "draft"
- Requires manual publishing

### 4. **Test Visual Elements**
```
Type: "Create a course about data visualization"
```

Expected:
- Course should contain cards with visual element descriptions
- Check card details for charts, diagrams, tables

### 5. **Test Analytics API**
```bash
# From browser (logged in as admin):
https://edu.usamif.com/api/v1/admin/analytics/?type=overview
https://edu.usamif.com/api/v1/admin/analytics/?type=courses
https://edu.usamif.com/api/v1/admin/analytics/?type=ai
https://edu.usamif.com/api/v1/admin/analytics/?type=all
```

---

## 🎯 AI Chat Commands Reference

### Course Management
```
"Create a course about Python programming"
"Generate an advanced React course with 40 cards"
"Expand course 73"
"List recent courses"
```

### Bundle Management
```
"Create a web development bundle"
"Generate a data science learning path with 5 courses"
```

### Analytics & Insights
```
"Show analytics"
"Platform statistics"
"Show me metrics"
```

### Roadmaps
```
"Create a roadmap for machine learning"
"Learning path for full-stack development"
```

### Settings
```
"Switch to auto mode"
"Switch to manual mode"
"Enable auto publish"
```

### Help
```
"help"
"What can you do?"
```

---

## 📊 Architecture Changes

### New Services

1. **`analytics_service.py`**
   - Platform metrics calculation
   - Real-time statistics
   - Engagement scoring
   - Growth tracking

2. **`roadmap_service.py`**
   - Course search and relevance scoring
   - Coverage analysis using AI
   - Gap identification
   - Learning sequence generation
   - Auto-course generation

3. **`admin_settings_service.py`**
   - Admin preferences management
   - Publish mode persistence
   - Cache-based storage

### Enhanced Services

1. **`enhanced_course_generator.py`**
   - Rich visual element support
   - Structured data for charts, diagrams, tables
   - Enhanced prompts for visual aids

2. **`admin_ai_service.py`**
   - New intents: analytics, roadmaps, mode switching
   - Parameter extraction for editing
   - Enhanced natural language understanding

### New API Endpoints

1. **`/api/v1/admin/analytics/`**
   - GET with `?type=overview|courses|ai|engagement|all`
   - Returns real-time platform statistics

### Updated Views

1. **`AdminAIChatView`**
   - Analytics command handler
   - Roadmap creation handler
   - Mode switching handler
   - Course editing placeholder

---

## 🔧 Configuration

### Environment Variables
No new environment variables required. Uses existing:
- `AWS_ACCESS_KEY_ID`
- `AWS_SECRET_ACCESS_KEY`
- AWS Region: `us-east-2`
- Model: `amazon.nova-lite-v1:0`

### Cache Settings
Admin settings use Django cache (default: 24hr timeout)

---

## 🐛 Troubleshooting

### Issue: Analytics not showing data
**Solution:** Ensure courses and users exist in database

### Issue: Roadmap returns empty results
**Solution:** Create some courses first, roadmap searches existing content

### Issue: Mode switching doesn't persist
**Solution:** Check Django cache is working (`CACHES` in settings)

### Issue: Visual elements not appearing
**Solution:** Visual elements are stored as JSON in card `details` field. Frontend needs to render them.

---

## 📈 Performance Notes

- Analytics queries are optimized with aggregations
- Roadmap AI calls use streaming for better UX
- Settings are cached to reduce DB load
- Course generation unchanged (same performance as Phase A)

---

## 🎉 Phase B Features Summary

| Feature | Status | Command |
|---------|--------|---------|
| Visual Elements | ✅ Complete | Auto-included in courses |
| Analytics Dashboard | ✅ Complete | `"Show analytics"` |
| Analytics API | ✅ Complete | `/api/v1/admin/analytics/` |
| Roadmap System | ✅ Complete | `"Create roadmap for X"` |
| Auto/Manual Mode | ✅ Complete | `"Switch to auto mode"` |
| Course Editing | 🔄 Foundation | `"Edit course X"` |
| Bundle Auto-Sync | ⏳ Pending | Future |
| Visual Templates | ⏳ Pending | Future |

---

## 🚀 Next Steps

### Immediate:
1. Deploy to production
2. Test all Phase B commands
3. Verify analytics accuracy
4. Create sample roadmaps

### Future Enhancements:
1. Full AI course editing implementation
2. Automatic bundle synchronization
3. Visual learning journey templates (Canvas)
4. Advanced analytics charts
5. Roadmap auto-execution
6. Batch operations

---

## 📞 Support

All Phase B features are accessible through the AI Chat:
```
https://edu.usamif.com/api/v1/admin/dashboard/
```

For technical issues, check:
- Server logs: `sudo journalctl -u eusam-backend.service -f`
- Django logs: `backend/logs/` (if configured)
- Admin panel: `https://edu.usamif.com/admin/`

---

**Phase B is production-ready!** 🎊

Deploy, test, and enjoy the enhanced AI-powered course management system.
