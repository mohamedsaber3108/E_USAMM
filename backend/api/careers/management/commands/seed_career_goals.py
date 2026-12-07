"""Seed a small set of career goals, always created unpublished (active=False).

The owner reviews them in the Django admin (Careers > Career Goals) and
publishes each one by ticking "Active". This command never publishes, never
updates and never deletes: a goal whose slug already exists is left alone.
A course slug that is not in the database at run time is skipped and printed.
"""

from django.core.management.base import BaseCommand
from django.db import transaction

from api.careers.models import CareerGoal, Roadmap, RoadmapMilestone, RoadmapStage
from api.courses.models import Course

# Course slugs come from the repo seed commands (seed_courses.py,
# seed_new_courses.py, seed_c41.py).
GOALS = [
    {
        "slug": "data-analyst",
        "title": "Data Analyst",
        "title_ar": "محلل بيانات",
        "description": "Turn raw data into clear answers. Learn Python and how to analyse and present data.",
        "description_ar": "حوّل البيانات الخام إلى إجابات واضحة. تعلّم لغة بايثون وطرق تحليل البيانات وعرضها.",
        "icon": "analytics",
        "color_hex": "#3B82F6",
        "months": 9,
        "level": "beginner",
        "courses": ["python-for-absolute-beginners", "python-for-data-analysis"],
    },
    {
        "slug": "data-scientist",
        "title": "Data Scientist",
        "title_ar": "عالم بيانات",
        "description": "Build on Python and data analysis to find patterns and support decisions with data.",
        "description_ar": "ابنِ على بايثون وتحليل البيانات لاكتشاف الأنماط ودعم القرارات بالأرقام.",
        "icon": "query_stats",
        "color_hex": "#8B5CF6",
        "months": 18,
        "level": "advanced",
        "courses": ["python-for-beginners", "python-for-data-analysis"],
    },
    {
        "slug": "python-developer",
        "title": "Python Developer",
        "title_ar": "مطوّر بايثون",
        "description": "Learn Python from the first line of code and grow into writing real programs.",
        "description_ar": "تعلّم بايثون من أول سطر برمجي، وتدرّج حتى تكتب برامج حقيقية.",
        "icon": "code",
        "color_hex": "#10B981",
        "months": 10,
        "level": "beginner",
        "courses": ["python-for-absolute-beginners", "python-for-beginners"],
    },
    {
        "slug": "frontend-developer",
        "title": "Frontend Developer",
        "title_ar": "مطوّر واجهات أمامية",
        "description": "Build the screens people use. Start with interface design and how users think.",
        "description_ar": "ابنِ الشاشات التي يستخدمها الناس. ابدأ بتصميم الواجهات وفهم طريقة تفكير المستخدم.",
        "icon": "web",
        "color_hex": "#F59E0B",
        "months": 12,
        "level": "intermediate",
        "courses": ["ui-ux-design-fundamentals"],
    },
    {
        "slug": "ui-ux-designer",
        "title": "UI/UX Designer",
        "title_ar": "مصمم واجهات وتجربة المستخدم",
        "description": "Design products that are easy and pleasant to use.",
        "description_ar": "صمّم منتجات سهلة الاستخدام ومريحة للمستخدم.",
        "icon": "palette",
        "color_hex": "#EC4899",
        "months": 8,
        "level": "beginner",
        "courses": ["ui-ux-design-fundamentals"],
    },
    {
        "slug": "digital-marketer",
        "title": "Digital Marketer",
        "title_ar": "مسوّق رقمي",
        "description": "Reach customers online with clear plans for content, ads and measurement.",
        "description_ar": "اوصل إلى العملاء عبر الإنترنت بخطط واضحة للمحتوى والإعلانات وقياس النتائج.",
        "icon": "campaign",
        "color_hex": "#EF4444",
        "months": 6,
        "level": "beginner",
        "courses": ["digital-marketing-mastery"],
    },
    {
        "slug": "startup-founder",
        "title": "Startup Founder",
        "title_ar": "رائد أعمال",
        "description": "Test your business idea with real customers before you spend time and money building it.",
        "description_ar": "اختبر فكرة مشروعك مع عملاء حقيقيين قبل أن تنفق الوقت والمال على بنائها.",
        "icon": "rocket_launch",
        "color_hex": "#14B8A6",
        "months": 12,
        "level": "intermediate",
        "courses": ["startup-validation-test-before-build", "time-management-deep-work"],
    },
    {
        "slug": "team-leader",
        "title": "Team Leader",
        "title_ar": "قائد فريق",
        "description": "Lead with emotional intelligence and manage your time and focus well.",
        "description_ar": "قُد فريقك بذكاء عاطفي، وأدر وقتك وتركيزك بإتقان.",
        "icon": "groups",
        "color_hex": "#6366F1",
        "months": 6,
        "level": "intermediate",
        "courses": ["emotional-intelligence-at-work", "time-management-deep-work"],
    },
]


class Command(BaseCommand):
    help = "Create unpublished (active=False) career goals linked to existing courses. Idempotent."

    def add_arguments(self, parser):
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Print what would be created and change nothing.",
        )

    def handle(self, *args, **options):
        dry = options["dry_run"]
        prefix = "[dry-run] " if dry else ""
        created = skipped = 0

        for g in GOALS:
            if CareerGoal.objects.filter(slug=g["slug"]).exists():
                self.stdout.write(f"{prefix}exists, left alone: {g['slug']}")
                skipped += 1
                continue

            found = []
            for course_slug in g["courses"]:
                course = Course.objects.filter(slug=course_slug).first()
                if course is None:
                    self.stdout.write(
                        f"{prefix}  missing course, link skipped: {course_slug} (goal {g['slug']})"
                    )
                else:
                    found.append(course)

            self.stdout.write(
                f"{prefix}would create (inactive): {g['slug']} with {len(found)} course link(s)"
                if dry
                else f"creating (inactive): {g['slug']} with {len(found)} course link(s)"
            )
            created += 1
            if dry:
                continue

            with transaction.atomic():
                goal = CareerGoal.objects.create(
                    slug=g["slug"],
                    title=g["title"],
                    title_ar=g["title_ar"],
                    description=g["description"],
                    description_ar=g["description_ar"],
                    icon=g["icon"],
                    color_hex=g["color_hex"],
                    avg_timeline_months=g["months"],
                    difficulty_level=g["level"],
                    active=False,
                )
                roadmap = Roadmap.objects.create(
                    career_goal=goal,
                    title=f"{g['title']} roadmap",
                    title_ar=f"مسار {g['title_ar']}",
                    description=g["description"],
                    description_ar=g["description_ar"],
                )
                stage = RoadmapStage.objects.create(
                    roadmap=roadmap,
                    title="Core courses",
                    title_ar="الدورات الأساسية",
                    position=1,
                )
                for pos, course in enumerate(found, start=1):
                    RoadmapMilestone.objects.create(
                        stage=stage,
                        title=course.title,
                        position=pos,
                        course=course,
                        milestone_type="course",
                    )

        self.stdout.write(f"{prefix}done: {created} to create/created, {skipped} already existed")
