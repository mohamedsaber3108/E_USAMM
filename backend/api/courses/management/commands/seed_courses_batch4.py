"""
Management command: seed_courses_batch4
Adds 1 new course:
  1. Freelance Pricing & Proposals  (Freelancing Career Path > Niche)

Usage:
    python manage.py seed_courses_batch4
    python manage.py seed_courses_batch4 --dry-run
"""

from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.utils import timezone
from api.courses.models import CourseCategory, Course, Card

User = get_user_model()

COURSE = {
    "title": "Freelance Pricing & Proposals",
    "slug": "freelance-pricing-proposals",
    "subtitle": "Charge What You're Worth and Win More Clients",
    "description": (
        "Most freelancers undercharge, undersell, and lose clients to competitors who "
        "simply communicate value better. This course fixes that. "
        "Learn how to price your services confidently, write proposals that convert, "
        "and negotiate without discounting yourself into the ground."
    ),
    "category_slug": "niche",
    "difficulty": "intermediate",
    "pricing_type": "one_time",
    "price": "49.00",
    "duration_hours": 6,
    "age_group": "18+",
    "language": "en",
    "learning_outcomes": [
        "Calculate your minimum viable rate and ideal target rate",
        "Choose between hourly, project, and value-based pricing",
        "Write a proposal that sells the outcome, not the service",
        "Handle price objections without caving",
        "Raise your rates with existing clients confidently",
    ],
    "status": "published",
    "is_featured": False,
}

