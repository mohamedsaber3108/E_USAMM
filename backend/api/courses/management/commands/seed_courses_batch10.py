"""
Management command: seed_courses_batch10
Adds 1 new course:
  1. SQL for Beginners  (Technology > Data Science)
"""

from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.utils import timezone
from api.courses.models import CourseCategory, Course, Card

User = get_user_model()

COURSE = {
    "title": "SQL for Beginners",
    "slug": "sql-for-beginners",
    "subtitle": "Query Any Database with Confidence",
    "description": (
        "SQL is the language of data. Every company in the world stores data in databases — "
        "and SQL is how you talk to them. "
        "This course takes you from your first SELECT query to joining multiple tables, "
        "filtering, aggregating, and writing queries that answer real business questions. "
        "No prior programming experience required."
    ),
    "category_slug": "data-science",
    "difficulty": "beginner",
    "pricing_type": "free",
    "price": "0.00",
    "duration_hours": 6,
    "age_group": "18+",
    "language": "en",
    "learning_outcomes": [
        "Write SELECT queries to retrieve and filter data",
        "Use GROUP BY and aggregate functions to summarize data",
        "Join multiple tables to answer complex questions",
        "Insert, update, and delete records safely",
        "Design a simple relational database schema",
    ],
    "status": "published",
    "is_featured": True,
}

