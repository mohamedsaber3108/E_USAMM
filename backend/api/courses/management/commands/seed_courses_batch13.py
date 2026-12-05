"""
Management command: seed_courses_batch13
Adds 1 new course:
  1. Building Your MVP  (Business > Entrepreneurship)
"""

from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.utils import timezone
from api.courses.models import CourseCategory, Course, Card

User = get_user_model()

COURSE = {
    "title": "Building Your MVP",
    "slug": "building-your-mvp",
    "subtitle": "Ship a Real Product in 30 Days Without Writing a Line of Code",
    "description": (
        "Most startup ideas die in planning. "
        "An MVP (Minimum Viable Product) is the fastest, cheapest way to test if your idea "
        "is worth building — before you invest months of development. "
        "This course teaches you how to scope, design, and ship a working MVP "
        "using no-code tools, get your first real users, and learn faster than any competitor."
    ),
    "category_slug": "entrepreneurship",
    "difficulty": "intermediate",
    "pricing_type": "one_time",
    "price": "59.00",
    "duration_hours": 8,
    "age_group": "18+",
    "language": "en",
    "learning_outcomes": [
        "Define the single core value of your product ruthlessly",
        "Scope an MVP to its true minimum — cut 80% of your original plan",
        "Choose the right no-code or low-code tool for your product type",
        "Launch to your first 10 real users within 30 days",
        "Measure what matters and decide: pivot, persist, or kill",
    ],
    "status": "published",
    "is_featured": True,
}

