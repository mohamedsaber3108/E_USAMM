"""
Management command: seed_courses_batch3
Adds 1 new course:
  1. Data Science Fundamentals  (Technology > Data Science)

Usage:
    python manage.py seed_courses_batch3
    python manage.py seed_courses_batch3 --dry-run
"""

from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.utils import timezone
from api.courses.models import CourseCategory, Course, Card

User = get_user_model()

COURSE = {
    "title": "Data Science Fundamentals",
    "slug": "data-science-fundamentals",
    "subtitle": "Turn Raw Data into Real Decisions",
    "description": (
        "Data is the new oil — but only if you can refine it. "
        "This course gives you the core toolkit of a data scientist: "
        "statistics, data cleaning, visualization, and basic machine learning concepts. "
        "No PhD required — just curiosity and a willingness to think analytically."
    ),
    "category_slug": "data-science",
    "difficulty": "beginner",
    "pricing_type": "one_time",
    "price": "59.00",
    "duration_hours": 9,
    "age_group": "18+",
    "language": "en",
    "learning_outcomes": [
        "Understand the data science workflow end-to-end",
        "Clean and prepare messy real-world datasets",
        "Visualize data to find patterns and tell stories",
        "Apply basic statistics to draw valid conclusions",
        "Build and evaluate a simple predictive model",
    ],
    "status": "published",
    "is_featured": True,
}

