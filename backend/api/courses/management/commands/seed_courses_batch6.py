"""
Management command: seed_courses_batch6
Adds 1 new course:
  1. Copywriting That Converts  (Business > Marketing)

Usage:
    python manage.py seed_courses_batch6
    python manage.py seed_courses_batch6 --dry-run
"""

from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.utils import timezone
from api.courses.models import CourseCategory, Course, Card

User = get_user_model()

COURSE = {
    "title": "Copywriting That Converts",
    "slug": "copywriting-that-converts",
    "subtitle": "Write Words That Make People Act",
    "description": (
        "Great copy is not about writing — it's about understanding people. "
        "This course teaches you the frameworks, formulas, and psychological triggers "
        "behind copy that gets clicks, drives sign-ups, and generates sales. "
        "From landing pages to emails to social ads, you'll write with purpose and precision."
    ),
    "category_slug": "digital-marketing",
    "difficulty": "beginner",
    "pricing_type": "one_time",
    "price": "49.00",
    "duration_hours": 6,
    "age_group": "18+",
    "language": "en",
    "learning_outcomes": [
        "Understand what makes people click, buy, and sign up",
        "Write headlines that stop the scroll",
        "Apply the AIDA and PAS copywriting formulas",
        "Craft a landing page that converts cold traffic",
        "Write email subject lines with 40%+ open rates",
    ],
    "status": "published",
    "is_featured": False,
}

