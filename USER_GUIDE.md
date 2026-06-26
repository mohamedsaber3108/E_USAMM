# E-USAM User Guide

Welcome to E-USAM, a gamified e-learning platform where learning feels like playing! This guide will help you get started and make the most of all the features available.

---

## Table of Contents

1. [Getting Started](#1-getting-started)
2. [Course Enrollment](#2-course-enrollment)
3. [Earning Certificates](#3-earning-certificates)
4. [Using AI Features](#4-using-ai-features)
5. [Gamification (XP, Badges, Levels)](#5-gamification-xp-badges-levels)
6. [Career Paths](#6-career-paths)
7. [FAQ](#7-faq)

---

## 1. Getting Started

### Creating Your Account

To begin your learning journey on E-USAM, you'll need to create an account.

1. Visit the E-USAM homepage
2. Click the **"Sign Up"** or **"Register"** button in the navigation bar
3. Fill in your details:
   - **Email Address**: Your primary email for account verification
   - **Password**: Create a secure password (minimum 8 characters)
   - **First Name** and **Last Name**: For personalized certificates
4. Click **"Create Account"**
5. Check your email for a verification link (if enabled)

![Registration Page](docs/screenshots/register.png)
*Screenshot: Registration form with email and password fields*

### Logging In

1. Click **"Login"** in the navigation bar
2. Enter your email and password
3. Click **"Sign In"**
4. You'll be redirected to your personalized dashboard

![Login Page](docs/screenshots/login.png)
*Screenshot: Login form with email and password fields*

### Your Dashboard

After logging in, you'll see your **My Learning** dashboard which displays:

| Widget | Description |
|--------|-------------|
| 📚 Enrolled | Total number of courses you're enrolled in |
| 🔥 Active | Courses currently in progress |
| ✅ Completed | Successfully finished courses |
| 🏆 Total Points | Your accumulated XP points |

![Dashboard](docs/screenshots/dashboard.png)
*Screenshot: My Learning dashboard showing stats and enrolled courses*

---

## 2. Course Enrollment

### Browsing Courses

1. Navigate to **Courses** from the main navigation
2. Browse the course catalog with the following options:
   - **Search**: Type keywords to find specific topics
   - **Categories**: Filter by subject area (e.g., Freelancing, Technology, Marketing)
   - **Sort**: Arrange by popularity, newest, or rating

![Course Catalog](docs/screenshots/catalog.png)
*Screenshot: Course catalog with search and filter options*

### Course Details

Click on any course to view:

- **Course description** and learning objectives
- **Total cards** and estimated completion time
- **Points available** for completion
- **Category** and difficulty level
- **Preview** of card content

![Course Detail](docs/screenshots/course-detail.png)
*Screenshot: Course detail page with description and enrollment button*

### Enrolling in a Course

1. From the course detail page, click **"Enroll Now"**
2. For free courses, enrollment is instant
3. You'll be redirected to the course player to begin learning

> **Note**: Once enrolled, the course appears in your "My Learning" dashboard for easy access.

---

## 3. Earning Certificates

### How Certificates Work

When you complete a course, E-USAM automatically generates a personalized certificate for you!

### Certificate Features

- **Unique Certificate ID**: Format `USAM-YYYYMMDD-XXXXXXXX`
- **Your Name**: As registered in your profile
- **Course Title**: The completed course name
- **Issue Date**: When you earned the certificate
- **Verification URL**: For others to verify authenticity

### Completing a Course

To earn a certificate:

1. Enroll in a course
2. Complete all required cards (reveal and complete each card)
3. Achieve 100% progress
4. Your certificate is automatically generated!

![Course Completion](docs/screenshots/completion.png)
*Screenshot: Course completion celebration with confetti animation*

### Viewing Your Certificates

1. Go to **My Certificates** from your profile menu
2. View all earned certificates with:
   - Certificate preview
   - Downloadable PDF
   - Shareable verification link

![My Certificates](docs/screenshots/certificates.png)
*Screenshot: My Certificates page showing earned certificates*

### Verifying a Certificate

Anyone can verify your certificate:

1. Visit `/verify/{certificate_id}`
2. Enter the certificate ID (e.g., `USAM-20260122-A1B2C3D4`)
3. View verification details:
   - Valid/Invalid status
   - Recipient name
   - Course completed
   - Issue date

---

## 4. Using AI Features

### AI Coach

E-USAM includes an AI-powered tutor to help you learn!

#### Accessing AI Coach

1. Click **"AI Coach"** in the navigation menu
2. Start a conversation with your personal learning assistant

![AI Coach](docs/screenshots/ai-coach.png)
*Screenshot: AI Coach chat interface*

#### What AI Coach Can Do

| Feature | Description |
|---------|-------------|
| **Answer Questions** | Get explanations on course topics |
| **Provide Examples** | Request real-world examples |
| **Quiz Help** | Get hints without giving away answers |
| **Learning Tips** | Personalized study recommendations |
| **Resource Suggestions** | Related learning materials |

#### Tips for Using AI Coach

- Be specific with your questions
- Mention the course or topic you're studying
- Ask follow-up questions for deeper understanding
- Request examples to clarify concepts

### AI-Powered Recommendations

The platform uses AI to suggest:

- **Courses** based on your interests and history
- **Career paths** matching your goals
- **Next steps** in your learning journey

---

## 5. Gamification (XP, Badges, Levels)

E-USAM makes learning fun with a comprehensive gamification system!

### Experience Points (XP)

Earn points for every learning activity:

| Activity | Points Earned |
|----------|---------------|
| 📘 Knowledge Card | 10 XP |
| 🔵 Quiz Card (Correct) | 15 XP |
| 🔵 Quiz Card (Incorrect) | 7 XP |
| 🟢 Action Card | 20 XP |
| 🟡 Discussion Card | 15 XP |
| ⚫ Power Card | 25 XP |
| Course Completion Bonus | 100 XP |
| Speed Bonus (≤7 days) | +50 XP |
| Speed Bonus (≤14 days) | +25 XP |

### Card Types

E-USAM uses UNO-style cards for learning:

| Card | Color | Purpose |
|------|-------|---------|
| 📘 Knowledge | Red | Core educational content |
| 🔵 Quiz | Blue | Multiple choice questions |
| 🟢 Action | Green | Practical challenges |
| 🟡 Discussion | Yellow | Reflection prompts |
| ⚫ Power | Black | Game mechanics (skip, reverse, etc.) |

![Card Types](docs/screenshots/cards.png)
*Screenshot: Different card types with their colors*

### Levels

Progress through levels as you earn XP:

| Level | XP Required | Title |
|-------|-------------|-------|
| 1 | 0-100 | Beginner |
| 2 | 101-300 | Learner |
| 3 | 301-600 | Explorer |
| 4 | 601-1000 | Achiever |
| 5 | 1001-1500 | Expert |
| 6+ | 1500+ | Master (each level = 500 XP) |

![Level Progress](docs/screenshots/level.png)
*Screenshot: Level progress bar showing XP to next level*

### Learning Streaks

Maintain your learning momentum:

- **Daily Streak**: Learn every day to build your streak
- **Streak Bonuses**:
  - 7-day streak: +25 XP bonus
  - 14-day streak: +50 XP bonus
  - 30-day streak: +100 XP bonus

### Badges

Earn badges for achievements:

| Badge | How to Earn |
|-------|-------------|
| 🎯 First Steps | Complete your first card |
| 📚 Course Graduate | Complete your first course |
| 🔥 Week Warrior | Maintain a 7-day streak |
| 💎 Dedicated Learner | Complete 5 courses |
| 🌟 Perfect Score | Score 100% on a quiz card |
| 🚀 Speed Demon | Complete a course in under 7 days |

![Badges](docs/screenshots/badges.png)
*Screenshot: Badge collection showing earned and locked badges*

### Leaderboard

See how you rank against other learners:

1. Navigate to **Leaderboard** in the menu
2. View rankings by:
   - Total XP
   - Weekly progress
   - Courses completed

![Leaderboard](docs/screenshots/leaderboard.png)
*Screenshot: Leaderboard showing top learners*

---

## 6. Career Paths

### What Are Career Paths?

Career paths are curated learning journeys that combine multiple courses to help you achieve specific career goals.

### Available Career Paths

| Path | Courses | Duration | Skills |
|------|---------|----------|--------|
| Freelancing Fundamentals | 5 | 4 weeks | Communication, Time Management, Client Relations |
| Digital Marketing | 6 | 5 weeks | SEO, Social Media, Analytics |
| Web Development | 8 | 8 weeks | HTML, CSS, JavaScript, React |

![Career Paths](docs/screenshots/career-paths.png)
*Screenshot: Career paths overview page*

### Enrolling in a Career Path

1. Go to **Career Paths** from the navigation
2. Browse available paths
3. Click on a path to view:
   - Included courses
   - Skills you'll learn
   - Estimated duration
4. Click **"Start Path"** to enroll

### Tracking Your Progress

1. Navigate to **My Career Path**
2. See your overall progress percentage
3. View completed and remaining courses
4. Track skills acquired

![My Career Path](docs/screenshots/my-career-path.png)
*Screenshot: Career path progress showing completed courses*

### AI Recommendations

The platform suggests career paths based on:

- Your learning history
- Stated interests
- Completed courses
- Career goals

---

## 7. FAQ

### General Questions

#### Is E-USAM free to use?
Yes! Many courses are free to enroll in. Premium courses may require payment (coming soon).

#### Do I need to create an account?
You can browse the course catalog without an account, but you'll need to register to enroll in courses and track progress.

#### Can I learn at my own pace?
Absolutely! All courses are self-paced. Learn whenever and wherever suits you.

### Course Questions

#### How do I complete a course?
Complete all cards in the course by revealing and finishing each one. Progress is tracked automatically.

#### Can I retake a quiz?
Yes, you can revisit any card in a completed course to review or retake quizzes.

#### What happens if I get a quiz wrong?
You'll still earn partial points (7 XP instead of 15 XP) and receive feedback to help you learn.

### Certificate Questions

#### How do I download my certificate?
Go to **My Certificates**, find your certificate, and click the **"Download PDF"** button.

#### Can I share my certificate on LinkedIn?
Yes! Each certificate has a shareable verification URL you can add to your LinkedIn profile.

#### How do employers verify my certificate?
Share the verification URL or certificate ID. They can visit the verification page to confirm authenticity.

### Gamification Questions

#### How are points calculated?
Points are awarded based on card type and quiz performance. See the [XP table](#experience-points-xp) for details.

#### What's the fastest way to level up?
- Complete courses quickly (speed bonus)
- Maintain daily learning streaks
- Aim for correct quiz answers
- Complete Action and Power cards (higher XP)

#### Can I lose points or levels?
No, once earned, points and levels are permanent. However, streaks reset if you miss a day.

### Technical Questions

#### What browsers are supported?
E-USAM works best on:
- Google Chrome (recommended)
- Mozilla Firefox
- Microsoft Edge
- Safari

#### Can I use E-USAM on mobile?
Yes! E-USAM is fully responsive and works on smartphones and tablets. You can also install it as a Progressive Web App (PWA) for offline access.

#### I forgot my password. What do I do?
1. Click **"Login"**
2. Click **"Forgot Password?"**
3. Enter your email
4. Check your inbox for reset instructions

### Account Questions

#### How do I update my profile?
1. Click your profile icon
2. Select **"Settings"** or **"Profile"**
3. Update your information
4. Click **"Save"**

> **Important**: Update your name before completing courses, as certificates use your registered name.

#### Can I delete my account?
Contact support to request account deletion. Note that this will remove all your progress and certificates.

---

## Need More Help?

- **Email Support**: support@usam.com
- **Help Center**: help.usam.com
- **Community Forum**: community.usam.com

---

*Happy Learning! 🎓*

*Last Updated: June 2026*