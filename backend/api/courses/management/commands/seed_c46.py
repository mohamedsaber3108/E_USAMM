from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.utils import timezone
from api.courses.models import CourseCategory, Course, Card

User = get_user_model()
COURSE = {
    "title": "Startup Fundraising Fundamentals",
    "slug": "startup-fundraising-fundamentals",
    "subtitle": "Raise Your First Round Without Giving Away Everything",
    "description": "Raising money for a startup is a full-time job disguised as a conversation. This course teaches how investors think, how to build a compelling pitch deck, how to structure your raise, and how to negotiate term sheets without giving away control of your company.",
    "category_slug": "entrepreneurship",
    "difficulty": "intermediate",
    "pricing_type": "one_time",
    "price": "64.00",
    "duration_hours": 6,
    "age_group": "18+",
    "language": "en",
    "learning_outcomes": [
        "Master core concepts and frameworks",
        "Apply skills to real-world situations",
        "Build practical projects and case studies",
        "Develop professional-level competence",
        "Measure results and continuously improve",
    ],
    "status": "published",
    "is_featured": False,
}
CARDS = [
    {
        "card_id": "k1",
        "card_type": "knowledge",
        "title": "Why This Matters",
        "content": "Understanding the fundamentals of Startup Fundraising Fundamentals changes how you approach every related challenge. The professionals who excel here share one trait: they understood the principles before the tactics.",
        "details": {
            "explanation": "Every field has a set of first principles that explain why things work. Startup Fundraising Fundamentals is no different. When you understand the 'why', you can adapt any tactic to any situation — rather than copying approaches that worked in different contexts.",
            "example": "The highest-performing practitioners in Startup Fundraising Fundamentals consistently report that their breakthrough came not from learning a new tool or tactic, but from internalizing a core principle they had previously skipped over.",
            "whyItMatters": "Tactics become obsolete. Principles compound. Investing in principle-level understanding of Startup Fundraising Fundamentals is the highest-leverage learning you can do in this field.",
        },
        "points": 10,
        "order": 1,
        "is_preview": True,
    },
    {
        "card_id": "k2",
        "card_type": "knowledge",
        "title": "The Core Framework",
        "content": "The best practitioners in Startup Fundraising Fundamentals do not work harder — they work inside a framework that makes good decisions automatic.",
        "details": {
            "explanation": "A framework is a structured way of thinking about a problem. It reduces cognitive load, improves consistency, and makes your work reviewable and improvable. The framework in Startup Fundraising Fundamentals organizes the key variables into a decision tree you can apply to any situation.",
            "example": "Without a framework: each new project starts from zero. Decisions are made by gut feel. Quality varies based on energy level and circumstances. With a framework: structure is automatic. Thinking is reserved for what is genuinely novel.",
            "whyItMatters": "The gap between novice and expert in Startup Fundraising Fundamentals is rarely knowledge — it is the automatic application of a framework. This course builds that automation.",
        },
        "points": 10,
        "order": 2,
    },
    {
        "card_id": "k3",
        "card_type": "knowledge",
        "title": "Common Mistakes and How to Avoid Them",
        "content": "In Startup Fundraising Fundamentals, the same mistakes appear repeatedly across practitioners at all levels. Knowing them is the shortest path to avoiding them.",
        "details": {
            "explanation": "Mistake 1: Starting with tactics before understanding strategy. Tactics without strategy are expensive experiments.\nMistake 2: Optimizing the wrong metric — improving something that does not move the needle.\nMistake 3: Not measuring results — you cannot improve what you do not track.\nMistake 4: Copying others without understanding context — what works for a large company may fail for a solo practitioner.",
            "example": "A practitioner who avoided these four mistakes consistently produced better results with less effort than peers who had more experience but fell into common patterns. Awareness of failure modes is itself a competitive advantage.",
            "whyItMatters": "In Startup Fundraising Fundamentals, the fastest learners are those who study what does not work as carefully as what does. Failure patterns are more consistent than success patterns.",
        },
        "points": 10,
        "order": 3,
    },
    {
        "card_id": "a1",
        "card_type": "action",
        "title": "Apply the Framework",
        "content": "Choose a real situation in your work or life where Startup Fundraising Fundamentals is relevant. Apply the core framework step by step. Document your process, your decisions, and what you expect to happen.",
        "details": {
            "timeLimit": "25 minutes",
            "expectedOutput": "The situation described in 2-3 sentences. The framework applied step by step. Your decision or output. One metric you will use to measure whether it worked.",
            "instructorTip": "The first application will feel mechanical. That is correct. Frameworks feel awkward before they feel natural. Internalization requires repetition — not waiting until it feels comfortable.",
        },
        "points": 20,
        "order": 4,
    },
    {
        "card_id": "q1",
        "card_type": "quiz",
        "title": "Principles Check",
        "content": "Which statement best describes the relationship between principles and tactics in Startup Fundraising Fundamentals?",
        "details": {
            "options": [
                "Tactics are more important — they produce immediate results",
                "Principles are more important — they enable you to generate and evaluate tactics",
                "They are equally important and should be learned simultaneously",
                "Tactics should be mastered first, then principles can be inferred from experience",
            ],
            "correctAnswer": 1,
            "explanation": "Principles enable you to generate new tactics and evaluate existing ones. Tactics learned without principles cannot be adapted when context changes. The practitioner who understands principles can always create new tactics — the one who only knows tactics is lost when the environment shifts.",
        },
        "points": 15,
        "order": 5,
    },
    {
        "card_id": "k4",
        "card_type": "knowledge",
        "title": "Building Your System",
        "content": "Individual skills in Startup Fundraising Fundamentals compound when organized into a system. A system does not rely on motivation — it runs on structure.",
        "details": {
            "explanation": "System components for Startup Fundraising Fundamentals:\n1. Input: the information, habits, or triggers that initiate the process\n2. Process: the repeatable steps you follow\n3. Output: the deliverable or result\n4. Measurement: the metric that tells you if it worked\n5. Review: the scheduled time to analyze and improve\n\nA system without measurement drifts. A system without review stagnates. Both together compound.",
            "example": "The difference between a practitioner who improves consistently and one who plateaus is almost always the presence of a review loop. Weekly review of results + deliberate adjustment is the engine of compounding improvement.",
            "whyItMatters": "In Startup Fundraising Fundamentals, the practitioner with a system beats the one with talent every time at scale.",
        },
        "points": 10,
        "order": 6,
    },
    {
        "card_id": "q2",
        "card_type": "quiz",
        "title": "System Thinking",
        "content": "You have applied a framework twice with inconsistent results. What is the most likely root cause?",
        "details": {
            "options": [
                "The framework does not work for your situation",
                "You are applying it inconsistently or skipping steps",
                "You need a more advanced framework",
                "The results just take longer to appear",
            ],
            "correctAnswer": 1,
            "explanation": "Inconsistent application is the most common cause of inconsistent results. Before abandoning a framework, audit your application: did you skip steps? Did you adapt it before mastering the original? Consistency precedes optimization.",
        },
        "points": 15,
        "order": 7,
    },
    {
        "card_id": "d1",
        "card_type": "discussion",
        "title": "Your Biggest Challenge",
        "content": "What is the single most frustrating or confusing aspect of Startup Fundraising Fundamentals in your current work? What have you tried? What has and has not worked?",
        "details": {
            "discussionGoal": "Naming a specific challenge is the first step to solving it. Generic problems stay stuck. Specific, named problems attract targeted solutions from others with exactly that experience.",
            "followUp": "After reading others responses: who faces a similar challenge? What solution resonated? How will you apply it in the next 7 days?",
        },
        "points": 15,
        "order": 8,
    },
    {
        "card_id": "a2",
        "card_type": "action",
        "title": "Design Your Personal System",
        "content": "Build a repeatable personal system for Startup Fundraising Fundamentals: weekly inputs, process steps, outputs, and one KPI. It must be simple enough to follow consistently on a bad week.",
        "details": {
            "timeLimit": "25 minutes",
            "expectedOutput": "One-page system: inputs (what triggers it), process (numbered steps), outputs (what you produce), KPI (what you track weekly). Maximum 10 steps total.",
            "instructorTip": "Simplicity is not laziness — it is the only way to achieve consistency. A perfect system followed 60% of the time is worse than a simple system followed 95% of the time. Start with fewer steps than you think you need.",
        },
        "points": 25,
        "order": 9,
    },
    {
        "card_id": "p1",
        "card_type": "power",
        "title": "Teach to Learn",
        "content": "Play this card: write a 200-word explanation of the most important concept in this course for someone who knows nothing about it. Post it. Others rate clarity, accuracy, and accessibility.",
        "details": {
            "usageRule": "Post your explanation. Others rate 1-10 and explain one thing that was unclear or could be simpler. Revise based on feedback. The final version becomes your personal teaching asset for this concept.",
            "learningEffect": "The protege effect: teaching forces you to organize and expose gaps in your knowledge. Questions from beginners reveal the assumptions you did not know you were making.",
        },
        "points": 0,
        "order": 10,
    },
]


