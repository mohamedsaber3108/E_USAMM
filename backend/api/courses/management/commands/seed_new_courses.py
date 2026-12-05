"""
Management command: seed_new_courses
Adds 2 new courses to the database:
  1. Digital Marketing Mastery  (Business > Marketing)
  2. Python for Beginners       (Technology > Web Development)

Usage:
    python manage.py seed_new_courses
    python manage.py seed_new_courses --dry-run   # preview without saving
"""

from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.utils.text import slugify
from django.utils import timezone

from api.courses.models import CourseCategory, Course, Card

User = get_user_model()


# ============================================================
# COURSE 1 - Digital Marketing Mastery
# ============================================================
COURSE_1 = {
    "title": "Digital Marketing Mastery",
    "slug": "digital-marketing-mastery",
    "subtitle": "From Zero to Full-Stack Marketer",
    "description": (
        "Master the complete digital marketing landscape. "
        "Learn SEO, social media, paid ads, email marketing, and analytics. "
        "Build real campaigns and measure results like a pro."
    ),
    "category_slug": "digital-marketing",  # Business > Marketing
    "difficulty": "beginner",
    "pricing_type": "one_time",
    "price": "49.00",
    "duration_hours": 8,
    "age_group": "18+",
    "language": "en",
    "learning_outcomes": [
        "Build and execute a full digital marketing strategy",
        "Run profitable Facebook and Google ad campaigns",
        "Grow organic traffic with SEO fundamentals",
        "Create email sequences that convert",
        "Read and act on analytics data",
    ],
    "status": "published",
    "is_featured": True,
}

