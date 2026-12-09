"""
Learning Path Generator

Generates personalized learning paths based on quiz responses.
"""

import logging
from django.db.models import Q, Count
from api.courses.models import Course
from .models import LearningPath, OnboardingQuiz

logger = logging.getLogger(__name__)


def generate_learning_path(user, quiz: OnboardingQuiz):
    """
    Generate a personalized learning path based on quiz responses.

    Args:
        user: User instance
        quiz: OnboardingQuiz instance with completed responses

    Returns:
        LearningPath instance
    """

    # Domain to category mapping
    domain_mapping = {
        'programming': ['Programming', 'Python', 'JavaScript', 'Java'],
        'data_science': ['Data Science', 'Machine Learning', 'AI', 'Python'],
        'web_development': ['Web Development', 'JavaScript', 'React', 'Node.js', 'Django'],
        'mobile': ['Mobile Development', 'Android', 'iOS', 'React Native'],
        'cybersecurity': ['Cybersecurity', 'Network Security', 'Ethical Hacking'],
        'cloud': ['Cloud Computing', 'AWS', 'DevOps', 'Docker', 'Kubernetes'],
        'business': ['Business', 'Marketing', 'Management'],
        'design': ['UI/UX Design', 'Web Design', 'Graphic Design'],
    }

    # Get relevant categories
    domain = quiz.selected_domain or 'programming'
    categories = domain_mapping.get(domain, ['Programming'])

    # Build filter for courses
    course_filter = Q(is_published=True, status='published', is_internal=False)

    # Filter by categories (flexible matching)
    category_filter = Q()
    for cat in categories:
        category_filter |= Q(category__name__icontains=cat)

    courses_query = Course.objects.filter(course_filter & category_filter)

    # Filter by skill level
    if quiz.skill_level == 'beginner':
        courses_query = courses_query.filter(difficulty='beginner')
    elif quiz.skill_level == 'intermediate':
        courses_query = courses_query.filter(difficulty__in=['beginner', 'intermediate'])
    else:  # advanced
        courses_query = courses_query.filter(difficulty__in=['intermediate', 'advanced'])

    # Order by popularity and rating
    courses = courses_query.annotate(
        enrollment_count=Count('enrollments')
    ).order_by('-is_featured', '-enrollment_count', '-average_rating')[:12]

    if not courses.exists():
        # Fallback 1: Try without category filter
        logger.warning(f"No courses found for domain {domain}, trying fallback")
        courses = Course.objects.filter(course_filter).order_by('-is_featured', '-average_rating')[:6]

    if not courses.exists():
        # Fallback 2: Get ANY courses (ignore status)
        logger.warning("No published courses found, using any available courses")
        courses = Course.objects.all().order_by('-is_featured')[:6]

    # Build phases
    phases = []
    courses_list = list(courses)

    if len(courses_list) > 0:
        # Phase 1: Foundation
        phase1_courses = courses_list[:min(3, len(courses_list))]
        phases.append({
            'phase': 1,
            'title': 'Foundation',
            'title_ar': 'الأساسيات',
            'courses': [
                {
                    'course_id': c.id,
                    'title': c.title,
                    'slug': c.slug,
                    'difficulty': c.difficulty,
                    'duration_hours': c.duration_hours or 10,
                    'category': c.category.name if c.category else 'General',
                    'thumbnail': c.thumbnail.url if c.thumbnail else None,
                    'reason': f'Essential {c.category.name if c.category else "course"} to build your foundation',
                    'reason_ar': f'أساسي لبناء قاعدتك في {c.category.name if c.category else "المجال"}',
                }
                for c in phase1_courses
            ]
        })

    if len(courses_list) > 3:
        # Phase 2: Intermediate Skills
        phase2_courses = courses_list[3:min(7, len(courses_list))]
        phases.append({
            'phase': 2,
            'title': 'Build Your Skills',
            'title_ar': 'بناء المهارات',
            'courses': [
                {
                    'course_id': c.id,
                    'title': c.title,
                    'slug': c.slug,
                    'difficulty': c.difficulty,
                    'duration_hours': c.duration_hours or 10,
                    'category': c.category.name if c.category else 'General',
                    'thumbnail': c.thumbnail.url if c.thumbnail else None,
                    'reason': f'Develop practical {c.category.name if c.category else "skills"}',
                    'reason_ar': f'تطوير مهارات عملية في {c.category.name if c.category else "المجال"}',
                }
                for c in phase2_courses
            ]
        })

    if len(courses_list) > 7:
        # Phase 3: Advanced & Specialization
        phase3_courses = courses_list[7:]
        phases.append({
            'phase': 3,
            'title': 'Master & Specialize',
            'title_ar': 'الإتقان والتخصص',
            'courses': [
                {
                    'course_id': c.id,
                    'title': c.title,
                    'slug': c.slug,
                    'difficulty': c.difficulty,
                    'duration_hours': c.duration_hours or 10,
                    'category': c.category.name if c.category else 'General',
                    'thumbnail': c.thumbnail.url if c.thumbnail else None,
                    'reason': f'Advanced {c.category.name if c.category else "topics"} for specialization',
                    'reason_ar': f'موضوعات متقدمة في {c.category.name if c.category else "المجال"}',
                }
                for c in phase3_courses
            ]
        })

    # Calculate estimates
    total_courses = len(courses_list)
    total_hours = sum(c.duration_hours or 10 for c in courses_list)
    hours_per_week = quiz.hours_per_week or 5
    estimated_weeks = max(1, total_hours // hours_per_week)

    # Generate title and description based on domain and goal
    domain_ar = domain.replace("_", " ").title()  # Placeholder - should be proper Arabic

    goal_titles = {
        'career_change': f'Career Transition to {domain.replace("_", " ").title()}',
        'skill_upgrade': f'Upgrade Your {domain.replace("_", " ").title()} Skills',
        'hobby': f'Explore {domain.replace("_", " ").title()} as a Hobby',
        'certification': f'Get Certified in {domain.replace("_", " ").title()}',
        'freelancing': f'Freelance {domain.replace("_", " ").title()} Path',
        'startup': f'Build Products with {domain.replace("_", " ").title()}',
    }

    goal_titles_ar = {
        'career_change': f'انتقال مهني إلى {domain_ar}',
        'skill_upgrade': f'تطوير مهاراتك في {domain_ar}',
        'hobby': f'استكشاف {domain_ar} كهواية',
        'certification': f'الحصول على شهادة في {domain_ar}',
        'freelancing': f'مسار العمل الحر في {domain_ar}',
        'startup': f'بناء منتجات باستخدام {domain_ar}',
    }

    title = goal_titles.get(quiz.primary_goal, f'{domain.replace("_", " ").title()} Learning Path')
    title_ar = goal_titles_ar.get(quiz.primary_goal, f'مسار تعليمي في {domain_ar}')

    goal_descriptions = {
        'career_change': 'Transform your career with a structured path from fundamentals to job-ready skills.',
        'skill_upgrade': 'Level up your expertise with curated courses designed to fill knowledge gaps.',
        'hobby': 'Learn at your own pace and explore new technologies for fun and personal growth.',
        'certification': 'Follow this path to prepare for industry-recognized certifications.',
        'freelancing': 'Build a portfolio and master the skills clients are looking for.',
        'startup': 'Learn everything you need to build, launch, and scale your own products.',
    }

    goal_descriptions_ar = {
        'career_change': 'حول مسارك المهني بمسار منظم من الأساسيات إلى المهارات الجاهزة للعمل.',
        'skill_upgrade': 'ارتقِ بخبرتك من خلال دورات منسقة مصممة لسد الفجوات المعرفية.',
        'hobby': 'تعلم بالسرعة التي تناسبك واستكشف التقنيات الجديدة للمتعة والنمو الشخصي.',
        'certification': 'اتبع هذا المسار للتحضير للشهادات المعترف بها في الصناعة.',
        'freelancing': 'ابنِ معرض أعمال وأتقن المهارات التي يبحث عنها العملاء.',
        'startup': 'تعلم كل ما تحتاجه لبناء وإطلاق وتوسيع منتجاتك الخاصة.',
    }

    goal_summary = goal_descriptions.get(quiz.primary_goal, 'Personalized learning path based on your goals and experience.')
    goal_summary_ar = goal_descriptions_ar.get(quiz.primary_goal, 'مسار تعليمي مخصص بناءً على أهدافك وخبرتك.')

    # Create LearningPath
    path = LearningPath.objects.create(
        user=user,
        quiz=quiz,
        title=title,
        title_ar=title_ar,
        description=f'A personalized {quiz.skill_level} level path with {total_courses} courses.',
        description_ar=f'مسار مخصص لمستوى {quiz.skill_level} يحتوي على {total_courses} دورة.',
        goal_summary=goal_summary,
        goal_summary_ar=goal_summary_ar,
        path_data=phases,
        estimated_weeks=estimated_weeks,
        total_courses=total_courses,
        total_hours=total_hours,
        is_active=True,
        is_accepted=False,
        path_type='recommended',
    )

    logger.info(f"Generated learning path for {user.email}: {title} ({total_courses} courses)")

    return path
