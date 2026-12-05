"""
Management command: seed_courses_batch11
Adds 1 new course:
  1. Growth Mindset & Resilience  (Personal Development > Productivity)
"""

from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.utils import timezone
from api.courses.models import CourseCategory, Course, Card

User = get_user_model()

COURSE = {
    "title": "Growth Mindset & Resilience",
    "slug": "growth-mindset-resilience",
    "subtitle": "Rewire How You Handle Failure, Feedback, and Hard Things",
    "description": (
        "Your mindset is the operating system everything else runs on. "
        "A fixed mindset turns setbacks into identity threats. "
        "A growth mindset turns them into data. "
        "This course teaches the science behind resilience, "
        "how to reframe failure, handle criticism without collapsing, "
        "and build the mental habits that compound over a lifetime."
    ),
    "category_slug": "productivity",
    "difficulty": "beginner",
    "pricing_type": "free",
    "price": "0.00",
    "duration_hours": 4,
    "age_group": "16+",
    "language": "en",
    "learning_outcomes": [
        "Understand the neuroscience behind fixed vs growth mindset",
        "Reframe failure as feedback using a repeatable process",
        "Handle criticism without becoming defensive or crushed",
        "Build a daily resilience practice in under 10 minutes",
        "Identify and interrupt your fixed mindset triggers",
    ],
    "status": "published",
    "is_featured": False,
}