CARDS_COURSE_1 = [
    {
        "card_id": "k1",
        "card_type": "knowledge",
        "title": "What is Digital Marketing?",
        "content": "Digital marketing is the promotion of products or services using digital channels — search engines, social media, email, and websites.",
        "details": {
            "explanation": "Unlike traditional marketing, digital marketing gives you precise targeting, real-time data, and a measurable ROI. Every click, view, and conversion is trackable.",
            "example": "A small bakery runs a Facebook ad targeting women aged 25-40 within 5 km of their location. They spend $20 and get 15 new customers.",
            "whyItMatters": "93% of online experiences begin with a search engine. If you're not online, you're invisible.",
        },
        "points": 10,
        "order": 1,
        "is_preview": True,
    },
    {
        "card_id": "k2",
        "card_type": "knowledge",
        "title": "The Marketing Funnel",
        "content": "The marketing funnel maps your customer's journey: Awareness → Interest → Desire → Action (AIDA).",
        "details": {
            "explanation": "Top of funnel = attract strangers. Middle = nurture leads. Bottom = convert to buyers. Each stage needs different content and tactics.",
            "example": "Blog post (awareness) → Free checklist download (interest) → Email sequence (desire) → Discount offer (action).",
            "whyItMatters": "Most businesses only focus on the bottom of the funnel. Those who nurture all stages get 50% more sales-ready leads at 33% lower cost.",
        },
        "points": 10,
        "order": 2,
    },
    {
        "card_id": "k3",
        "card_type": "knowledge",
        "title": "SEO Fundamentals",
        "content": "SEO (Search Engine Optimization) is the practice of optimizing your website to rank higher in search engine results pages (SERPs).",
        "details": {
            "explanation": "SEO has 3 pillars: On-page (keywords, content), Technical (speed, mobile, structure), Off-page (backlinks, authority). All three matter.",
            "example": "A blog post targeting 'best running shoes for flat feet' with proper H1, meta description, and backlinks from fitness sites ranks on page 1.",
            "whyItMatters": "The #1 Google result gets 27.6% of all clicks. Position 2 gets 15%. Everything else is fighting for scraps.",
        },
        "points": 10,
        "order": 3,
    },
    {
        "card_id": "q1",
        "card_type": "quiz",
        "title": "Funnel Quiz",
        "content": "A potential customer watches your YouTube video but hasn't visited your website yet. Which stage of the funnel are they in?",
        "details": {
            "options": ["Action", "Desire", "Awareness", "Interest"],
            "correctAnswer": 2,
            "explanation": "They've just discovered you — that's Awareness. Your next job is to move them to Interest with a compelling call-to-action.",
        },
        "points": 15,
        "order": 4,
    },
    {
        "card_id": "a1",
        "card_type": "action",
        "title": "Audit Your Competitor",
        "content": "Pick 1 competitor in your niche. Visit their website and identify: their SEO keywords, their CTAs, and their social proof.",
        "details": {
            "timeLimit": "20 minutes",
            "expectedOutput": "A short list: 3 keywords they rank for, 2 CTAs they use, and 1 thing you'd do differently.",
            "instructorTip": "Use Google's free 'site:competitor.com' search to see all indexed pages. Use SimilarWeb free tier for traffic data.",
        },
        "points": 20,
        "order": 5,
    },
    {
        "card_id": "k4",
        "card_type": "knowledge",
        "title": "Email Marketing That Converts",
        "content": "Email marketing delivers $42 for every $1 spent — the highest ROI of any marketing channel.",
        "details": {
            "explanation": "The formula: (1) Valuable lead magnet to collect emails, (2) Welcome sequence to build trust, (3) Regular value emails, (4) Strategic sales emails.",
            "example": "A fitness coach offers a free '7-day meal plan' PDF. 500 people download it. She sends a 5-email welcome sequence. 12% buy her $97 program = $582 in revenue.",
            "whyItMatters": "You own your email list. Unlike social media followers, no algorithm can take them away.",
        },
        "points": 10,
        "order": 6,
    },
    {
        "card_id": "d1",
        "card_type": "discussion",
        "title": "Your Marketing Channel",
        "content": "If you could only use ONE marketing channel for your business for the next 6 months, which would you choose and why?",
        "details": {
            "discussionGoal": "Force a strategic choice — most people try everything and succeed at nothing. Committing to one channel builds real expertise.",
            "followUp": "What's the single most important metric you'd track to know if it's working?",
        },
        "points": 15,
        "order": 7,
    },
    {
        "card_id": "q2",
        "card_type": "quiz",
        "title": "SEO or Paid Ads?",
        "content": "Which statement is TRUE about SEO compared to paid ads?",
        "details": {
            "options": [
                "SEO delivers results faster than paid ads",
                "SEO traffic stops immediately when you stop paying",
                "SEO builds long-term organic traffic that compounds over time",
                "Paid ads are always cheaper per click than SEO",
            ],
            "correctAnswer": 2,
            "explanation": "SEO takes time (3-6 months) but compounds. Once you rank, traffic flows without ongoing spend. Paid ads stop the moment your budget runs out.",
        },
        "points": 15,
        "order": 8,
    },
    {
        "card_id": "a2",
        "card_type": "action",
        "title": "Write Your First Email Subject Line",
        "content": "Write 5 email subject lines for a welcome email to new subscribers on your topic. Make them curiosity-driven, specific, and under 50 characters.",
        "details": {
            "timeLimit": "15 minutes",
            "expectedOutput": "5 subject lines. Pick your best one and explain why it would get opened.",
            "instructorTip": "Use numbers ('3 reasons...'), questions ('Are you making this mistake?'), or urgency ('Only works if you do this today').",
        },
        "points": 20,
        "order": 9,
    },
    {
        "card_id": "p1",
        "card_type": "power",
        "title": "Double Points — The Growth Hack",
        "content": "Play this card to earn DOUBLE points on your next action card. But first: share one marketing tactic you've personally seen work.",
        "details": {
            "usageRule": "Can only be played before completing an action card. Share your tactic in the discussion before claiming double points.",
            "learningEffect": "Teaching others what you know is the fastest way to solidify your own learning (the Feynman Technique).",
        },
        "points": 0,
        "order": 10,
    },
]


