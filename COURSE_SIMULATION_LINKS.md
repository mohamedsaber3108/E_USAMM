# 📚 COURSE-SIMULATION LINKS

## Overview

This document outlines the proposed bidirectional links between courses and simulations for Phase 4: Ecosystem Integration.

**Current State:**
- `SimulationTemplate` model has a `course` ForeignKey field (optional, null=True)
- `Course` model has a `simulations` reverse relation via `related_name='simulations'`
- Currently few simulations are linked to courses

**Link Types:**
1. **Capstone Simulation** - Final project for course completion (required for certificate)
2. **Practice Simulation** - Reinforces specific lesson/module
3. **Optional Simulation** - Extra practice, not required

---

## 🔗 PROPOSED LINKS

### 1. Digital Marketing Domain

| Course | Simulation | Link Type | Justification |
|--------|------------|-----------|---------------|
| Facebook Ads Mastery | Facebook Ads Campaign Setup | Capstone | Direct application of ad creation concepts |
| Google Ads Certification | Google Ads Campaign Setup | Capstone | Practical implementation of search advertising |
| Content Marketing Strategy | Content Marketing Campaign | Practice | Reinforces content planning and distribution |
| Email Marketing Pro | Email Campaign Optimization | Practice | Applies email marketing concepts |
| Social Media Marketing | Social Media Campaign Builder | Practice | Hands-on social media planning |

### 2. Programming Domain

| Course | Simulation | Link Type | Justification |
|--------|------------|-----------|---------------|
| Python for Beginners | Python Debug Challenge | Practice | Reinforces debugging concepts |
| JavaScript Fundamentals | JavaScript Debug Challenge | Practice | Hands-on debugging practice |
| Web Development Bootcamp | Website Performance Audit | Capstone | Final project applying all concepts |
| API Development | API Authentication Flow | Practice | Applies API security concepts |
| Database Design | Database Query Optimization | Practice | Reinforces query performance |

### 3. Business Domain

| Course | Simulation | Link Type | Justification |
|--------|------------|-----------|---------------|
| Business Strategy | Business Strategy Simulation | Capstone | Comprehensive business decision-making |
| Financial Management | Financial Analysis Simulation | Practice | Applies financial concepts |
| Project Management | Project Management Simulation | Capstone | Hands-on project planning |
| Leadership Skills | Leadership Simulation | Practice | Applies leadership concepts |
| Negotiation Skills | Negotiation Simulation | Capstone | Real-world negotiation practice |

### 4. Data Domain

| Course | Simulation | Link Type | Justification |
|--------|------------|-----------|---------------|
| Data Analysis Fundamentals | Data Analysis Simulation | Capstone | End-to-end data analysis project |
| Excel Mastery | Excel Data Analysis | Practice | Hands-on spreadsheet work |
| SQL for Data Analysis | SQL Query Optimization | Practice | Reinforces query concepts |
| Data Visualization | Dashboard Creation | Capstone | Final project applying visualization |
| Business Intelligence | BI Dashboard Simulation | Practice | Applies BI concepts |

### 5. AI/ML Domain

| Course | Simulation | Link Type | Justification |
|--------|------------|-----------|---------------|
| Machine Learning Basics | ML Model Training | Capstone | End-to-end ML project |
| Deep Learning | Neural Network Simulation | Practice | Reinforces neural network concepts |
| NLP Fundamentals | NLP Project Simulation | Practice | Hands-on NLP work |
| AI Ethics | AI Ethics Simulation | Practice | Applies ethical concepts |
| AI Product Management | AI Product Simulation | Capstone | Final project applying AI product concepts |

### 6. Cybersecurity Domain

| Course | Simulation | Link Type | Justification |
|--------|------------|-----------|---------------|
| Cybersecurity Fundamentals | Security Audit Simulation | Capstone | Comprehensive security assessment |
| Network Security | Network Security Simulation | Practice | Reinforces network security |
| Ethical Hacking | Penetration Testing | Practice | Hands-on security testing |
| Incident Response | Incident Response Simulation | Capstone | Real-world incident handling |
| Security Operations | SOC Simulation | Practice | Applies SOC concepts |

### 7. Soft Skills Domain