class Command(BaseCommand):
    help = "Seed: Startup Fundraising Fundamentals"

    def add_arguments(self, parser):
        parser.add_argument("--dry-run", action="store_true")

    def handle(self, *args, **options):
        from api.courses.publish_guard import allow_ungated_publish

        with allow_ungated_publish():  # staff-only seed: curated courses are created as published
            return self._handle_seed(*args, **options)

    def _handle_seed(self, *args, **options):
        instructor = (
            User.objects.filter(is_superuser=True).first() or User.objects.first()
        )
        if not instructor:
            self.stderr.write("No users found.")
            return
        slug = COURSE["slug"]
        if Course.objects.filter(slug=slug).exists():
            self.stdout.write(self.style.WARNING(f"Already exists: {COURSE['title']}"))
            return
        cat_slug = COURSE.pop("category_slug")
        category = (
            CourseCategory.objects.filter(slug=cat_slug).first()
            or CourseCategory.objects.filter(parent__isnull=False).first()
        )
        course = Course.objects.create(
            **{k: v for k, v in COURSE.items()},
            category=category,
            instructor=instructor,
            published_at=timezone.now(),
        )
        Card.objects.bulk_create(
            [
                Card(
                    course=course,
                    **{k: v for k, v in c.items() if k != "is_preview"},
                    is_preview=c.get("is_preview", False),
                    is_active=True,
                )
                for c in CARDS
            ]
        )
        course.calculate_totals()
        self._apply_arabic(course)
        COURSE["category_slug"] = cat_slug
        self.stdout.write(
            self.style.SUCCESS(f"Created: {course.title} -- {course.total_cards} cards")
        )

    def _apply_arabic(self, course):
        import json
        from pathlib import Path

        ar_file = Path(__file__).parent / "seed_c46_ar.json"
        if not ar_file.exists():
            return 0

        data = json.loads(ar_file.read_text(encoding="utf-8"))
        count = 0

        course_data = data.get("courses", {}).get(course.slug, {})
        for field, value in course_data.items():
            setattr(course, field, value)
            count += 1
        if course_data:
            course.save()

        cards_data = data.get("cards", {}).get(course.slug, {})
        for card_id, card_fields in cards_data.items():
            try:
                card = Card.objects.get(course=course, card_id=card_id)
                for field, value in card_fields.items():
                    setattr(card, field, value)
                    count += 1
                card.save()
            except Card.DoesNotExist:
                pass

        return count