CARDS = [
    {
        "card_id": "k1",
        "card_type": "knowledge",
        "title": "What Does a Data Scientist Actually Do?",
        "content": "A data scientist turns raw, messy data into actionable decisions. The job is 80% cleaning data and 20% the glamorous stuff you see in movies.",
        "details": {
            "explanation": (
                "The data science workflow:\n"
                "1. Define the question — what decision are we trying to make?\n"
                "2. Collect data — databases, APIs, scraping, surveys\n"
                "3. Clean data — fix nulls, duplicates, outliers\n"
                "4. Explore — find patterns, correlations, anomalies\n"
                "5. Model — build predictive or descriptive models\n"
                "6. Communicate — charts, dashboards, reports\n"
                "7. Deploy — put the model into production"
            ),
            "example": (
                "Netflix predicts what you'll watch next. "
                "They collect your watch history (collect), clean incomplete records (clean), "
                "find users similar to you (explore), train a recommendation model (model), "
                "and show you results on the home screen (deploy). "
                "That's the full loop."
            ),
            "whyItMatters": (
                "Data Science is the #1 fastest-growing job field. "
                "Glassdoor ranked it the best job in America for 4 consecutive years. "
                "Average salary: $120k+ globally."
            ),
        },
        "points": 10,
        "order": 1,
        "is_preview": True,
    },
    {
        "card_id": "k2",
        "card_type": "knowledge",
        "title": "Data Types You Must Know",
        "content": "Not all data is equal. Knowing your data type determines which tools and techniques you can apply.",
        "details": {
            "explanation": (
                "Structured data: Tables with rows and columns (SQL databases, Excel). Easy to analyze.\n\n"
                "Unstructured data: Text, images, audio, video. Requires NLP or computer vision.\n\n"
                "Numerical: Continuous (temperature, salary) or discrete (count of orders).\n"
                "Categorical: Nominal (colors, country) or ordinal (ratings: 1-5).\n"
                "Time-series: Data indexed by time (stock prices, sensor readings)."
            ),
            "example": (
                "An e-commerce dataset has:\n"
                "• order_id (discrete numerical)\n"
                "• total_price (continuous numerical)\n"
                "• country (nominal categorical)\n"
                "• rating (ordinal categorical)\n"
                "• order_date (time-series)\n"
                "• review_text (unstructured)\n"
                "Each column needs different treatment."
            ),
            "whyItMatters": (
                "Using the wrong technique for a data type gives wrong results. "
                "Calculating the average of a 'country' column is meaningless. "
                "Knowing your types is step zero of any analysis."
            ),
        },
        "points": 10,
        "order": 2,
    },
    {
        "card_id": "k3",
        "card_type": "knowledge",
        "title": "The 3 Statistics Every Analyst Needs",
        "content": "Mean, Median, and Standard Deviation — three numbers that can summarize an entire dataset and expose its secrets.",
        "details": {
            "explanation": (
                "Mean: Average. Sensitive to outliers. Good for symmetric data.\n"
                "Median: Middle value. Resistant to outliers. Better for skewed data.\n"
                "Std Dev: How spread out the data is. Low = clustered, High = scattered.\n\n"
                "Rule: always check mean vs median. If they differ a lot, you have skew or outliers."
            ),
            "example": (
                "Employee salaries: [30k, 32k, 31k, 33k, 500k]\n"
                "Mean = 125k (misleading — one outlier inflated it)\n"
                "Median = 32k (true picture of a typical employee)\n\n"
                "This is why news reports use median household income, not mean."
            ),
            "whyItMatters": (
                "Averages lie. A company can have a mean salary of $125k "
                "where 4 of 5 employees earn $32k. "
                "Statistical literacy protects you from being misled — and from misleading others."
            ),
        },
        "points": 10,
        "order": 3,
    },
    {
        "card_id": "a1",
        "card_type": "action",
        "title": "Spot the Dirty Data",
        "content": "Here is a sample dataset row: [user_id: NULL, age: -5, email: 'john@', country: 'EG ', signup_date: '2099-01-01']. Identify every data quality issue and state how you'd fix each one.",
        "details": {
            "timeLimit": "15 minutes",
            "expectedOutput": (
                "A list of every issue found (at least 5) with:\n"
                "• What the problem is\n"
                "• Why it's a problem\n"
                "• How you'd fix or handle it (drop, impute, flag, correct)"
            ),
            "instructorTip": (
                "Real datasets are always dirty. "
                "Issues to look for: nulls, impossible values (negative age), "
                "truncated strings (invalid email), extra whitespace, "
                "and future dates in historical fields. "
                "Data cleaning is not glamorous — it's essential."
            ),
        },
        "points": 20,
        "order": 4,
    },
    {
        "card_id": "q1",
        "card_type": "quiz",
        "title": "Mean vs Median",
        "content": "A dataset of house prices in a city has a mean of $850,000 and a median of $320,000. What does this tell you?",
        "details": {
            "options": [
                "The data is normally distributed with no outliers",
                "A few very expensive houses are skewing the average upward",
                "The median is wrong and should equal the mean",
                "Most houses cost around $850,000",
            ],
            "correctAnswer": 1,
            "explanation": (
                "When mean >> median, the data is right-skewed — a small number of very high values "
                "are pulling the mean up. The median ($320k) is the better representation "
                "of what a typical house costs. This pattern appears in income, wealth, and price data."
            ),
        },
        "points": 15,
        "order": 5,
    },
    {
        "card_id": "k4",
        "card_type": "knowledge",
        "title": "Data Visualization — Chart the Right Thing",
        "content": "A chart that uses the wrong type misleads even when the data is correct. Choosing the right visualization is a skill, not an accident.",
        "details": {
            "explanation": (
                "Bar chart: Compare categories (sales by region)\n"
                "Line chart: Show trends over time (revenue by month)\n"
                "Scatter plot: Show correlation between two numerical variables\n"
                "Histogram: Show distribution of a single numerical variable\n"
                "Pie chart: Show parts of a whole — but only when you have ≤5 slices\n\n"
                "Rule: if you're showing change over time, use a line. Always."
            ),
            "example": (
                "A team showed monthly website traffic using a bar chart. "
                "The trend was invisible. "
                "Switched to a line chart — immediately saw a 40% traffic drop in March "
                "that the bar chart buried. "
                "Same data, different chart, different insight."
            ),
            "whyItMatters": (
                "McKinsey research: executives make decisions 28% faster "
                "when information is presented visually. "
                "The best analysis in the world is useless if nobody understands the chart."
            ),
        },
        "points": 10,
        "order": 6,
    },
    {
        "card_id": "q2",
        "card_type": "quiz",
        "title": "Pick the Right Chart",
        "content": "You want to show how a startup's monthly revenue has changed over 12 months. Which chart type is most appropriate?",
        "details": {
            "options": [
                "Pie chart",
                "Bar chart",
                "Line chart",
                "Scatter plot",
            ],
            "correctAnswer": 2,
            "explanation": (
                "Line charts are the gold standard for time-series data. "
                "They make trends, seasonality, and inflection points immediately visible. "
                "A bar chart works too but makes it harder to see the rate of change. "
                "Pie charts never work for time-series data."
            ),
        },
        "points": 15,
        "order": 7,
    },
    {
        "card_id": "d1",
        "card_type": "discussion",
        "title": "Data Decision You've Seen Go Wrong",
        "content": "Describe a real situation where a decision was made without proper data — or where data was misread. What happened? What should have been done differently?",
        "details": {
            "discussionGoal": (
                "Data literacy is about recognizing bad data decisions as much as making good ones. "
                "Connecting theory to a real experience makes the lesson stick."
            ),
            "followUp": (
                "Now think of the opposite: a decision in your life or work "
                "that SHOULD be data-driven but is currently based on gut feeling. "
                "What data would you collect to improve it?"
            ),
        },
        "points": 15,
        "order": 8,
    },
    {
        "card_id": "a2",
        "card_type": "action",
        "title": "Mini Analysis: Find the Insight",
        "content": (
            "You run an online store. Last month's data:\n"
            "Mon: 120 orders | Tue: 95 | Wed: 88 | Thu: 102 | Fri: 210 | Sat: 185 | Sun: 60\n\n"
            "Calculate: (1) mean daily orders, (2) median daily orders, "
            "(3) which day is the outlier, (4) one business recommendation based on this data."
        ),
        "details": {
            "timeLimit": "20 minutes",
            "expectedOutput": (
                "Calculations for mean and median (show your work). "
                "Identify the outlier day and explain why it stands out. "
                "One specific, actionable business recommendation with reasoning."
            ),
            "instructorTip": (
                "Don't just report numbers — tell the story behind them. "
                "A good data analyst answers 'so what?' after every number. "
                "Friday is obviously the peak — the interesting question is WHY, "
                "and what to do about it."
            ),
        },
        "points": 25,
        "order": 9,
    },
    {
        "card_id": "p1",
        "card_type": "power",
        "title": "Data Detective — Challenge the Claim",
        "content": "Play this card to earn double points on your next quiz. Condition: find a real-world statistic online that is misleading or taken out of context. Share it and explain the flaw.",
        "details": {
            "usageRule": (
                "Post the misleading statistic + your explanation of why it's misleading "
                "in the discussion. Then claim double points on your next quiz card."
            ),
            "learningEffect": (
                "Statistical manipulation is everywhere — in marketing, politics, and media. "
                "Learning to spot it makes you a better analyst and a more informed citizen."
            ),
        },
        "points": 0,
        "order": 10,
    },
]


class Command(BaseCommand):
    help = "Seed 1 new course: Data Science Fundamentals"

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

        ar_file = Path(__file__).parent / "seed_courses_batch3_ar.json"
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
