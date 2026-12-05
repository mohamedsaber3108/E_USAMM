"""
Management command: seed_courses_batch14
Adds 1 new course:
  1. Product Management Fundamentals  (Business > Entrepreneurship)
"""

from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.utils import timezone
from api.courses.models import CourseCategory, Course, Card

User = get_user_model()

COURSE = {
    "title": "Product Management Fundamentals",
    "slug": "product-management-fundamentals",
    "subtitle": "Think Like a PM, Build What Users Actually Need",
    "description": (
        "Product managers sit at the intersection of business, technology, and user experience. "
        "They decide what gets built, why, and in what order — without managing anyone directly. "
        "This course covers the core PM toolkit: user research, writing specs, "
        "prioritization frameworks, roadmapping, and working with engineers and designers "
        "to ship products people love."
    ),
    "category_slug": "entrepreneurship",
    "difficulty": "intermediate",
    "pricing_type": "one_time",
    "price": "64.00",
    "duration_hours": 9,
    "age_group": "20+",
    "language": "en",
    "learning_outcomes": [
        "Understand the PM role and how it differs from project management",
        "Write user stories and acceptance criteria engineers actually understand",
        "Prioritize features using the RICE and MoSCoW frameworks",
        "Build a product roadmap that aligns teams and stakeholders",
        "Conduct user interviews that surface real problems, not opinions",
    ],
    "status": "published",
    "is_featured": False,
}