CARDS = [
    {
        "card_id": "k1",
        "card_type": "knowledge",
        "title": "Why Freelancers Undercharge",
        "content": "Undercharging is not a pricing problem — it's a confidence and positioning problem. Most freelancers price based on fear, not value.",
        "details": {
            "explanation": (
                "The 3 reasons freelancers undercharge:\n"
                "1. Fear of rejection — 'If I charge more, they'll say no.'\n"
                "2. Comparison trap — pricing based on what others charge, not what you deliver.\n"
                "3. Selling time, not outcomes — clients pay for results, not hours.\n\n"
                "The shift: stop thinking 'what will they pay?' and start thinking "
                "'what is the result worth to them?'"
            ),
            "example": (
                "A freelance developer charges $30/hr to build an e-commerce store. "
                "The client makes $200k in the first year from that store. "
                "The developer delivered $200k in value for $3,000. "
                "Was $30/hr the right price?"
            ),
            "whyItMatters": (
                "Raising your rate from $30/hr to $75/hr doesn't mean you work 2.5x harder. "
                "It means you work fewer hours, attract better clients, and have "
                "the margin to do excellent work. Undercharging creates a race to the bottom."
            ),
        },
        "points": 10,
        "order": 1,
        "is_preview": True,
    },
    {
        "card_id": "k2",
        "card_type": "knowledge",
        "title": "The 3 Pricing Models",
        "content": "Hourly, project-based, and value-based pricing all have different use cases. Choosing the wrong model costs you money.",
        "details": {
            "explanation": (
                "Hourly: You get paid for time. Caps your income. "
                "Penalizes efficiency — the faster you work, the less you earn. "
                "Best for: undefined scope, ongoing retainers.\n\n"
                "Project-based: Fixed price for a defined deliverable. "
                "You benefit when you work fast. Requires clear scope. "
                "Best for: well-defined projects with clear outcomes.\n\n"
                "Value-based: Price tied to the result you deliver, not the time spent. "
                "Highest earning potential. Requires strong positioning. "
                "Best for: experienced freelancers with proven results."
            ),
            "example": (
                "Copywriter writing a sales email:\n"
                "Hourly: 3 hours × $50 = $150\n"
                "Project-based: $400 flat for one email sequence\n"
                "Value-based: $1,500 (the email generates $30k in sales — 5% of outcome)\n\n"
                "Same work. Very different pay."
            ),
            "whyItMatters": (
                "Most freelancers start hourly and never upgrade. "
                "Moving to project or value pricing is one of the highest-leverage "
                "income moves available to a freelancer."
            ),
        },
        "points": 10,
        "order": 2,
    },
    {
        "card_id": "a1",
        "card_type": "action",
        "title": "Calculate Your Minimum Viable Rate",
        "content": "Work out the minimum hourly rate you need to charge to survive — and the target rate you need to thrive.",
        "details": {
            "timeLimit": "20 minutes",
            "expectedOutput": (
                "Two numbers:\n"
                "1. Survival rate: monthly expenses ÷ billable hours per month\n"
                "2. Target rate: (expenses + savings goal + taxes + business costs) ÷ billable hours\n\n"
                "Assume 50-60% of your working hours are actually billable (the rest is admin, sales, learning)."
            ),
            "instructorTip": (
                "Most freelancers forget taxes (add 25-30% on top), "
                "business costs (tools, insurance, equipment), "
                "and the non-billable hours. "
                "A freelancer who works 160 hours/month might only bill 80. "
                "That means your rate needs to cover ALL your costs in just 80 hours."
            ),
        },
        "points": 20,
        "order": 3,
    },
    {
        "card_id": "k3",
        "card_type": "knowledge",
        "title": "The Anatomy of a Winning Proposal",
        "content": "A proposal is not a quote. A quote lists prices. A proposal sells transformation — it makes the client feel understood before it asks for money.",
        "details": {
            "explanation": (
                "The 5-part proposal structure:\n"
                "1. Mirror — show you understand their problem (not your services)\n"
                "2. Outcome — describe the result they'll get, not the work you'll do\n"
                "3. Process — briefly explain how you'll deliver it (builds trust)\n"
                "4. Investment — present pricing as an investment, not a cost\n"
                "5. Next step — one clear CTA: 'Reply to confirm and I'll send the contract'\n\n"
                "Length: 1-2 pages max. Clients don't read long proposals."
            ),
            "example": (
                "Bad proposal opener: 'I am a web developer with 5 years experience...'\n\n"
                "Good proposal opener: 'Your current site is losing visitors at the checkout page — "
                "based on the issues you described, I estimate you're losing 15-20% of potential sales. "
                "Here's how I'd fix that in 3 weeks.'\n\n"
                "One focuses on you. The other focuses on them."
            ),
            "whyItMatters": (
                "Freelancers who use structured proposals close 3x more projects "
                "than those who send informal quotes. "
                "The proposal is your first demonstration of your thinking — "
                "clients buy how you think, not just what you do."
            ),
        },
        "points": 10,
        "order": 4,
    },
    {
        "card_id": "q1",
        "card_type": "quiz",
        "title": "Pricing Model Quiz",
        "content": "A client asks you to redesign their website. The scope is clear: 5 pages, defined features, 3-week deadline. Which pricing model is most appropriate?",
        "details": {
            "options": [
                "Hourly — so you're paid for every hour you work",
                "Project-based — fixed price for a defined deliverable",
                "Value-based — price tied to the business outcome",
                "Retainer — ongoing monthly fee",
            ],
            "correctAnswer": 1,
            "explanation": (
                "Clear scope + defined deliverable = project-based pricing. "
                "You can estimate the work, set a fair fixed price, and benefit if you work efficiently. "
                "Hourly would penalize your speed. "
                "Value-based needs stronger data on ROI. "
                "Retainer is for ongoing work."
            ),
        },
        "points": 15,
        "order": 5,
    },
    {
        "card_id": "k4",
        "card_type": "knowledge",
        "title": "Handling the 'That's Too Expensive' Objection",
        "content": "Price objections are almost never really about price. They're about perceived value. The client doesn't see enough return for the cost.",
        "details": {
            "explanation": (
                "The 3 responses to a price objection:\n\n"
                "1. Anchor to value: 'This project will save your team 10 hours a week. "
                "At your hourly cost, that's $2,000/month. My fee is $3,000 once.'\n\n"
                "2. Offer a smaller scope: 'I can do phase 1 for $1,500 — "
                "we solve the biggest problem first and you see results before committing to more.'\n\n"
                "3. Hold your rate: 'I understand. My rate reflects the quality and speed I deliver. "
                "I'm happy to keep you in mind for future projects.' "
                "(Then stop talking — silence is powerful.)"
            ),
            "example": (
                "A freelancer quoted $5,000 for a marketing audit. "
                "Client said 'too expensive.' "
                "Freelancer asked: 'What's your current monthly ad spend?' Client: '$20,000.'\n"
                "Freelancer: 'A 10% improvement from this audit saves you $2,000/month. "
                "The audit pays for itself in 2.5 months.'\n"
                "Client hired them."
            ),
            "whyItMatters": (
                "The freelancer who caves on price first signals low confidence. "
                "Clients often test your rate to see if you believe in your own value. "
                "Holding your rate — or redirecting to value — wins more business than discounting."
            ),
        },
        "points": 10,
        "order": 6,
    },
    {
        "card_id": "q2",
        "card_type": "quiz",
        "title": "Proposal Structure Quiz",
        "content": "According to the 5-part proposal structure, what should come FIRST in your proposal?",
        "details": {
            "options": [
                "Your credentials and past experience",
                "The pricing and payment terms",
                "A demonstration that you understand the client's problem",
                "A list of services you offer",
            ],
            "correctAnswer": 2,
            "explanation": (
                "The Mirror step comes first — show the client you understand their problem "
                "before you talk about yourself or your price. "
                "Clients who feel understood are far more likely to keep reading. "
                "Leading with your credentials or price is the most common proposal mistake."
            ),
        },
        "points": 15,
        "order": 7,
    },
    {
        "card_id": "d1",
        "card_type": "discussion",
        "title": "Your Worst Client Pricing Story",
        "content": "Share a time you undercharged, caved on price, or lost a client over pricing. What happened? What would you do differently using what you've learned?",
        "details": {
            "discussionGoal": (
                "Pricing mistakes are universal. Sharing them removes shame, "
                "normalizes the experience, and lets the group learn from real situations. "
                "The goal isn't to judge past decisions — it's to make better ones next time."
            ),
            "followUp": (
                "What's your current rate? Based on the minimum viable rate exercise, "
                "is it above or below what you actually need? "
                "What's the gap — and what would it take to close it in the next 90 days?"
            ),
        },
        "points": 15,
        "order": 8,
    },
    {
        "card_id": "a2",
        "card_type": "action",
        "title": "Write Your Proposal Opening",
        "content": "Think of a real or imagined client project. Write the opening paragraph of a proposal using the Mirror technique — show you understand their problem deeply before mentioning your services or price.",
        "details": {
            "timeLimit": "20 minutes",
            "expectedOutput": (
                "One paragraph (5-8 sentences) that:\n"
                "• Names the client's specific problem\n"
                "• Quantifies the cost of that problem (time, money, or risk)\n"
                "• Shows you've done your homework\n"
                "• Makes them feel understood — NOT sold to\n"
                "Zero mention of your services or price."
            ),
            "instructorTip": (
                "Spend 10 minutes researching the 'client' before writing. "
                "Look at their website, their reviews, their social posts. "
                "The best proposals reference specific details that prove you actually paid attention. "
                "Generic openers lose. Specific openers win."
            ),
        },
        "points": 25,
        "order": 9,
    },
    {
        "card_id": "p1",
        "card_type": "power",
        "title": "Rate Roulette — Name Your Number",
        "content": "Play this card for a live pricing challenge: another learner gives you a project brief (2-3 sentences). You have 60 seconds to name a price and justify it. No looking it up.",
        "details": {
            "usageRule": (
                "Post 'Rate Roulette: ready' in the discussion. "
                "Another learner posts a project brief. "
                "You have 60 seconds to respond with a price and a 2-sentence justification. "
                "The group votes: too low, fair, or too high."
            ),
            "learningEffect": (
                "Pricing under pressure builds the muscle you need in real client calls. "
                "Most freelancers freeze when asked 'what's your rate?' on the spot. "
                "This card trains that reflex."
            ),
        },
        "points": 0,
        "order": 10,
    },
]


class Command(BaseCommand):
    help = "Seed 1 new course: Freelance Pricing & Proposals"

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

        ar_file = Path(__file__).parent / "seed_courses_batch4_ar.json"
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
