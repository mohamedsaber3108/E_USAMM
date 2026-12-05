"""
Management command: seed_courses_batch7
Adds 1 new course:
  1. Personal Finance for Freelancers  (Personal Development > Productivity)

Usage:
    python manage.py seed_courses_batch7
    python manage.py seed_courses_batch7 --dry-run
"""

from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.utils import timezone
from api.courses.models import CourseCategory, Course, Card

User = get_user_model()

COURSE = {
    "title": "Personal Finance for Freelancers",
    "slug": "personal-finance-for-freelancers",
    "subtitle": "Manage Irregular Income, Save Smarter, Build Wealth",
    "description": (
        "Freelancing gives you freedom — but nobody teaches you the financial side. "
        "Irregular income, no employer benefits, taxes you have to calculate yourself. "
        "This course gives you a simple, practical system to manage cash flow, "
        "set aside taxes, build an emergency fund, and start investing — "
        "even when income is unpredictable."
    ),
    "category_slug": "productivity",
    "difficulty": "beginner",
    "pricing_type": "one_time",
    "price": "39.00",
    "duration_hours": 5,
    "age_group": "18+",
    "language": "en",
    "learning_outcomes": [
        "Build a budget system that works with irregular income",
        "Calculate and set aside taxes before they become a surprise",
        "Create a 3-month emergency fund on a freelance income",
        "Separate personal and business finances properly",
        "Start investing with as little as $50/month",
    ],
    "status": "published",
    "is_featured": False,
}