CARDS = [
    {
        "card_id": "k1",
        "card_type": "knowledge",
        "title": "What is SQL and Why Does It Matter?",
        "content": "SQL (Structured Query Language) is the standard language for interacting with relational databases. It's 50 years old, runs everywhere, and is the most useful skill you can learn in one weekend.",
        "details": {
            "explanation": (
                "A relational database stores data in tables — rows and columns, "
                "like a spreadsheet but with superpowers: relationships between tables, "
                "data integrity rules, and the ability to query millions of rows instantly.\n\n"
                "SQL lets you:\n"
                "• Ask questions: SELECT — 'show me all orders over $500'\n"
                "• Add data: INSERT — 'add this new user'\n"
                "• Change data: UPDATE — 'change this user's email'\n"
                "• Remove data: DELETE — 'remove orders older than 2 years'\n"
                "• Define structure: CREATE TABLE, ALTER TABLE"
            ),
            "example": (
                "Every time you:\n"
                "• Search on Amazon → SQL query\n"
                "• Log into Instagram → SQL query\n"
                "• Check your bank balance → SQL query\n"
                "• Run a report in your company's dashboard → SQL query\n\n"
                "SQL is invisible infrastructure that runs the digital world."
            ),
            "whyItMatters": (
                "SQL is the #1 most requested data skill on job boards — "
                "ahead of Python, Excel, and Tableau. "
                "It's used by developers, analysts, product managers, marketers, and founders. "
                "It's the universal language of business data."
            ),
        },
        "points": 10,
        "order": 1,
        "is_preview": True,
    },
    {
        "card_id": "k2",
        "card_type": "knowledge",
        "title": "Your First SELECT Query",
        "content": "SELECT is the most important SQL command. It retrieves data from a table. Every SQL query you'll ever write starts here.",
        "details": {
            "explanation": (
                "Basic syntax:\n"
                "SELECT column1, column2\n"
                "FROM table_name\n"
                "WHERE condition\n"
                "ORDER BY column;\n\n"
                "Examples:\n"
                "-- All columns, all rows\n"
                "SELECT * FROM users;\n\n"
                "-- Specific columns\n"
                "SELECT first_name, email FROM users;\n\n"
                "-- With filter\n"
                "SELECT * FROM orders WHERE total_price > 500;\n\n"
                "-- Sorted\n"
                "SELECT * FROM products ORDER BY price DESC;"
            ),
            "example": (
                "Business question: 'Who are our customers in Cairo?'\n\n"
                "SELECT first_name, last_name, email\n"
                "FROM customers\n"
                "WHERE city = 'Cairo'\n"
                "ORDER BY last_name;\n\n"
                "That's it. Real business insight in 4 lines."
            ),
            "whyItMatters": (
                "SELECT is 80% of what most data professionals do daily. "
                "Master the SELECT statement and you can answer most business questions "
                "without writing a single line of Python or Excel formula."
            ),
        },
        "points": 10,
        "order": 2,
    },
    {
        "card_id": "k3",
        "card_type": "knowledge",
        "title": "GROUP BY & Aggregates — Summarize Your Data",
        "content": "Aggregate functions (COUNT, SUM, AVG, MAX, MIN) plus GROUP BY let you turn thousands of rows into meaningful summaries in one query.",
        "details": {
            "explanation": (
                "Aggregate functions:\n"
                "• COUNT(*) — how many rows\n"
                "• SUM(column) — total\n"
                "• AVG(column) — average\n"
                "• MAX(column) — highest value\n"
                "• MIN(column) — lowest value\n\n"
                "GROUP BY groups rows by a column before aggregating:\n\n"
                "SELECT city, COUNT(*) as total_customers\n"
                "FROM customers\n"
                "GROUP BY city\n"
                "ORDER BY total_customers DESC;\n\n"
                "HAVING filters AFTER grouping (WHERE filters BEFORE):\n"
                "HAVING COUNT(*) > 100  -- only cities with 100+ customers"
            ),
            "example": (
                "Business question: 'What's our revenue by product category this month?'\n\n"
                "SELECT category, SUM(total_price) as revenue\n"
                "FROM orders\n"
                "WHERE order_date >= '2026-02-01'\n"
                "GROUP BY category\n"
                "ORDER BY revenue DESC;\n\n"
                "This query powers every sales dashboard in the world."
            ),
            "whyItMatters": (
                "Raw data answers nothing. Aggregated data answers everything. "
                "GROUP BY is how you go from 'a million order records' "
                "to 'our top 3 revenue categories this quarter.'"
            ),
        },
        "points": 10,
        "order": 3,
    },
    {
        "card_id": "a1",
        "card_type": "action",
        "title": "Write 3 Business Queries",
        "content": (
            "Given this table: orders(id, customer_id, product, category, total_price, city, order_date)\n\n"
            "Write SQL queries to answer:\n"
            "1. How many orders were placed in each city?\n"
            "2. What is the average order value per product category?\n"
            "3. Which 5 cities have the highest total revenue?"
        ),
        "details": {
            "timeLimit": "20 minutes",
            "expectedOutput": (
                "3 complete SQL queries — one per question. "
                "Each query should be correct, readable, and use proper formatting "
                "(uppercase keywords, lowercase table/column names, indentation)."
            ),
            "instructorTip": (
                "Use SQLiteOnline.com or db-fiddle.com to test your queries free. "
                "Create the table and insert 5-10 fake rows to test. "
                "Query 3 needs ORDER BY + LIMIT. "
                "Formatting matters: clean SQL is easier to debug and maintain."
            ),
        },
        "points": 20,
        "order": 4,
    },
    {
        "card_id": "q1",
        "card_type": "quiz",
        "title": "WHERE vs HAVING",
        "content": "You want to find product categories where total sales exceed $10,000. Which clause filters the aggregated result?",
        "details": {
            "options": [
                "WHERE total_sales > 10000",
                "HAVING SUM(total_price) > 10000",
                "FILTER SUM(total_price) > 10000",
                "AND total_sales > 10000",
            ],
            "correctAnswer": 1,
            "explanation": (
                "HAVING filters after GROUP BY on aggregated values. "
                "WHERE filters individual rows before aggregation. "
                "You can't use WHERE with aggregate functions like SUM() — "
                "that's exactly what HAVING is for. "
                "FILTER and AND are not valid in this context."
            ),
        },
        "points": 15,
        "order": 5,
    },
    {
        "card_id": "k4",
        "card_type": "knowledge",
        "title": "JOINs — Combining Tables",
        "content": "Real databases have many tables. JOINs let you combine them to answer questions that span multiple tables — which is most real-world questions.",
        "details": {
            "explanation": (
                "INNER JOIN — only rows that match in BOTH tables:\n"
                "SELECT customers.name, orders.total_price\n"
                "FROM customers\n"
                "INNER JOIN orders ON customers.id = orders.customer_id;\n\n"
                "LEFT JOIN — all rows from left table, matched rows from right:\n"
                "-- Includes customers with NO orders (total_price will be NULL)\n"
                "SELECT customers.name, orders.total_price\n"
                "FROM customers\n"
                "LEFT JOIN orders ON customers.id = orders.customer_id;\n\n"
                "Think of it as: INNER = intersection, LEFT = keep everything from the left"
            ),
            "example": (
                "Business question: 'Which customers have never placed an order?'\n\n"
                "SELECT customers.name, customers.email\n"
                "FROM customers\n"
                "LEFT JOIN orders ON customers.id = orders.customer_id\n"
                "WHERE orders.id IS NULL;\n\n"
                "LEFT JOIN keeps all customers. "
                "WHERE orders.id IS NULL filters to only those with no match. "
                "These are your inactive customers — perfect for a win-back campaign."
            ),
            "whyItMatters": (
                "In real databases, a single business question often touches 3-5 tables. "
                "JOINs are how you navigate that complexity. "
                "Master JOINs and you can query any database, no matter how complex."
            ),
        },
        "points": 10,
        "order": 6,
    },
    {
        "card_id": "q2",
        "card_type": "quiz",
        "title": "JOIN Type Quiz",
        "content": "You want to list ALL products, including those that have never been ordered. Which JOIN should you use between the products and order_items tables?",
        "details": {
            "options": [
                "INNER JOIN — to match only products with orders",
                "RIGHT JOIN products — to keep all product records",
                "LEFT JOIN with products as the left table",
                "CROSS JOIN — to combine all rows",
            ],
            "correctAnswer": 2,
            "explanation": (
                "LEFT JOIN with products on the left keeps ALL products — "
                "even those with no matching order_items row (NULL). "
                "INNER JOIN would exclude products never ordered. "
                "RIGHT JOIN would work if order_items was on the left, but it's confusing. "
                "CROSS JOIN creates a cartesian product — almost never what you want."
            ),
        },
        "points": 15,
        "order": 7,
    },
    {
        "card_id": "d1",
        "card_type": "discussion",
        "title": "A Question You'd Answer with SQL",
        "content": "Think of a business, project, or situation in your life where you have data (or wish you did). What's one question you'd answer with SQL if you had the database?",
        "details": {
            "discussionGoal": (
                "SQL is only powerful when connected to real problems. "
                "Describing a real question you'd answer forces you to think in tables and queries — "
                "which is exactly how SQL pros think."
            ),
            "followUp": (
                "Try to sketch the table structure you'd need: "
                "what table names, what columns? "
                "You don't need to be exact — just think through what data you'd store "
                "and how you'd structure it."
            ),
        },
        "points": 15,
        "order": 8,
    },
    {
        "card_id": "a2",
        "card_type": "action",
        "title": "Mini Project: E-commerce Analysis",
        "content": (
            "You have 3 tables: customers(id, name, city), orders(id, customer_id, total_price, order_date), products(id, order_id, name, category).\n\n"
            "Write queries to answer:\n"
            "1. Top 3 customers by total spend\n"
            "2. Total revenue per category this year\n"
            "3. Customers who placed more than 3 orders\n"
            "4. Which city has the highest average order value?"
        ),
        "details": {
            "timeLimit": "30 minutes",
            "expectedOutput": (
                "4 complete, working SQL queries. "
                "Use JOINs where needed. "
                "Use GROUP BY + aggregates for summaries. "
                "Each query should be formatted cleanly with comments explaining what it answers."
            ),
            "instructorTip": (
                "Query 1: JOIN orders, GROUP BY customer, ORDER BY SUM(total_price) DESC, LIMIT 3\n"
                "Query 3: GROUP BY customer_id, HAVING COUNT(*) > 3\n"
                "Query 4: JOIN customers + orders, GROUP BY city, ORDER BY AVG(total_price) DESC, LIMIT 1\n"
                "Build each query step by step — write the SELECT first, add the JOIN, then the GROUP BY."
            ),
        },
        "points": 25,
        "order": 9,
    },
    {
        "card_id": "p1",
        "card_type": "power",
        "title": "Query Challenge — Stump the Group",
        "content": "Play this card to post a SQL puzzle: describe a business question in plain English and challenge others to write the query. First correct answer wins bonus points.",
        "details": {
            "usageRule": (
                "Write a business question in plain English (no SQL). "
                "Define the table structure (2-3 tables max). "
                "The first learner to post the correct query wins 15 bonus points. "
                "You judge correctness."
            ),
            "learningEffect": (
                "Translating business questions to SQL is the real skill — "
                "not memorizing syntax. "
                "This card trains exactly that: going from 'I need to know X' "
                "to 'SELECT ... FROM ... WHERE ...'"
            ),
        },
        "points": 0,
        "order": 10,
    },
]


class Command(BaseCommand):
    help = "Seed 1 new course: SQL for Beginners"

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

        ar_file = Path(__file__).parent / "seed_courses_batch10_ar.json"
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