CARDS = [
    {
        "card_id": "k1",
        "card_type": "knowledge",
        "title": "Copywriting vs Content Writing",
        "content": "Content writing informs. Copywriting converts. One builds an audience — the other moves them to act. Both matter, but they are not the same skill.",
        "details": {
            "explanation": (
                "Content writing: blog posts, articles, guides. Goal: educate and build trust over time.\n\n"
                "Copywriting: ads, landing pages, emails, CTAs. Goal: trigger a specific action NOW.\n\n"
                "The key difference: copywriting has a direct, measurable outcome. "
                "You can A/B test a headline and know within 48 hours which one makes more money. "
                "Great copywriters think like salespeople, write like humans, "
                "and test like scientists."
            ),
            "example": (
                "Content: 'The Ultimate Guide to Cold Brew Coffee' (builds trust, gets SEO traffic)\n"
                "Copy: 'Try our cold brew free for 7 days — cancel anytime.' (drives sign-ups)\n\n"
                "Both use writing. One is a long game. The other is a conversion machine."
            ),
            "whyItMatters": (
                "A skilled copywriter can earn $50k–$200k+ per year as a freelancer. "
                "One great sales page can generate millions. "
                "Gary Halbert's 'coat of arms' letter mailed to 600,000 people "
                "generated $7 million from a single piece of copy."
            ),
        },
        "points": 10,
        "order": 1,
        "is_preview": True,
    },
    {
        "card_id": "k2",
        "card_type": "knowledge",
        "title": "The AIDA Formula",
        "content": "AIDA is the backbone of almost every piece of effective copy ever written: Attention → Interest → Desire → Action.",
        "details": {
            "explanation": (
                "Attention: Stop the scroll. Your headline must earn the next sentence.\n"
                "Interest: Make it relevant. Connect to a problem or desire they already have.\n"
                "Desire: Build want. Show the transformation — not the features, the outcome.\n"
                "Action: Tell them exactly what to do next. One CTA. Be specific.\n\n"
                "Every great ad, email, or landing page follows this flow — "
                "even if the writer didn't know it had a name."
            ),
            "example": (
                "A → 'You're losing $500/month on ads that don't convert.'\n"
                "I → 'Most business owners run ads to their homepage. That's the problem.'\n"
                "D → 'Our landing page audit has helped 200+ businesses cut ad waste by 40%.'\n"
                "A → 'Book your free 20-minute audit — spots fill up fast.'"
            ),
            "whyItMatters": (
                "Without structure, copy rambles. With AIDA, every sentence has a job. "
                "You can audit any piece of copy by asking: "
                "does it grab attention, hold interest, build desire, and trigger action? "
                "If any link breaks, the whole chain fails."
            ),
        },
        "points": 10,
        "order": 2,
    },
    {
        "card_id": "k3",
        "card_type": "knowledge",
        "title": "Writing Headlines That Stop the Scroll",
        "content": "80% of people read the headline. Only 20% read the rest. If your headline fails, nothing else matters — no matter how good the copy beneath it is.",
        "details": {
            "explanation": (
                "The 4 U's of a great headline:\n"
                "• Useful: Does it promise a clear benefit?\n"
                "• Urgent: Is there a reason to read now?\n"
                "• Unique: Does it stand out from everything else they're reading?\n"
                "• Ultra-specific: Specific numbers and details outperform vague claims.\n\n"
                "Proven headline formulas:\n"
                "• How to [result] without [pain] — 'How to lose 10kg without giving up carbs'\n"
                "• [Number] ways to [outcome] — '7 ways to double your email open rate'\n"
                "• The secret to [desire] — 'The secret to landing clients while you sleep'"
            ),
            "example": (
                "Weak: 'Improve Your Writing'\n"
                "Strong: 'How to Write Emails That Get Replied to in Under 10 Minutes'\n\n"
                "Weak: 'Our Software is Fast'\n"
                "Strong: 'Cut Your Reporting Time from 4 Hours to 20 Minutes — Guaranteed'"
            ),
            "whyItMatters": (
                "Copyblogger found that 6x more people read the headline than the body copy. "
                "Changing one headline increased conversions by 307% in a famous case study — "
                "same page, same offer, same traffic. Just different words at the top."
            ),
        },
        "points": 10,
        "order": 3,
    },
    {
        "card_id": "a1",
        "card_type": "action",
        "title": "Rewrite 3 Weak Headlines",
        "content": "Rewrite these 3 headlines using the 4 U's framework:\n1. 'Great Coffee'\n2. 'Learn Programming'\n3. 'We Help Businesses Grow'",
        "details": {
            "timeLimit": "15 minutes",
            "expectedOutput": (
                "3 rewritten headlines — one for each original. "
                "For each, write the headline AND a one-sentence explanation of "
                "which U's you applied (Useful / Urgent / Unique / Ultra-specific)."
            ),
            "instructorTip": (
                "Add a number: '3 cups of our cold brew = more focus than 2 Red Bulls.'\n"
                "Add a specific outcome: 'Go from zero to your first Python app in 7 days.'\n"
                "Add a pain point: 'Stop losing clients to competitors with better websites.'\n"
                "Specificity is the single most reliable way to improve any headline."
            ),
        },
        "points": 20,
        "order": 4,
    },
    {
        "card_id": "q1",
        "card_type": "quiz",
        "title": "AIDA in Action",
        "content": "You're writing a Facebook ad for an online yoga course. Your second paragraph reads: 'Most people quit yoga in week 2 because the beginner classes move too fast for real beginners.' Which AIDA stage is this?",
        "details": {
            "options": [
                "Attention — it grabs the reader",
                "Interest — it identifies a relevant problem they recognize",
                "Desire — it builds want for the product",
                "Action — it pushes them to click",
            ],
            "correctAnswer": 1,
            "explanation": (
                "This is Interest — it agitates a problem the reader already feels. "
                "'Yes, that's exactly why I quit!' is the internal reaction. "
                "Interest builds relevance: it bridges attention to desire "
                "by showing you understand their experience."
            ),
        },
        "points": 15,
        "order": 5,
    },
    {
        "card_id": "k4",
        "card_type": "knowledge",
        "title": "PAS — The Formula for Problem-First Copy",
        "content": "PAS (Problem → Agitate → Solution) is the most powerful short-form copywriting formula. It works because it leads with pain, not product.",
        "details": {
            "explanation": (
                "Problem: Name the exact problem your reader has. Be specific.\n"
                "Agitate: Make the problem feel real and urgent. Describe what happens if it goes unsolved.\n"
                "Solution: Present your product/service as the relief.\n\n"
                "Why it works: people are more motivated by avoiding pain than gaining pleasure. "
                "PAS talks to the emotional brain first — the part that actually makes decisions."
            ),
            "example": (
                "Problem: 'Your website looks great — but it's not converting visitors into customers.'\n"
                "Agitate: 'Every day, potential clients land on your site, look around, and leave. "
                "Your competitors get the sale. You get the bounce.'\n"
                "Solution: 'Our conversion copywriting service rewrites your key pages "
                "to turn visitors into leads — or your money back.'"
            ),
            "whyItMatters": (
                "AIDA is great for longer copy. PAS is perfect for short ads, "
                "email openers, and social posts. "
                "Learn both and you can write for any format, any platform, any audience."
            ),
        },
        "points": 10,
        "order": 6,
    },
    {
        "card_id": "q2",
        "card_type": "quiz",
        "title": "Headline Strength Quiz",
        "content": "Which headline is strongest according to the 4 U's framework?",
        "details": {
            "options": [
                "'Quality Accounting Services for Your Business'",
                "'Save Money on Taxes'",
                "'How Cairo Freelancers Save an Average of 12,000 EGP in Taxes Every Year'",
                "'Professional Tax Help — Call Us Today'",
            ],
            "correctAnswer": 2,
            "explanation": (
                "Option C wins on all 4 U's: "
                "Useful (saves money on taxes), "
                "Urgent (implied — you're losing money every year you don't), "
                "Unique (specific to Cairo freelancers), "
                "Ultra-specific (12,000 EGP — a real number beats 'save money' every time). "
                "The others are generic, vague, or feature-focused."
            ),
        },
        "points": 15,
        "order": 7,
    },
    {
        "card_id": "d1",
        "card_type": "discussion",
        "title": "Copy That Made You Buy",
        "content": "Think of the last time a piece of writing — an ad, an email, a landing page — made you click or buy something you weren't planning to. What specifically made it work?",
        "details": {
            "discussionGoal": (
                "The best way to learn copywriting is to reverse-engineer copy that moved you. "
                "You are the target audience for someone — understanding why you bought "
                "teaches you why others buy too."
            ),
            "followUp": (
                "Now the flip side: share a piece of copy you've seen recently "
                "that was obviously trying to sell you something but completely failed. "
                "What went wrong? Which AIDA or PAS stage broke down?"
            ),
        },
        "points": 15,
        "order": 8,
    },
    {
        "card_id": "a2",
        "card_type": "action",
        "title": "Write a PAS Landing Page Section",
        "content": "Pick a product or service (yours or imagined). Write a PAS section for its landing page — Problem (2 sentences), Agitate (3 sentences), Solution (2 sentences). Total: under 100 words.",
        "details": {
            "timeLimit": "25 minutes",
            "expectedOutput": (
                "A labeled PAS block (mark each section clearly). "
                "Under 100 words total. "
                "The Problem must name a specific, real pain. "
                "The Agitate must make it feel urgent. "
                "The Solution must present a clear, believable outcome."
            ),
            "instructorTip": (
                "The Agitate section is where most beginners are too gentle. "
                "Lean into the pain — what's the cost of NOT solving this? "
                "Lost time? Lost money? Embarrassment? Missed opportunity? "
                "Make it uncomfortable enough that the solution feels like relief, not a sales pitch."
            ),
        },
        "points": 25,
        "order": 9,
    },
    {
        "card_id": "p1",
        "card_type": "power",
        "title": "Copy Critique — Tear It Apart",
        "content": "Play this card to sharpen your eye: post any real piece of copy (an ad, email, or landing page excerpt). Another learner will dissect it using AIDA or PAS and rate it 1-10.",
        "details": {
            "usageRule": (
                "Post a screenshot or paste copy from a real ad/email/page in the discussion. "
                "Another learner responds with: framework used, rating 1-10, "
                "the weakest stage, and one specific rewrite suggestion."
            ),
            "learningEffect": (
                "Critiquing copy is the fastest path to writing better copy. "
                "Every time you analyze someone else's work with a framework, "
                "the framework becomes instinctive in your own writing."
            ),
        },
        "points": 0,
        "order": 10,
    },
]


class Command(BaseCommand):
    help = "Seed 1 new course: Copywriting That Converts"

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

        ar_file = Path(__file__).parent / "seed_courses_batch6_ar.json"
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