CARDS = [
    {
        "card_id": "k1",
        "card_type": "knowledge",
        "title": "What Does a Product Manager Actually Do?",
        "content": "A PM is the CEO of the product — without the authority. They own the 'why' and 'what', partner with engineers on 'how', and are accountable for outcomes without controlling resources.",
        "details": {
            "explanation": (
                "What PMs own:\n"
                "• Product vision and strategy (where are we going and why)\n"
                "• The roadmap (what we're building and in what order)\n"
                "• User and market understanding (who has this problem and how bad is it)\n"
                "• Prioritization (what NOT to build is as important as what to build)\n"
                "• Success metrics (how do we know if this feature worked)\n\n"
                "What PMs don't own:\n"
                "• How it's built (engineering)\n"
                "• How it looks (design, though they collaborate closely)\n"
                "• Sales or marketing (though they enable both)\n\n"
                "The PM sits at the center of a Venn diagram: Business + Tech + User Experience."
            ),
            "example": (
                "When Spotify decided to add podcasts, a PM:\n"
                "• Researched why users wanted audio content beyond music\n"
                "• Defined what 'podcasts on Spotify' actually means (discovery, playback, subscriptions)\n"
                "• Wrote the specs engineers built from\n"
                "• Defined success: podcast listening hours, new user acquisition\n"
                "• Prioritized which features shipped in v1 vs later\n\n"
                "They didn't build it. They made sure the right thing got built."
            ),
            "whyItMatters": (
                "PM is one of the highest-paid, highest-impact roles in tech. "
                "Average PM salary in the US: $130k-$180k. "
                "Senior PM at FAANG: $300k+. "
                "But the skills are also essential for founders, freelancers, and anyone "
                "who builds products — you ARE the PM."
            ),
        },
        "points": 10,
        "order": 1,
        "is_preview": True,
    },
    {
        "card_id": "k2",
        "card_type": "knowledge",
        "title": "User Stories — The Language of Product",
        "content": "A user story is a simple sentence that captures a user's need from their perspective. It's the foundation of every feature you'll ever build.",
        "details": {
            "explanation": (
                "Format: As a [type of user], I want to [action], so that [benefit].\n\n"
                "Good user story: 'As a freelancer, I want to send automated payment reminders, "
                "so that I don't have to chase clients manually.'\n\n"
                "Acceptance criteria: the conditions that must be true for the story to be 'done'.\n"
                "Example:\n"
                "• Reminder sends automatically 7 days after invoice due date\n"
                "• User can customize reminder message\n"
                "• Reminder includes payment link\n"
                "• User receives confirmation when reminder is sent\n\n"
                "INVEST criteria for good stories:\n"
                "Independent, Negotiable, Valuable, Estimable, Small, Testable"
            ),
            "example": (
                "Bad story: 'As a user, I want a better dashboard.'\n"
                "→ Vague, unmeasurable, no clear value\n\n"
                "Good story: 'As a sales manager, I want to see my team's weekly call volume "
                "on the main dashboard, so that I can identify underperforming reps without "
                "pulling a separate report.'\n"
                "→ Specific user, specific action, specific business value"
            ),
            "whyItMatters": (
                "Vague requirements are the #1 cause of features that miss the mark. "
                "A well-written user story with clear acceptance criteria "
                "means engineers build the right thing the first time — "
                "saving weeks of rework."
            ),
        },
        "points": 10,
        "order": 2,
    },
    {
        "card_id": "k3",
        "card_type": "knowledge",
        "title": "Prioritization — RICE Framework",
        "content": "You will always have more ideas than time. Prioritization is how PMs make the hardest decision in product: what NOT to build.",
        "details": {
            "explanation": (
                "RICE Score = (Reach × Impact × Confidence) / Effort\n\n"
                "Reach: How many users does this affect per month? (number)\n"
                "Impact: How much does it move the needle per user? (0.25=minimal to 3=massive)\n"
                "Confidence: How sure are you about your estimates? (50%=low, 100%=high)\n"
                "Effort: How many person-months to build? (number)\n\n"
                "Features with the highest RICE score ship first."
            ),
            "example": (
                "Feature A — Bulk email import:\n"
                "Reach: 500 users/month | Impact: 2 | Confidence: 80% | Effort: 1 month\n"
                "RICE = (500 × 2 × 0.8) / 1 = 800\n\n"
                "Feature B — Dark mode:\n"
                "Reach: 2000 users/month | Impact: 0.25 | Confidence: 90% | Effort: 0.5 months\n"
                "RICE = (2000 × 0.25 × 0.9) / 0.5 = 900\n\n"
                "Dark mode wins — even though it seems trivial — because it affects more users "
                "at lower effort. RICE removes gut-feel debates."
            ),
            "whyItMatters": (
                "Prioritization debates without a framework become political — "
                "the loudest voice or highest title wins. "
                "RICE makes the conversation data-driven. "
                "It's not perfect, but it's defensible and consistent."
            ),
        },
        "points": 10,
        "order": 3,
    },
    {
        "card_id": "a1",
        "card_type": "action",
        "title": "Write 3 User Stories",
        "content": "Pick any product you use daily (app, website, tool). Identify 3 things it could do better. Write a user story + 3 acceptance criteria for each improvement.",
        "details": {
            "timeLimit": "25 minutes",
            "expectedOutput": (
                "3 user stories in proper format: 'As a [user], I want [action], so that [benefit].'\n"
                "Under each: 3 acceptance criteria (bullet points starting with a verb).\n"
                "Total: 3 stories × 3 ACs = 9 criteria."
            ),
            "instructorTip": (
                "The 'so that' clause is where most beginners struggle — "
                "they describe a feature instead of a benefit.\n\n"
                "Wrong: '...so that I can use the feature.'\n"
                "Right: '...so that I save 20 minutes per week on X.'\n\n"
                "Acceptance criteria should be testable: "
                "a QA engineer should be able to look at your AC and know exactly "
                "what to test and what pass/fail looks like."
            ),
        },
        "points": 20,
        "order": 4,
    },
    {
        "card_id": "q1",
        "card_type": "quiz",
        "title": "RICE Prioritization Quiz",
        "content": "Feature X has RICE: Reach=1000, Impact=1, Confidence=70%, Effort=2 months. What is its RICE score?",
        "details": {
            "options": ["700", "350", "1400", "175"],
            "correctAnswer": 1,
            "explanation": (
                "RICE = (Reach × Impact × Confidence) / Effort\n"
                "= (1000 × 1 × 0.7) / 2\n"
                "= 700 / 2\n"
                "= 350\n\n"
                "A score of 350 means this feature moves 350 'impact-weighted users' "
                "per month of effort. Compare against other features to decide priority."
            ),
        },
        "points": 15,
        "order": 5,
    },
    {
        "card_id": "k4",
        "card_type": "knowledge",
        "title": "User Interviews — Ask This, Not That",
        "content": "Most user interviews are useless because PMs ask the wrong questions. The goal is to understand behavior and problems — not collect opinions on solutions.",
        "details": {
            "explanation": (
                "Rules of a good user interview:\n\n"
                "✅ Ask about the past (real behavior): 'Tell me about the last time you...'\n"
                "✅ Follow the problem: 'Why did that frustrate you?'\n"
                "✅ Quantify the pain: 'How often does this happen? How long does it take?'\n"
                "✅ Stay curious: 'What do you do instead?'\n\n"
                "❌ Never ask: 'Would you use a feature that does X?'\n"
                "❌ Never ask: 'How much would you pay for this?'\n"
                "❌ Never pitch your solution during the interview\n"
                "❌ Never ask leading questions: 'Don't you think it's annoying that...?'"
            ),
            "example": (
                "Wrong interview (solution-focused):\n"
                "'Would you use a tool that automatically categorizes your expenses?'\n"
                "→ Most people say yes to anything. This teaches you nothing.\n\n"
                "Right interview (problem-focused):\n"
                "'Walk me through how you handle expense tracking today.'\n"
                "'What's the most painful part of that process?'\n"
                "'How long does it take? How often?'\n"
                "→ Now you understand the real problem and can build the right solution."
            ),
            "whyItMatters": (
                "The Mom Test (Rob Fitzpatrick): your mom will lie to protect your feelings. "
                "So will users. "
                "Asking about past behavior is the only reliable signal. "
                "What people have done predicts what they will do. "
                "What they say they will do is mostly noise."
            ),
        },
        "points": 10,
        "order": 6,
    },
    {
        "card_id": "q2",
        "card_type": "quiz",
        "title": "User Interview Quiz",
        "content": "Which question is BEST to ask in a user interview about a task management app?",
        "details": {
            "options": [
                "'Would you use a feature that lets you share tasks with your team?'",
                "'Don't you find it frustrating when tasks fall through the cracks?'",
                "'Tell me about the last time a task or deadline was missed on your team. What happened?'",
                "'On a scale of 1-10, how important is task sharing to you?'",
            ],
            "correctAnswer": 2,
            "explanation": (
                "Option C asks about a specific past event — real behavior, not hypothetical intent. "
                "It opens a story that reveals context, pain, frequency, and workarounds.\n\n"
                "Option A is a solution question (leading). "
                "Option B is leading and emotional. "
                "Option D gives you a number with no context — people rate everything 7/10."
            ),
        },
        "points": 15,
        "order": 7,
    },
    {
        "card_id": "d1",
        "card_type": "discussion",
        "title": "A Feature That Shouldn't Have Been Built",
        "content": "Think of a product you use — or a product you've worked on — where a feature clearly missed the mark. Nobody uses it, it solves the wrong problem, or it made things worse. What happened? What should have been done differently?",
        "details": {
            "discussionGoal": (
                "Bad features get built when PMs skip user research, "
                "prioritize stakeholder pressure over user needs, "
                "or build solutions before understanding problems. "
                "Analyzing failures builds the judgment to avoid them."
            ),
            "followUp": (
                "Apply RICE in reverse: if someone had scored this feature properly, "
                "what would the numbers have looked like? "
                "What would a proper user interview have revealed about the real need?"
            ),
        },
        "points": 15,
        "order": 8,
    },
    {
        "card_id": "a2",
        "card_type": "action",
        "title": "Build a Mini Product Roadmap",
        "content": "Pick a real or imagined product. List 6 potential features. Score each with RICE (make reasonable estimates). Rank them. Build a 3-month roadmap with your top 3 features and explain your decisions.",
        "details": {
            "timeLimit": "35 minutes",
            "expectedOutput": (
                "A table with 6 features scored by RICE (show the math).\n"
                "Ranked list from highest to lowest RICE score.\n"
                "A 3-month roadmap: Month 1, Month 2, Month 3 — one feature per month.\n"
                "2-3 sentences explaining why you chose each feature in that order."
            ),
            "instructorTip": (
                "Don't agonize over exact numbers — make reasonable estimates and be consistent. "
                "The power of RICE isn't precision, it's the conversation it forces: "
                "'How many users does this affect? How confident are we?'\n\n"
                "Your Month 1 feature should be the one that:\n"
                "• Has the highest RICE score AND\n"
                "• Unblocks or enables the features in Month 2 and 3."
            ),
        },
        "points": 25,
        "order": 9,
    },
    {
        "card_id": "p1",
        "card_type": "power",
        "title": "PM Hot Seat 🔥",
        "content": "Play this card to simulate a real PM challenge: another learner gives you a product scenario with conflicting stakeholder demands. You have 5 minutes to present your prioritization decision and defend it.",
        "details": {
            "usageRule": (
                "Post 'PM Hot Seat: ready.' Another learner posts a scenario:\n"
                "e.g., 'CEO wants a new dashboard, Sales wants CRM integration, "
                "users are asking for mobile app. You have 2 engineers for 1 month.'\n"
                "You respond with your prioritization decision + RICE reasoning. "
                "The group challenges your logic."
            ),
            "learningEffect": (
                "Real PM work is 50% deciding what to do and 50% defending why to stakeholders. "
                "This card trains both in a safe environment. "
                "The ability to make a defensible decision under pressure — "
                "and communicate it clearly — is what separates good PMs from great ones."
            ),
        },
        "points": 0,
        "order": 10,
    },
]