CARDS = [
    {
        "card_id": "k1",
        "card_type": "knowledge",
        "title": "Fixed vs Growth Mindset",
        "content": "Carol Dweck's 30-year Stanford research found one belief separates people who thrive from those who stagnate: whether they think ability is fixed or developable.",
        "details": {
            "explanation": (
                "Fixed mindset beliefs:\n"
                "• 'I'm either good at this or I'm not'\n"
                "• Avoids challenges (might expose lack of ability)\n"
                "• Gives up after setbacks\n"
                "• Threatened by others' success\n"
                "• Ignores useful feedback\n\n"
                "Growth mindset beliefs:\n"
                "• 'I can't do this YET'\n"
                "• Embraces challenges (growth opportunity)\n"
                "• Persists through setbacks\n"
                "• Inspired by others' success\n"
                "• Seeks feedback actively\n\n"
                "Key insight: mindset is not a personality trait. "
                "It's a habit of thinking — and habits can be changed."
            ),
            "example": (
                "Two students fail a math test.\n\n"
                "Fixed: 'I'm just not a math person.' Stops trying.\n"
                "Growth: 'I haven't mastered this yet. What did I miss?' Studies differently.\n\n"
                "Same failure. Different response. Completely different outcome over time."
            ),
            "whyItMatters": (
                "Dweck's research showed that students taught growth mindset "
                "improved their grades significantly — while control groups didn't. "
                "The mindset shift alone changed academic performance. "
                "Same principle applies to careers, businesses, and relationships."
            ),
        },
        "points": 10,
        "order": 1,
        "is_preview": True,
    },
    {
        "card_id": "k2",
        "card_type": "knowledge",
        "title": "The Neuroscience of Learning from Failure",
        "content": "Your brain physically changes every time you struggle and push through. Failure isn't a sign you can't — it's the mechanism by which you grow.",
        "details": {
            "explanation": (
                "Neuroplasticity: the brain's ability to rewire itself through experience.\n\n"
                "When you struggle with something hard:\n"
                "1. Neurons fire and form new connections\n"
                "2. Myelin wraps around those connections, making them faster\n"
                "3. The skill becomes easier — you've literally changed your brain\n\n"
                "This only happens when you're at the edge of your ability — "
                "in the 'desirable difficulty' zone. "
                "Easy tasks don't build new connections. "
                "Avoiding hard things stunts brain growth."
            ),
            "example": (
                "A study of London taxi drivers found their hippocampus "
                "(spatial memory area) was measurably larger than average — "
                "grown through years of navigating complex streets.\n\n"
                "Your brain is not fixed hardware. "
                "It's more like a muscle: it grows with use, atrophies without it."
            ),
            "whyItMatters": (
                "Every time you avoid a hard conversation, a difficult task, "
                "or a scary opportunity — you're not protecting yourself. "
                "You're stunting your brain's growth. "
                "Struggle is literally the mechanism of becoming more capable."
            ),
        },
        "points": 10,
        "order": 2,
    },
    {
        "card_id": "k3",
        "card_type": "knowledge",
        "title": "The Failure Reframe — 4 Questions",
        "content": "Resilient people don't avoid failure — they process it differently. This 4-question framework turns any setback into a structured learning event.",
        "details": {
            "explanation": (
                "After any failure or setback, ask:\n\n"
                "1. What actually happened? (Facts only — no story, no judgment)\n"
                "2. What did I expect to happen? (Reveals the gap in your model)\n"
                "3. What specifically caused the gap? (Root cause, not surface blame)\n"
                "4. What will I do differently next time? (One concrete change)\n\n"
                "The goal is not to feel better immediately — "
                "it's to extract the maximum learning in minimum time."
            ),
            "example": (
                "You pitched a client and lost the deal.\n\n"
                "1. What happened: They went with a cheaper competitor.\n"
                "2. Expected: They'd choose quality over price.\n"
                "3. Gap: I never asked about their budget. I assumed it wasn't the constraint.\n"
                "4. Next time: Ask 'what does your budget look like for this?' in the first 5 minutes.\n\n"
                "That's a lesson. Not a wound."
            ),
            "whyItMatters": (
                "Most people process failure emotionally and unproductively for days. "
                "This framework compresses that to 10 minutes. "
                "Over a year, someone who runs this process consistently accumulates "
                "10x more useful lessons than someone who just 'moves on.'"
            ),
        },
        "points": 10,
        "order": 3,
    },
    {
        "card_id": "a1",
        "card_type": "action",
        "title": "Reframe a Recent Failure",
        "content": "Think of a real failure, rejection, or setback from the past 6 months. Run it through the 4-question reframe framework. Write each answer clearly.",
        "details": {
            "timeLimit": "20 minutes",
            "expectedOutput": (
                "4 written answers — one per question. "
                "Keep question 1 strictly factual (no adjectives, no emotions). "
                "Question 3 should identify a root cause, not a scapegoat. "
                "Question 4 must be ONE specific, actionable change — not a vague intention."
            ),
            "instructorTip": (
                "The hardest part is question 1 — staying factual. "
                "Most people write: 'I totally bombed the presentation and everyone judged me.' "
                "That's story, not fact. "
                "Fact: 'The client interrupted twice and didn't proceed.' "
                "Strip out all interpretation. Just what happened."
            ),
        },
        "points": 20,
        "order": 4,
    },
    {
        "card_id": "q1",
        "card_type": "quiz",
        "title": "Mindset Identification",
        "content": "A designer receives critical feedback on their work: 'This layout doesn't work — the hierarchy is confusing.' Which response reflects a growth mindset?",
        "details": {
            "options": [
                "'They just don't appreciate good design.'",
                "'I'm clearly not cut out for this.'",
                "'What specifically is confusing about it? I want to fix it.'",
                "'I'll change it, but I still think I was right.'",
            ],
            "correctAnswer": 2,
            "explanation": (
                "Option C seeks specific information to improve — "
                "that's pure growth mindset: feedback is data, not a verdict. "
                "Option A is defensive (fixed). "
                "Option B is self-defeating (fixed). "
                "Option D is compliance without learning — change without growth."
            ),
        },
        "points": 15,
        "order": 5,
    },
    {
        "card_id": "k4",
        "card_type": "knowledge",
        "title": "The Power of 'Yet'",
        "content": "The single most powerful word in a growth mindset vocabulary is 'yet.' It transforms a closed statement into an open one — and changes what your brain does next.",
        "details": {
            "explanation": (
                "Fixed: 'I can't do public speaking.'\n"
                "Growth: 'I can't do public speaking YET.'\n\n"
                "The difference: 'yet' signals that the current state is temporary — "
                "a point on a journey, not a destination.\n\n"
                "Brain science: the word 'yet' activates the prefrontal cortex "
                "(planning, problem-solving) instead of the amygdala (threat response). "
                "It literally changes which part of your brain engages with the challenge."
            ),
            "example": (
                "Dweck ran an experiment: students who failed a test were told either:\n"
                "A) 'You failed'\n"
                "B) 'You haven't mastered this yet'\n\n"
                "Group B worked harder, tried more strategies, and improved more. "
                "One word. Measurable difference in behavior and outcome."
            ),
            "whyItMatters": (
                "Language shapes thought. Thought shapes behavior. Behavior shapes outcomes. "
                "Changing 'I can't' to 'I can't yet' seems trivial. "
                "Applied consistently over months and years, it changes the trajectory of a life."
            ),
        },
        "points": 10,
        "order": 6,
    },
    {
        "card_id": "q2",
        "card_type": "quiz",
        "title": "Neuroplasticity Quiz",
        "content": "According to neuroscience, when does the brain form the strongest new neural connections?",
        "details": {
            "options": [
                "When you review material you already know well",
                "When you sleep after learning something easy",
                "When you struggle at the edge of your current ability",
                "When you feel relaxed and unstressed",
            ],
            "correctAnswer": 2,
            "explanation": (
                "Desirable difficulty — struggling just beyond your current ability — "
                "triggers the strongest neural growth. "
                "This is why easy practice doesn't build skill fast: "
                "no struggle = no new connections. "
                "The discomfort of not knowing is literally brain growth happening."
            ),
        },
        "points": 15,
        "order": 7,
    },
    {
        "card_id": "d1",
        "card_type": "discussion",
        "title": "Your Fixed Mindset Trigger",
        "content": "Everyone has domains where they default to a fixed mindset — where they say 'I'm just not good at this' and stop trying. What's yours? What triggered it, and what would it mean if it wasn't fixed?",
        "details": {
            "discussionGoal": (
                "Self-awareness is the first step to change. "
                "Most people know their growth mindset domains (things they try hard at). "
                "Fewer people honestly identify their fixed mindset domains. "
                "Naming yours out loud is the beginning of changing it."
            ),
            "followUp": (
                "Pick the fixed mindset domain you named. "
                "Rewrite your belief about it using 'yet.' "
                "Then name one small action — something you could do this week — "
                "to take one step toward growth in that area."
            ),
        },
        "points": 15,
        "order": 8,
    },
    {
        "card_id": "a2",
        "card_type": "action",
        "title": "Design Your Resilience Practice",
        "content": "Build a personal 10-minute daily resilience routine. It should include: one reflection prompt, one 'yet' reframe, and one micro-challenge (something slightly uncomfortable you'll do today).",
        "details": {
            "timeLimit": "25 minutes",
            "expectedOutput": (
                "A written daily routine with 3 parts:\n"
                "1. Reflection prompt (one question you'll ask yourself each morning)\n"
                "2. 'Yet' reframe (one fixed belief you're converting to a growth statement)\n"
                "3. Micro-challenge (one slightly uncomfortable action for today)\n\n"
                "The whole thing should take under 10 minutes to run daily. "
                "Simple enough to actually do. Not a masterplan — a practice."
            ),
            "instructorTip": (
                "Good reflection prompts:\n"
                "'What's one thing I avoided yesterday out of fear?'\n"
                "'What would I attempt if I knew I couldn't fail?'\n"
                "'What feedback have I been ignoring?'\n\n"
                "Micro-challenges: send the scary email, ask one question in a meeting, "
                "do 5 minutes of the thing you've been putting off. "
                "Small and consistent beats ambitious and sporadic."
            ),
        },
        "points": 25,
        "order": 9,
    },
    {
        "card_id": "p1",
        "card_type": "power",
        "title": "The Vulnerability Card",
        "content": "Play this card for double points on your next discussion. Condition: share something you genuinely believe you're bad at — and commit to one specific action to change it this week.",
        "details": {
            "usageRule": (
                "Post: the skill or domain you believe you're bad at, "
                "why you believe that (its origin if you know it), "
                "and one concrete action you'll take this week to challenge that belief. "
                "Then claim double points on your next discussion card."
            ),
            "learningEffect": (
                "Vulnerability is not weakness — it's the starting point for change. "
                "Saying 'I'm bad at X and here's what I'm doing about it' "
                "activates accountability, invites support, and breaks the shame loop "
                "that keeps fixed mindset beliefs alive."
            ),
        },
        "points": 0,
        "order": 10,
    },
]


class Command(BaseCommand):
    help = "Seed 1 new course: Growth Mindset & Resilience"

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

        ar_file = Path(__file__).parent / "seed_courses_batch11_ar.json"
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