| Course | Simulation | Link Type | Justification |
|--------|------------|-----------|---------------|
| Communication Skills | Communication Simulation | Capstone | Real-world communication practice |
| Time Management | Time Management Simulation | Practice | Applies time management concepts |
| Critical Thinking | Critical Thinking Simulation | Practice | Reinforces analytical skills |
| Problem Solving | Problem Solving Simulation | Capstone | Hands-on problem solving |
| Team Leadership | Team Leadership Simulation | Practice | Applies leadership concepts |

---

## 📊 STATISTICS

### Current State
- Total Active Simulations: ~150
- Total Published Courses: ~80
- Currently Linked: ~15 (10%)

### Target State (After Phase 4)
- Linked Simulations: ~60 (40% of simulations)
- Courses with at least 1 simulation: ~50 (62% of courses)

---

## 🔍 LINKING CRITERIA

### Domain Match
- Course category domain must match simulation domain
- Priority: Exact domain match > Related domain match

### Difficulty Match
- Course difficulty should match simulation difficulty
- Beginner courses → Beginner simulations
- Intermediate courses → Intermediate simulations
- Advanced courses → Advanced simulations

### Topic Relevance
- Keywords in course title/description should match simulation title/description
- Specialization alignment when available

### Pedagogical Purpose
- Capstone: Final project, comprehensive application
- Practice: Reinforce specific concepts
- Optional: Extra practice, enrichment

---

## 🛠️ IMPLEMENTATION SCRIPT

### Python Script to Apply Links

```python
# backend/api/simulations/management/commands/link_course_simulations.py

from django.core.management.base import BaseCommand
from api.simulations.models import SimulationTemplate
from api.courses.models import Course, CourseCategory

class Command(BaseCommand):
    help = 'Link simulations to courses based on domain and difficulty'

    def handle(self, *args, **kwargs):
        # Get all published courses
        courses = Course.objects.filter(status='published')
        
        for course in courses:
            # Find matching simulations
            matching_sims = SimulationTemplate.objects.filter(
                domain=course.category.domain,
                difficulty=course.difficulty,
                is_active=True,
                course__isnull=True  # Not already linked
            )[:3]  # Limit to 3 simulations per course
            
            for sim in matching_sims:
                # Determine link type based on simulation characteristics
                if sim.experience_type in ['scenario', 'case_study', 'audit']:
                    link_type = 'capstone'
                elif sim.experience_type in ['debug', 'conversation']:
                    link_type = 'practice'
                else:
                    link_type = 'optional'
                
                # Link simulation to course
                sim.course = course
                sim.is_capstone = (link_type == 'capstone')
                sim.save()
                
                self.stdout.write(
                    f"Linked '{sim.title}' to '{course.title}' "
                    f"({link_type})"
                )
        
        self.stdout.write(self.style.SUCCESS('Linking complete!'))
```

### SQL Script to Apply Links

```sql
-- Link simulations to courses based on domain and difficulty

-- Update simulations with matching courses
UPDATE api_simulationtemplate st
SET course_id = c.id,
    is_capstone = (
        CASE 
            WHEN st.experience_type IN ('scenario', 'case_study', 'audit') THEN TRUE
            ELSE FALSE
        END
    )
FROM api_course c
WHERE st.domain_id = c.category_domain_id
  AND st.difficulty = c.difficulty
  AND st.is_active = TRUE
  AND st.course_id IS NULL
  AND c.status = 'published';

-- Add capstone flag to appropriate simulations
UPDATE api_simulationtemplate
SET is_capstone = TRUE
WHERE experience_type IN ('scenario', 'case_study', 'audit')
  AND is_capstone = FALSE;
```

---

## 📋 NEXT STEPS

1. **Review Proposed Links** - Product team reviews and approves links
2. **Run Migration Script** - Execute Python/SQL script to apply links
3. **Update Serializers** - Add simulations to CourseSerializer
4. **Update Frontend** - Add simulation display to CourseDetail page
5. **Test Integration** - Verify bidirectional links work correctly
6. **Monitor Usage** - Track simulation usage after integration

---

## 📊 SUCCESS METRICS

- [ ] 40% of simulations linked to courses
- [ ] 60% of courses have at least 1 simulation
- [ ] 25% of simulation starts come from course pages
- [ ] 15% of course completions include capstone simulation
- [ ] User satisfaction score > 4.0 for integrated experience