CARDS = [
    {
        "card_id": "k1",
        "card_type": "knowledge",
        "title": "What an MVP Actually Is (And What It Isn't)",
        "content": "An MVP is not a bad version of your product. It's the smallest thing you can build that delivers your core value and teaches you something real.",
        "details": {
            "explanation": (
                "MVP myths:\n"
                "❌ 'MVP means build it cheap and buggy'\n"
                "❌ 'MVP means include every basic feature'\n"
                "❌ 'MVP is version 1.0'\n\n"
                "MVP truth:\n"
                "✅ The minimum to test your core assumption\n"
                "✅ Could be a landing page, a spreadsheet, a manual process\n"
                "✅ Designed to generate learning — not revenue (yet)\n\n"
                "The question is not 'what's the smallest product I can build?' "
                "It's 'what's the smallest experiment that tests my riskiest assumption?'"
            ),
            "example": (
                "Dropbox MVP: a 3-minute demo video. No product existed. "
                "Drew Houston posted a video explaining what Dropbox would do. "
                "Overnight signups went from 5,000 to 75,000. "
                "The video WAS the MVP — it tested demand before a single line of code.\n\n"
                "Zappos MVP: no inventory, no warehouse. "
                "Nick Swinmurn took photos of shoes in local stores and posted them online. "
                "When orders came in, he bought the shoes at retail and shipped them manually. "
                "Proved people would buy shoes online before building anything."
            ),
            "whyItMatters": (
                "CB Insights studied 101 failed startups. "
                "#1 reason: built something nobody wanted (42%). "
                "An MVP exists to prevent this. "
                "Ship fast, learn fast, adjust — or stop before wasting years."
            ),
        },
        "points": 10,
        "order": 1,
        "is_preview": True,
    },
    {
        "card_id": "k2",
        "card_type": "knowledge",
        "title": "The Riskiest Assumption Test",
        "content": "Every startup has one assumption that, if wrong, kills the whole idea. Find it. Test it first. Everything else is secondary.",
        "details": {
            "explanation": (
                "Most founders test the wrong things first — they build features "
                "when they haven't tested whether anyone wants the core thing.\n\n"
                "How to find your riskiest assumption:\n"
                "1. Write out all the assumptions your business depends on\n"
                "2. Ask: if THIS assumption is wrong, does the whole idea collapse?\n"
                "3. That's your riskiest assumption — test it before building anything else\n\n"
                "Common riskiest assumptions:\n"
                "• 'People have this problem' (demand)\n"
                "• 'People will pay for a solution' (willingness to pay)\n"
                "• 'We can deliver this at a viable cost' (unit economics)\n"
                "• 'Users can figure out how to use this' (usability)"
            ),
            "example": (
                "Food delivery startup's assumptions:\n"
                "A. People want food delivered (tested — obvious yes)\n"
                "B. Restaurants will partner with us (unknown)\n"
                "C. We can deliver profitably at $3/order (unknown — actually kills most delivery startups)\n"
                "D. People will pay $5 delivery fee (unknown)\n\n"
                "Riskiest: C. Unit economics. "
                "Test this before building the app, hiring drivers, or signing restaurants."
            ),
            "whyItMatters": (
                "Most founders spend 6 months building a product "
                "before discovering their riskiest assumption was wrong. "
                "The Riskiest Assumption Test compresses that discovery to days or weeks."
            ),
        },
        "points": 10,
        "order": 2,
    },
    {
        "card_id": "k3",
        "card_type": "knowledge",
        "title": "Scope Ruthlessly — The Feature Knife",
        "content": "Your first MVP feature list has 20 items. Your actual MVP needs 3. Learning to cut is the hardest and most important skill in product development.",
        "details": {
            "explanation": (
                "The Feature Knife — 3 questions for every feature:\n\n"
                "1. Does this test my riskiest assumption?\n"
                "   → No? Cut it.\n\n"
                "2. Would a user refuse to try the product without this?\n"
                "   → No? Cut it.\n\n"
                "3. Can I fake this manually instead of building it?\n"
                "   → Yes? Fake it.\n\n"
                "What survives the knife: your ONE core value proposition. "
                "That's all version 1 needs to do — and do well."
            ),
            "example": (
                "Uber's MVP feature list (hypothetical):\n"
                "❌ Driver ratings ❌ Surge pricing ❌ Scheduled rides\n"
                "❌ Multiple car types ❌ Split fare ❌ In-app chat\n\n"
                "Actual Uber MVP: Request a car. See it arrive on a map. Pay automatically.\n\n"
                "That's it. Three features. "
                "Every other feature came after proving people wanted this core loop."
            ),
            "whyItMatters": (
                "Every feature you add to an MVP doubles the time to ship. "
                "Time is your scarcest resource as a founder. "
                "A focused MVP shipped in 3 weeks beats a feature-rich product shipped in 6 months — "
                "because you learn 6 months faster."
            ),
        },
        "points": 10,
        "order": 3,
    },
    {
        "card_id": "a1",
        "card_type": "action",
        "title": "Define Your Riskiest Assumption",
        "content": "Take your startup idea (real or imagined). List every assumption it depends on. Identify the single riskiest one and design a test you could run in 7 days or less to validate it.",
        "details": {
            "timeLimit": "25 minutes",
            "expectedOutput": (
                "1. Your idea in one sentence\n"
                "2. List of 5-8 assumptions (bullet points)\n"
                "3. Circled riskiest assumption with justification\n"
                "4. A 7-day test: what you'd do, what success looks like (define a number), "
                "what failure looks like"
            ),
            "instructorTip": (
                "A good test is cheap, fast, and gives you a clear yes/no signal. "
                "Bad test: 'I'll build a landing page and see what happens.'\n"
                "Good test: 'I'll post in 3 Facebook groups and DM 20 people. "
                "If 3 say they'd pay $50 for this, assumption validated.'\n\n"
                "Define your success threshold BEFORE running the test — "
                "otherwise you'll move the goalposts."
            ),
        },
        "points": 20,
        "order": 4,
    },
    {
        "card_id": "q1",
        "card_type": "quiz",
        "title": "MVP Type Quiz",
        "content": "A founder wants to test if busy professionals will pay for a meal planning service. They create a simple Google Form and manually email customized meal plans to 20 paying beta users. What type of MVP is this?",
        "details": {
            "options": [
                "Concierge MVP — manually delivering the service to learn before automating",
                "Wizard of Oz MVP — users think it's automated but it's manual",
                "Landing page MVP — testing demand with a sign-up page",
                "Prototype MVP — a clickable mockup of the product",
            ],
            "correctAnswer": 0,
            "explanation": (
                "This is a Concierge MVP — the founder manually delivers the service "
                "to real paying users. It's transparent (users know it's manual). "
                "It tests: do people want this? Will they pay? What do they actually need?\n\n"
                "Wizard of Oz is similar but users don't know it's manual. "
                "Both are valid — Concierge is more transparent and relationship-building."
            ),
        },
        "points": 15,
        "order": 5,
    },
    {
        "card_id": "k4",
        "card_type": "knowledge",
        "title": "No-Code MVP Tools — Build Without Coding",
        "content": "You don't need a developer to ship an MVP. No-code tools can build most products in days. The right tool for the right product type cuts weeks off your timeline.",
        "details": {
            "explanation": (
                "By product type:\n\n"
                "Landing page / waitlist:\n"
                "→ Carrd, Webflow, Framer (build in hours)\n\n"
                "Marketplace / directory:\n"
                "→ Bubble, Glide, Softr + Airtable\n\n"
                "SaaS / web app:\n"
                "→ Bubble, Glide, AppGyver\n\n"
                "E-commerce:\n"
                "→ Shopify (live in 1 day)\n\n"
                "Mobile app:\n"
                "→ FlutterFlow, Adalo, Glide\n\n"
                "Automation / workflow:\n"
                "→ Make (Integromat), Zapier + existing tools\n\n"
                "Community / membership:\n"
                "→ Circle, Notion + Gumroad"
            ),
            "example": (
                "A founder built a job board for remote designers in 3 days:\n"
                "• Airtable (database of jobs)\n"
                "• Softr (turns Airtable into a website)\n"
                "• Carrd (landing page for job posters)\n"
                "• Stripe (payments)\n\n"
                "Total cost: $0 (free tiers). "
                "Got 200 signups in week 1. Built the real product 3 months later — "
                "with real data on what users wanted."
            ),
            "whyItMatters": (
                "No-code removes the 'I need to find a developer' bottleneck. "
                "You can test your idea THIS WEEK. "
                "And if it fails, you lost 3 days — not 6 months and $50,000."
            ),
        },
        "points": 10,
        "order": 6,
    },
    {
        "card_id": "q2",
        "card_type": "quiz",
        "title": "Feature Scoping Quiz",
        "content": "A founder is building an MVP for a freelance project management tool. Which feature set is most appropriate for the MVP?",
        "details": {
            "options": [
                "Project board, time tracking, invoicing, client portal, team chat, file sharing",
                "Project board and client-facing status view only",
                "Time tracking, invoicing, and payment processing",
                "All features but with limited storage and users",
            ],
            "correctAnswer": 1,
            "explanation": (
                "Option B tests the core assumption: 'freelancers need a simple way to manage "
                "projects and keep clients updated.' One board, one client view. "
                "That's the riskiest assumption — does this solve the core pain?\n\n"
                "Everything else (invoicing, time tracking, chat) is valuable — "
                "but not what determines if the core idea works. "
                "Add them after users validate the core."
            ),
        },
        "points": 15,
        "order": 7,
    },
    {
        "card_id": "d1",
        "card_type": "discussion",
        "title": "Your MVP Regret (or Dream)",
        "content": "Either: describe a project or business you over-built before testing — what would the MVP have been? OR: describe your current idea and what you think the real MVP is (strip it down live).",
        "details": {
            "discussionGoal": (
                "MVP thinking is a muscle. "
                "It atrophies when you're not using it and gets stronger with practice. "
                "Applying it to real ideas — yours or others' — builds the habit of "
                "asking 'what's the minimum test?' before asking 'what should we build?'"
            ),
            "followUp": (
                "After sharing, ask the group: 'Am I still thinking too big?' "
                "Often the first answer is still 50% bigger than a true MVP. "
                "Let the group push you toward the real minimum."
            ),
        },
        "points": 15,
        "order": 8,
    },
    {
        "card_id": "a2",
        "card_type": "action",
        "title": "Ship Your Landing Page MVP",
        "content": "Build a landing page for your idea using Carrd (free). It must include: a headline (what it does), 3 bullet benefits, a social proof element (real or placeholder), and an email sign-up form.",
        "details": {
            "timeLimit": "45 minutes",
            "expectedOutput": (
                "A live Carrd URL (free .carrd.co domain is fine). "
                "The page must clearly answer: what is it, who is it for, why should I sign up. "
                "Share the link in the discussion for feedback."
            ),
            "instructorTip": (
                "Use this headline formula: 'The [what] for [who] that [core benefit]'\n"
                "Example: 'The project board for freelancers that shows clients real-time progress'\n\n"
                "Carrd takes 20 minutes to learn. "
                "Your page doesn't need to be beautiful — it needs to be clear. "
                "Clarity converts. Design is optional at the MVP stage."
            ),
        },
        "points": 25,
        "order": 9,
    },
    {
        "card_id": "p1",
        "card_type": "power",
        "title": "The Pivot or Persist Challenge",
        "content": "Play this card to stress-test your idea: present your MVP concept and your riskiest assumption. The group has 5 minutes to try to kill it. If they can't — your assumption is solid. If they can — you just saved months.",
        "details": {
            "usageRule": (
                "Post: your idea (1 sentence), your riskiest assumption, and your 7-day test plan. "
                "Other learners respond with the strongest counter-argument they can make. "
                "You must respond to each challenge with evidence or a pivot. "
                "After 3 challenges: are you more or less confident? What changed?"
            ),
            "learningEffect": (
                "The best founders are ruthlessly honest about their assumptions. "
                "Getting your idea challenged in a safe space — before the market does it — "
                "is the most valuable feedback you can get. "
                "Ideas that survive this challenge are much stronger for it."
            ),
        },
        "points": 0,
        "order": 10,
    },
]


class Command(BaseCommand):
    help = "Seed 1 new course: Building Your MVP"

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

        ar_file = Path(__file__).parent / "seed_courses_batch13_ar.json"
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