# ============================================================
# COURSE 2 - Python for Beginners
# ============================================================
COURSE_2 = {
    "title": "Python for Beginners",
    "slug": "python-for-beginners",
    "subtitle": "Write Real Code from Day One",
    "description": (
        "The most practical Python course for absolute beginners. "
        "No fluff — learn variables, functions, loops, and build 3 real mini-projects. "
        "By the end you'll think like a programmer."
    ),
    "category_slug": "web-development",  # Technology > Web Development
    "difficulty": "beginner",
    "pricing_type": "free",
    "price": "0.00",
    "duration_hours": 6,
    "age_group": "16+",
    "language": "en",
    "learning_outcomes": [
        "Understand core Python syntax and data types",
        "Write functions, loops, and conditionals confidently",
        "Read and write files in Python",
        "Debug errors without panicking",
        "Build 3 working mini-projects from scratch",
    ],
    "status": "published",
    "is_featured": False,
}

CARDS_COURSE_2 = [
    {
        "card_id": "k1",
        "card_type": "knowledge",
        "title": "Why Python?",
        "content": "Python is the world's most popular programming language. It's readable, versatile, and used in web development, data science, AI, and automation.",
        "details": {
            "explanation": "Python's philosophy: code should be readable. It's close to English. One task = one obvious way to do it. This makes it perfect for beginners AND professionals.",
            "example": "print('Hello, World!') — that's a complete Python program. Compare that to Java which needs 5+ lines for the same thing.",
            "whyItMatters": "Python powers Instagram, YouTube, Dropbox, and almost every AI model you've heard of (TensorFlow, PyTorch).",
        },
        "points": 10,
        "order": 1,
        "is_preview": True,
    },
    {
        "card_id": "k2",
        "card_type": "knowledge",
        "title": "Variables & Data Types",
        "content": "Variables are containers for storing data. Python has 4 basic data types: int, float, str, and bool.",
        "details": {
            "explanation": "Python is dynamically typed — you don't declare the type, Python figures it out.\n\nname = 'Mahmoud'  # str\nage = 25          # int\ngpa = 3.8         # float\nis_student = True # bool",
            "example": "price = 99.99\ndiscount = 0.20\nfinal_price = price * (1 - discount)\nprint(final_price)  # Output: 79.992",
            "whyItMatters": "Every program manipulates data. Understanding types prevents bugs like '2' + 2 = Error (string + int is invalid).",
        },
        "points": 10,
        "order": 2,
    },
    {
        "card_id": "a1",
        "card_type": "action",
        "title": "Your First Python Script",
        "content": "Write a Python script that asks for the user's name and age, then prints: 'Hello [name]! You will be [age+10] years old in 10 years.'",
        "details": {
            "timeLimit": "10 minutes",
            "expectedOutput": "A working script using input() and print(). Bonus: handle non-numeric age input with a try/except.",
            "instructorTip": "Use input() to get user input. Remember: input() always returns a string, so convert age with int(input(...)). Run it in your terminal.",
        },
        "points": 20,
        "order": 3,
    },
    {
        "card_id": "k3",
        "card_type": "knowledge",
        "title": "Lists & Loops",
        "content": "A list stores multiple items. A for-loop lets you process each item one by one.",
        "details": {
            "explanation": "fruits = ['apple', 'banana', 'mango']\nfor fruit in fruits:\n    print(fruit.upper())\n\nLists are ordered, mutable, and can hold any data type — even other lists.",
            "example": "scores = [88, 92, 71, 95, 63]\ntotal = 0\nfor score in scores:\n    total += score\naverage = total / len(scores)\nprint(f'Average: {average}')  # Average: 81.8",
            "whyItMatters": "90% of programming is: get a collection of things, loop through them, do something with each one. Master lists + loops and you can build anything.",
        },
        "points": 10,
        "order": 4,
    },
    {
        "card_id": "q1",
        "card_type": "quiz",
        "title": "Variable Types Quiz",
        "content": "What is the data type of the variable x in: x = '42'?",
        "details": {
            "options": ["int", "float", "str", "bool"],
            "correctAnswer": 2,
            "explanation": "Even though 42 looks like a number, the quotes make it a string. x = 42 would be int, x = 42.0 would be float. Type matters for math operations.",
        },
        "points": 15,
        "order": 5,
    },
    {
        "card_id": "k4",
        "card_type": "knowledge",
        "title": "Functions — Reusable Code",
        "content": "A function is a named block of code that does one specific job. Write it once, use it anywhere.",
        "details": {
            "explanation": "def greet(name):\n    return f'Hello, {name}!'\n\nprint(greet('Mahmoud'))  # Hello, Mahmoud!\nprint(greet('Ahmed'))    # Hello, Ahmed!\n\nRule: if you write the same code twice, make it a function.",
            "example": "def calculate_discount(price, percent):\n    return price * (1 - percent / 100)\n\nsale_price = calculate_discount(200, 25)\nprint(sale_price)  # 150.0",
            "whyItMatters": "Functions are the foundation of clean, maintainable code. Every professional codebase is just functions calling other functions.",
        },
        "points": 10,
        "order": 6,
    },
    {
        "card_id": "q2",
        "card_type": "quiz",
        "title": "Loop Output Quiz",
        "content": "What does this code print?\n\nfor i in range(3):\n    print(i * 2)",
        "details": {
            "options": ["0, 2, 4", "1, 2, 3", "0, 1, 2", "2, 4, 6"],
            "correctAnswer": 0,
            "explanation": "range(3) generates [0, 1, 2]. Multiply each by 2: 0, 2, 4. Remember: range() starts at 0 by default and the end value is exclusive.",
        },
        "points": 15,
        "order": 7,
    },
    {
        "card_id": "d1",
        "card_type": "discussion",
        "title": "What Would You Automate?",
        "content": "Now that you know Python basics — what's ONE repetitive task in your daily life or work that you'd love to automate with code?",
        "details": {
            "discussionGoal": "Connect programming to real motivation. The best projects solve your own problems.",
            "followUp": "Describe it in plain English first (no code). What inputs does it need? What should it output?",
        },
        "points": 15,
        "order": 8,
    },
    {
        "card_id": "a2",
        "card_type": "action",
        "title": "Mini Project: Grade Calculator",
        "content": "Build a Python program that takes 5 exam scores as input, calculates the average, and prints the grade: A (90+), B (80+), C (70+), D (60+), F (below 60).",
        "details": {
            "timeLimit": "25 minutes",
            "expectedOutput": "A working script. Input: 5 scores. Output: average score and letter grade.",
            "instructorTip": "Break it into steps: (1) collect scores in a list, (2) calculate average, (3) use if/elif/else for the grade. Don't try to write it all at once.",
        },
        "points": 25,
        "order": 9,
    },
    {
        "card_id": "p1",
        "card_type": "power",
        "title": "Debug Master — Skip the Frustration",
        "content": "Play this card to get a 'hint' on any action card you're stuck on. But first: share an error message you've encountered and what caused it.",
        "details": {
            "usageRule": "Share your error story in the discussion first. Then you can ask for a hint on any current action card.",
            "learningEffect": "Learning to read error messages is the #1 skill that separates self-sufficient developers from those who always need help.",
        },
        "points": 0,
        "order": 10,
    },
]