class Command(BaseCommand):
    help = "Seed 1 new course: Product Management Fundamentals"

    def add_arguments(self, parser):
        parser.add_argument(
            "--dry-run", action="store_true", help="Preview without saving"
        )
        parser.add_argument("--instructor-email", type=str, default=None)

    def handle(self, *args, **options):
        from api.courses.publish_guard import allow_ungated_publish

        with allow_ungated_publish():  # staff-only seed: curated courses are created as published
            return self._handle_seed(*args, **options)

    def _handle_seed(self, *args, **options):
        dry_run = options["dry_run"]
        if dry_run:
            self.stdout.write(
                self.style.WARNING("🔍 DRY RUN — nothing will be saved.\n")
            )

        instructor_email = options.get("instructor_email")
        if instructor_email:
            try:
                instructor = User.objects.get(email=instructor_email)
            except User.DoesNotExist:
                self.stderr.write(
                    self.style.ERROR(f"❌ User not found: {instructor_email}")
                )
                return
        else:
            instructor = (
                User.objects.filter(is_superuser=True).first() or User.objects.first()
            )
            if not instructor:
                self.stderr.write(
                    self.style.ERROR(
                        "❌ No users found. Run: python manage.py createsuperuser"
                    )
                )
                return

        self.stdout.write(f"👤 Instructor: {instructor.email}\n")
        self._seed(COURSE, CARDS, instructor, dry_run)

        if not dry_run:
            self.stdout.write(
                self.style.SUCCESS("\n✅ Done! Course seeded successfully.")
            )
        else:
            self.stdout.write(
                self.style.WARNING(
                    "\n🔍 Dry run complete. Run without --dry-run to save."
                )
            )

    def _seed(self, course_data, cards_data, instructor, dry_run):
        slug = course_data["slug"]
        if Course.objects.filter(slug=slug).exists():
            self.stdout.write(
                self.style.WARNING(
                    f"⚠️  Already exists (skipped): {course_data['title']}"
                )
            )
            return

        category_slug = course_data.pop("category_slug")
        category = (
            CourseCategory.objects.filter(slug=category_slug).first()
            or CourseCategory.objects.filter(parent__isnull=False).first()
            or CourseCategory.objects.first()
        )
        if not category:
            self.stderr.write(
                self.style.ERROR("❌ No categories found. Run migrations first.")
            )
            course_data["category_slug"] = category_slug
            return

        self.stdout.write(f"📚 Course    : {course_data['title']}")
        self.stdout.write(f"   Category  : {category}")
        self.stdout.write(f"   Difficulty: {course_data['difficulty']}")
        self.stdout.write(
            f"   Pricing   : {course_data['pricing_type']} / ${course_data['price']}"
        )
        self.stdout.write(f"   Cards     : {len(cards_data)}")

        if dry_run:
            for c in cards_data:
                self.stdout.write(
                    f"   [{c['card_type'].upper():12}] {c['card_id']} — {c['title']} ({c['points']}pts)"
                )
            course_data["category_slug"] = category_slug
            return

        course = Course.objects.create(
            title=course_data["title"],
            slug=course_data["slug"],
            subtitle=course_data.get("subtitle", ""),
            description=course_data["description"],
            category=category,
            difficulty=course_data["difficulty"],
            pricing_type=course_data["pricing_type"],
            price=course_data["price"],
            duration_hours=course_data["duration_hours"],
            age_group=course_data.get("age_group", ""),
            language=course_data.get("language", "en"),
            learning_outcomes=course_data.get("learning_outcomes", []),
            prerequisites=course_data.get("prerequisites", ""),
            instructor=instructor,
            status=course_data["status"],
            is_featured=course_data.get("is_featured", False),
            published_at=(
                timezone.now() if course_data["status"] == "published" else None
            ),
        )

        Card.objects.bulk_create(
            [
                Card(
                    course=course,
                    card_id=c["card_id"],
                    card_type=c["card_type"],
                    title=c["title"],
                    content=c["content"],
                    details=c["details"],
                    points=c["points"],
                    order=c["order"],
                    is_preview=c.get("is_preview", False),
                    is_active=True,
                )
                for c in cards_data
            ]
        )

        course.calculate_totals()
        self._apply_arabic(course)
        self.stdout.write(
            self.style.SUCCESS(
                f"   ✅ Created — {course.total_cards} cards / {course.total_points} total points"
            )
        )
        course_data["category_slug"] = category_slug

    def _apply_arabic(self, course):
        import json
        from pathlib import Path

        ar_file = Path(__file__).parent / "seed_courses_batch14_ar.json"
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
