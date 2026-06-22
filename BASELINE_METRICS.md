# Baseline Metrics (Before Phase 1)

**Date:** 2026-06-20

## Current State

### Existing Apps (3)
- api/users
- api/core
- api/courses

### Existing Models (9)
- User, UserAddress (users)
- TimeStampedModel (core)
- Domain, CourseCategory, Course, Card, CourseEnrollment, CardProgress, CourseReview, CourseMedia (courses)

### Existing Migrations
- Multiple migration files in api/users, api/core, api/courses

### Existing API Endpoints (6 groups)
- Courses: GET/POST /api/v1/courses/
- Categories: GET /api/v1/categories/
- Cards: POST /api/v1/cards/<id>/<action>/
- Enrollments: GET /api/v1/enrollments/my-courses/
- Progress: GET /api/v1/my-progress/
- Reviews: POST /api/v1/reviews/

### Existing Frontend Pages (9)
- Landing, Login, Register, Catalog, Detail, Player, MyLearning, NotFound, Index

### Database
- SQLite (db.sqlite3)

### Infrastructure
- Docker: Running
- Redis: Installed

### New Apps to Create (5)
- api/careers
- api/gamification
- api/ai_coach
- api/notifications
- api/analytics

### New Models to Create (35+)
- Career: CareerGoal, Roadmap, RoadmapStage, RoadmapMilestone, UserCareerGoal
- Gamification: XPTransaction, Badge, UserBadge, Leaderboard, DailyChallenge, UserChallenge
- AI Coach: AITutorSession, AITutorMessage, AICoachSession, AICoachMessage
- Notifications: Notification, NotificationPreference
- Analytics: UserActivity, CourseAnalytics, LearningSession
- Course Extensions: CourseModule, Lesson, Discussion, DiscussionReply, Assignment, Submission, Certificate
- User Extensions: UserProfile