class Command(BaseCommand):
    help = "Seed 2 new courses: Digital Marketing Mastery & Python for Beginners"

    def add_arguments(self, parser):
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Preview what will be created without saving to the database",
        )
        parser.add_argument(
            "--instructor-email",
            type=str,
            default=None,
            help="Email of existing user to set as instructor (defaults to first superuser)",
        )

    def handle(self, *args, **options):
        from api.courses.publish_guard import allow_ungated_publish

        with allow_ungated_publish():  # staff-only seed: curated courses are created as published
            return self._handle_seed(*args, **options)

    def _handle_seed(self, *args, **options):
        dry_run = options["dry_run"]
        instructor_email = options.get("instructor_email")

        if dry_run:
            self.stdout.write(
                self.style.WARNING("🔍 DRY RUN — nothing will be saved.\n")
            )

        # ── Resolve instructor ──────────────────────────────────────────
        if instructor_email:
            try:
                instructor = User.objects.get(email=instructor_email)
            except User.DoesNotExist:
                self.stderr.write(
                    self.style.ERROR(f"❌ User not found: {instructor_email}")
                )
                return
        else:
            instructor = User.objects.filter(is_superuser=True).first()
            if not instructor:
                instructor = User.objects.first()
            if not instructor:
                self.stderr.write(
                    self.style.ERROR(
                        "❌ No users found. Create a superuser first:\n"
                        "   python manage.py createsuperuser"
                    )
                )
                return

        self.stdout.write(f"👤 Instructor: {instructor.email}")

        # ── Seed both courses ───────────────────────────────────────────
        self._seed_course(COURSE_1, CARDS_COURSE_1, instructor, dry_run)
        self._seed_course(COURSE_2, CARDS_COURSE_2, instructor, dry_run)

        if not dry_run:
            self.stdout.write(
                self.style.SUCCESS("\n✅ Done! 2 courses seeded successfully.")
            )
        else:
            self.stdout.write(
                self.style.WARNING(
                    "\n🔍 Dry run complete. Run without --dry-run to save."
                )
            )

    def _seed_course(self, course_data, cards_data, instructor, dry_run):
        slug = course_data["slug"]

        # ── Skip if already exists ──────────────────────────────────────
        if Course.objects.filter(slug=slug).exists():
            self.stdout.write(
                self.style.WARNING(
                    f"\n⚠️  Course already exists (skipped): {course_data['title']}"
                )
            )
            return

        # ── Find category ───────────────────────────────────────────────
        category_slug = course_data.pop("category_slug")
        category = CourseCategory.objects.filter(slug=category_slug).first()

        if not category:
            # Try to find by name as fallback
            self.stdout.write(
                self.style.WARNING(
                    f"   ⚠️  Category '{category_slug}' not found — "
                    "using first available category as fallback"
                )
            )
            category = CourseCategory.objects.filter(parent__isnull=False).first()
            if not category:
                category = CourseCategory.objects.first()

        if not category:
            self.stderr.write(
                self.style.ERROR(
                    f"❌ No categories found. Run the initial seed migration first:\n"
                    f"   python manage.py migrate"
                )
            )
            course_data["category_slug"] = category_slug  # restore
            return

        # ── Preview or Create ───────────────────────────────────────────
        self.stdout.write(f"\n📚 Course: {course_data['title']}")
        self.stdout.write(f"   Category  : {category}")
        self.stdout.write(f"   Difficulty: {course_data['difficulty']}")
        self.stdout.write(
            f"   Pricing   : {course_data['pricing_type']} / ${course_data['price']}"
        )
        self.stdout.write(f"   Cards     : {len(cards_data)}")

        if dry_run:
            for card in cards_data:
                self.stdout.write(
                    f"   [{card['card_type'].upper():12}] {card['card_id']} — {card['title']} ({card['points']}pts)"
                )
            course_data["category_slug"] = category_slug  # restore
            return

        # ── Create course ───────────────────────────────────────────────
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
            instructor_bio=course_data.get("instructor_bio", ""),
            status=course_data["status"],
            is_featured=course_data.get("is_featured", False),
            published_at=(
                timezone.now() if course_data["status"] == "published" else None
            ),
        )

        # ── Create cards ────────────────────────────────────────────────
        card_objs = []
        for c in cards_data:
            card_objs.append(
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
            )
        Card.objects.bulk_create(card_objs)

        # ── Update course totals ─────────────────────────────────────────
        course.calculate_totals()

        self.stdout.write(
            self.style.SUCCESS(
                f"   ✅ Created with {course.total_cards} cards / {course.total_points} total points"
            )
        )

        # restore key for safety
        course_data["category_slug"] = category_slug