CARDS = [
    {
        "card_id": "k1",
        "card_type": "knowledge",
        "title": "Why Freelancer Finances Are Different",
        "content": "Employed people get a predictable paycheck. Freelancers get feast and famine. The financial rules that work for employees will break a freelancer.",
        "details": {
            "explanation": (
                "The 3 unique financial challenges freelancers face:\n\n"
                "1. Irregular income: $0 one month, $8,000 the next. "
                "Standard budgeting doesn't work.\n\n"
                "2. No employer benefits: no pension, no health insurance contribution, "
                "no paid leave. You fund all of it.\n\n"
                "3. Self-managed taxes: no one withholds tax for you. "
                "If you don't set it aside yourself, April is a disaster.\n\n"
                "Solution: treat yourself like a business, not an employee."
            ),
            "example": (
                "A freelancer earns $5,000 in March, $1,200 in April, $7,500 in May. "
                "If they budget based on what came in this month, they overspend in May "
                "and panic in April. "
                "The fix: pay yourself a fixed monthly 'salary' from a buffer account — "
                "regardless of what clients paid."
            ),
            "whyItMatters": (
                "A survey of freelancers found that 57% have experienced financial stress "
                "due to income volatility. "
                "A simple system — not a higher income — is what separates "
                "financially stable freelancers from anxious ones."
            ),
        },
        "points": 10,
        "order": 1,
        "is_preview": True,
    },
    {
        "card_id": "k2",
        "card_type": "knowledge",
        "title": "The Freelancer's 4-Account System",
        "content": "One bank account causes chaos. Four simple accounts create clarity — each with one job.",
        "details": {
            "explanation": (
                "Account 1 — Revenue: all client payments land here. Nothing else.\n\n"
                "Account 2 — Operating Salary: pay yourself a fixed amount here each month "
                "(e.g., your average monthly income minus 30%). This is what you live on.\n\n"
                "Account 3 — Tax Reserve: move 25-30% of every payment here immediately. "
                "Do not touch it until tax time.\n\n"
                "Account 4 — Emergency + Savings: 10% of every payment. "
                "Goal: 3 months of living expenses. After that, redirect to investments."
            ),
            "example": (
                "Client pays $4,000.\n"
                "→ $4,000 lands in Revenue\n"
                "→ $1,200 (30%) → Tax Reserve\n"
                "→ $400 (10%) → Emergency Fund\n"
                "→ $2,400 → Operating Salary\n\n"
                "Simple. Automatic. No mental load every time money arrives."
            ),
            "whyItMatters": (
                "Most freelancers treat their bank account as a single pool of money. "
                "When tax time arrives they're shocked. "
                "The 4-account system makes tax money invisible — "
                "you never accidentally spend it."
            ),
        },
        "points": 10,
        "order": 2,
    },
    {
        "card_id": "k3",
        "card_type": "knowledge",
        "title": "Budget on Your Lowest Month",
        "content": "Don't budget based on average income or last month's income. Budget based on your worst realistic month. Everything above that is a bonus you allocate intentionally.",
        "details": {
            "explanation": (
                "Step 1: Look at your income over the past 12 months. "
                "Find the lowest month (excluding a true outlier).\n\n"
                "Step 2: Set your fixed monthly expenses to fit inside that number.\n\n"
                "Step 3: In good months, allocate the surplus in this order:\n"
                "  a) Top up emergency fund to 3 months\n"
                "  b) Invest\n"
                "  c) Discretionary spending\n\n"
                "This creates a floor — you're never caught off guard by a slow month "
                "because you already live within it."
            ),
            "example": (
                "Freelancer's monthly income over 12 months: "
                "ranges from $1,800 to $6,500. Lowest non-outlier: $2,200.\n"
                "Fixed budget: $2,000/month.\n"
                "Every dollar above $2,200 goes to savings/investment first.\n"
                "Result: never stressed in slow months, builds wealth in good months."
            ),
            "whyItMatters": (
                "Lifestyle creep kills freelancers. "
                "A big month leads to a big lifestyle upgrade — "
                "then the next slow month is a crisis. "
                "Floor budgeting breaks this cycle permanently."
            ),
        },
        "points": 10,
        "order": 3,
    },
    {
        "card_id": "a1",
        "card_type": "action",
        "title": "Set Up Your 4-Account System",
        "content": "Map out your 4-account system. You don't need to open new accounts today — just design the system on paper first.",
        "details": {
            "timeLimit": "20 minutes",
            "expectedOutput": (
                "A written plan with:\n"
                "1. What bank/account you'd use for each of the 4 accounts\n"
                "2. Your tax percentage (estimate based on your country)\n"
                "3. Your target 'operating salary' — the fixed amount you'd pay yourself monthly\n"
                "4. One action you'll take in the next 7 days to move toward this system"
            ),
            "instructorTip": (
                "You can do this with 4 accounts at the same bank — "
                "most banks let you open multiple savings accounts free. "
                "Name them clearly: 'Revenue', 'Tax', 'Emergency', 'Salary'. "
                "Seeing the labels stops you spending the tax money."
            ),
        },
        "points": 20,
        "order": 4,
    },
    {
        "card_id": "q1",
        "card_type": "quiz",
        "title": "Tax Reserve Quiz",
        "content": "A freelancer earns $3,500 this month. They are in a 25% tax bracket. How much should they immediately move to their Tax Reserve account?",
        "details": {
            "options": ["$525", "$875", "$1,050", "$700"],
            "correctAnswer": 1,
            "explanation": (
                "$3,500 × 25% = $875. Move it the same day the payment arrives — "
                "before you see it as 'available' money. "
                "Some coaches recommend 30% to be safe (covers both income tax and any "
                "social/self-employment tax). When in doubt, over-reserve."
            ),
        },
        "points": 15,
        "order": 5,
    },
    {
        "card_id": "k4",
        "card_type": "knowledge",
        "title": "The Emergency Fund — Your Financial Immune System",
        "content": "An emergency fund is not a luxury. For a freelancer, it's the difference between a slow month and a financial crisis. Target: 3-6 months of living expenses.",
        "details": {
            "explanation": (
                "Why freelancers need a bigger emergency fund than employees:\n"
                "• No unemployment benefits if work dries up\n"
                "• Clients can disappear overnight\n"
                "• Illness = zero income (no sick pay)\n"
                "• Equipment failure, legal issues — all on you\n\n"
                "How to build it:\n"
                "• Start with a $1,000 micro-fund (achievable fast)\n"
                "• Then target 1 month → 3 months → 6 months\n"
                "• Keep it in a high-yield savings account — liquid, but not too easy to access"
            ),
            "example": (
                "Freelancer has $4,000/month expenses. 3-month fund = $12,000.\n"
                "Saving $400/month (10% of $4k income): reaches target in 30 months.\n"
                "In a good month earning $7,000: saves $700 — reaches target in 17 months.\n\n"
                "Once funded, redirect that 10% to investments."
            ),
            "whyItMatters": (
                "A freelancer with a 3-month emergency fund can afford to say no to bad clients, "
                "take time to find better work, and handle any crisis without debt. "
                "Without it, every slow month is an emergency."
            ),
        },
        "points": 10,
        "order": 6,
    },
    {
        "card_id": "q2",
        "card_type": "quiz",
        "title": "Budget Strategy Quiz",
        "content": "A freelancer's monthly income over the past year ranged from $1,500 to $9,000. Their average was $4,200. What should their fixed monthly budget be based on?",
        "details": {
            "options": [
                "$4,200 — the annual average",
                "$9,000 — the best month to aim high",
                "$1,500 — the lowest month as a safe floor",
                "$6,000 — somewhere in the middle",
            ],
            "correctAnswer": 2,
            "explanation": (
                "Budget on the lowest realistic month ($1,500). "
                "This ensures you can always cover your commitments. "
                "Everything above $1,500 is surplus — allocated intentionally to savings and investment. "
                "Budgeting on the average means a below-average month creates a shortfall."
            ),
        },
        "points": 15,
        "order": 7,
    },
    {
        "card_id": "d1",
        "card_type": "discussion",
        "title": "Your Money Stress Moment",
        "content": "Describe a time when irregular income caused you financial stress — or a close call. What was the situation? What did you do? What system (if any) helped you recover?",
        "details": {
            "discussionGoal": (
                "Financial stress is universal among freelancers but rarely talked about openly. "
                "Sharing real experiences normalizes the struggle and helps others "
                "recognize that a system — not higher income — is the solution."
            ),
            "followUp": (
                "If you haven't had a financial stress moment yet as a freelancer: "
                "what's the one financial risk you're most worried about? "
                "What's one concrete step you can take this week to reduce it?"
            ),
        },
        "points": 15,
        "order": 8,
    },
    {
        "card_id": "a2",
        "card_type": "action",
        "title": "Calculate Your Floor Budget",
        "content": "List your monthly fixed expenses (rent, food, transport, subscriptions, utilities). Find your lowest income month in the past year. Check: can your lowest month cover your fixed expenses? If not — what would you cut?",
        "details": {
            "timeLimit": "25 minutes",
            "expectedOutput": (
                "A written list of fixed monthly expenses with a total.\n"
                "Your lowest income month.\n"
                "A yes/no: does your floor cover your expenses?\n"
                "If no: 2-3 expenses you could reduce or eliminate to close the gap."
            ),
            "instructorTip": (
                "Most people are shocked when they actually add up their subscriptions. "
                "The average person has 12 paid subscriptions and actively uses 3. "
                "This exercise usually finds $100-$300/month in painless cuts immediately. "
                "That's your emergency fund starter."
            ),
        },
        "points": 25,
        "order": 9,
    },
    {
        "card_id": "p1",
        "card_type": "power",
        "title": "Money Talk — Break the Taboo",
        "content": "Play this card to earn double points on your next discussion. Condition: share one specific, real number from your financial life — an income, an expense, a savings rate. No vagueness.",
        "details": {
            "usageRule": (
                "Share a real financial number with context: "
                "what it is, why it matters to you, and one thing you're doing to improve it. "
                "Then claim double points on your next discussion card."
            ),
            "learningEffect": (
                "Talking about real money numbers is uncomfortable — "
                "which is exactly why most people never improve their finances. "
                "Specificity creates accountability. "
                "Saying 'I save 8% of my income' out loud makes it real in a way "
                "that thinking it never does."
            ),
        },
        "points": 0,
        "order": 10,
    },
]


class Command(BaseCommand):
    help = "Seed 1 new course: Personal Finance for Freelancers"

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

        ar_file = Path(__file__).parent / "seed_courses_batch7_ar.json"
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
