from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.utils import timezone
from api.courses.models import CourseCategory, Course, Card

User = get_user_model()

COURSE = {
    "title": "REST API Design Best Practices",
    "slug": "rest-api-design-best-practices",
    "subtitle": "Build APIs Developers Actually Love to Use",
    "description": "A well-designed API is a joy to use. A poorly designed one costs weeks of debugging. This course teaches the principles, patterns, and conventions behind RESTful APIs that are intuitive, consistent, and production-ready.",
    "category_slug": "web-development",
    "difficulty": "intermediate",
    "pricing_type": "one_time",
    "price": "54.00",
    "duration_hours": 7,
    "age_group": "18+",
    "language": "en",
    "learning_outcomes": [
        "Design resource-oriented URLs that are intuitive and consistent",
        "Use HTTP methods and status codes correctly",
        "Version APIs without breaking existing clients",
        "Handle errors in a way that helps developers debug fast",
        "Secure and document a production-ready API",
    ],
    "status": "published",
    "is_featured": False,
}

CARDS = [
    {
        "card_id": "k1",
        "card_type": "knowledge",
        "title": "REST Principles — The 6 Constraints",
        "content": "REST is not a protocol — it's an architectural style with 6 constraints. Understanding them explains why good APIs are designed the way they are.",
        "details": {
            "explanation": "1. Client-Server: UI and data storage are separated\n2. Stateless: each request contains all info needed — no session on server\n3. Cacheable: responses must define themselves as cacheable or not\n4. Uniform Interface: consistent resource identification via URIs\n5. Layered System: client doesn't know if it's talking to server or proxy\n6. Code on Demand (optional): server can send executable code\n\nThe most important for API design: Stateless + Uniform Interface.",
            "example": "Stateless means: never store 'current user' in server session. Every request must include auth (JWT token). This makes APIs horizontally scalable — any server can handle any request.",
            "whyItMatters": "These constraints are why REST APIs work at web scale. Instagram, Twitter, Stripe — all REST. The constraints force good design decisions.",
        },
        "points": 10,
        "order": 1,
        "is_preview": True,
    },
    {
        "card_id": "k2",
        "card_type": "knowledge",
        "title": "URL Design — Resources, Not Actions",
        "content": "REST URLs represent resources (nouns), not actions (verbs). The HTTP method IS the action. This distinction is the most common REST mistake.",
        "details": {
            "explanation": "Wrong (action-based):\nPOST /getUser\nPOST /createOrder\nGET  /deleteProduct?id=5\n\nRight (resource-based):\nGET    /users/:id\nPOST   /orders\nDELETE /products/:id\n\nURL conventions:\n- Plural nouns: /users, /orders, /products\n- Lowercase with hyphens: /blog-posts not /blogPosts\n- Nested for relationships: /users/:id/orders\n- No trailing slash: /users not /users/",
            "example": "Stripe's API:\nGET  /v1/customers/:id\nPOST /v1/customers\nPOST /v1/customers/:id/subscriptions\nDELETE /v1/subscriptions/:id\n\nEvery URL is a noun. Every action is an HTTP method. Clean, predictable, learnable.",
            "whyItMatters": "Consistent URL design means developers can guess your API structure. A developer using Stripe knows that if GET /customers exists, POST /customers probably creates one. Intuitive APIs reduce integration time by hours.",
        },
        "points": 10,
        "order": 2,
    },
    {
        "card_id": "k3",
        "card_type": "knowledge",
        "title": "HTTP Status Codes — Speak the Protocol",
        "content": "Status codes are your API's primary communication channel. Using them correctly means developers know exactly what happened without reading a wall of error text.",
        "details": {
            "explanation": "Key status codes every API must use correctly:\n\n2xx Success:\n200 OK — general success\n201 Created — resource created (POST)\n204 No Content — success, no body (DELETE)\n\n4xx Client Errors:\n400 Bad Request — invalid input\n401 Unauthorized — not authenticated\n403 Forbidden — authenticated but not allowed\n404 Not Found — resource doesn't exist\n409 Conflict — e.g., duplicate email\n422 Unprocessable — validation failed\n\n5xx Server Errors:\n500 Internal Server Error — something broke\n503 Service Unavailable — down for maintenance",
            "example": "User tries to register with an email already taken:\n❌ Wrong: 200 OK with body {success: false, message: 'email exists'}\n✅ Right: 409 Conflict with body {error: 'email_taken', message: 'A user with this email already exists'}\n\nWith the wrong approach, every HTTP client has to parse the body to detect errors. With 409, any HTTP library handles it automatically.",
            "whyItMatters": "Correct status codes let frontend developers write clean error handling. They can check response.status === 401 and redirect to login — without parsing JSON.",
        },
        "points": 10,
        "order": 3,
    },
    {
        "card_id": "a1",
        "card_type": "action",
        "title": "Design a Blog API",
        "content": "Design the full REST API for a blog platform with: posts, comments, users, and tags. Define every endpoint with method, URL, request body, and response status codes.",
        "details": {
            "timeLimit": "25 minutes",
            "expectedOutput": "A table with columns: Method | URL | Description | Request Body | Success Status | Error Statuses\nMinimum 12 endpoints covering all 4 resources.\nAt least one nested resource (e.g., /posts/:id/comments).",
            "instructorTip": "Start with the resources: User, Post, Comment, Tag.\nFor each resource think: Create (POST), Read one (GET /:id), Read all (GET /), Update (PUT/PATCH /:id), Delete (DELETE /:id).\nNot all resources need all 5 operations — be intentional.",
        },
        "points": 20,
        "order": 4,
    },
    {
        "card_id": "q1",
        "card_type": "quiz",
        "title": "Status Code Quiz",
        "content": "A user sends a DELETE request to /posts/999 but post 999 doesn't exist. What status code should the API return?",
        "details": {
            "options": ["200 OK", "204 No Content", "404 Not Found", "400 Bad Request"],
            "correctAnswer": 2,
            "explanation": "404 Not Found — the resource doesn't exist. 204 would mean deletion succeeded with no content to return. 200 would imply success. 400 would mean the request itself was malformed. When a resource can't be found, always return 404.",
        },
        "points": 15,
        "order": 5,
    },
    {
        "card_id": "k4",
        "card_type": "knowledge",
        "title": "API Versioning — Never Break Your Clients",
        "content": "APIs are contracts. Once published, clients depend on them. Versioning lets you evolve your API without breaking existing integrations.",
        "details": {
            "explanation": "Versioning strategies:\n\nURL versioning (most common, most explicit):\nGET /v1/users\nGET /v2/users\n\nHeader versioning:\nGET /users\nAccept: application/vnd.myapi.v2+json\n\nQuery param versioning:\nGET /users?version=2\n\nBest practice: URL versioning.\nWhy: visible, cacheable, bookmarkable, works with all HTTP clients.\n\nWhen to bump version: any breaking change\n- Removing a field\n- Changing a field's type\n- Changing URL structure\n- Changing behavior\n\nNon-breaking (no version bump needed):\n- Adding new fields\n- Adding new endpoints",
            "example": "Stripe has run v1 of their API since 2011 — 13+ years. They add new fields freely but never remove old ones from v1. When they need breaking changes, they version at the account level, letting each integration stay on its version indefinitely.",
            "whyItMatters": "An API without versioning strategy eventually forces all clients to update simultaneously — an impossible coordination problem at scale.",
        },
        "points": 10,
        "order": 6,
    },
    {
        "card_id": "q2",
        "card_type": "quiz",
        "title": "REST URL Design Quiz",
        "content": "Which URL correctly follows REST conventions for fetching all orders belonging to user 42?",
        "details": {
            "options": [
                "/getOrdersForUser?userId=42",
                "/user/42/orders",
                "/users/42/orders",
                "/orders/user/42",
            ],
            "correctAnswer": 2,
            "explanation": "/users/42/orders is correct: plural resource name (/users), ID parameter (/42), nested relationship (/orders). Option B uses singular 'user'. Option A uses a verb. Option D inverts the hierarchy (orders don't own users).",
        },
        "points": 15,
        "order": 7,
    },
    {
        "card_id": "d1",
        "card_type": "discussion",
        "title": "The Worst API You've Used",
        "content": "Every developer has worked with a terrible API — inconsistent URLs, wrong status codes, no documentation, or confusing naming. Describe your worst API experience. What specific design decision made it painful?",
        "details": {
            "discussionGoal": "Frustration with bad APIs is the best motivation to design good ones. Analyzing what went wrong builds the instinct to avoid the same mistakes.",
            "followUp": "Now describe the best-designed API you've used. What made it pleasant? What specific convention or decision would you steal for your own APIs?",
        },
        "points": 15,
        "order": 8,
    },
    {
        "card_id": "a2",
        "card_type": "action",
        "title": "Design an Error Response Standard",
        "content": "Design a consistent error response format for an API. It must handle: validation errors (multiple fields), auth errors, not found errors, and server errors. Write the JSON structure for each.",
        "details": {
            "timeLimit": "20 minutes",
            "expectedOutput": "4 example JSON error responses (one per error type).\nA consistent structure across all 4 (same fields, different values).\nA brief explanation of each field and why it's included.",
            "instructorTip": "Good error response fields:\n- error: machine-readable code (e.g., 'validation_failed')\n- message: human-readable description\n- details: array of field-level errors for validation\n- statusCode: the HTTP status (redundant but helpful)\n- timestamp: when it happened\n- path: the request URL\n\nLook at how Stripe, GitHub, or Twilio format their errors for inspiration.",
        },
        "points": 25,
        "order": 9,
    },
    {
        "card_id": "p1",
        "card_type": "power",
        "title": "API Review — Roast My Endpoints",
        "content": "Play this card to get expert feedback: post your API design (from the action cards) and invite the group to find every REST violation, inconsistency, or improvement opportunity.",
        "details": {
            "usageRule": "Post your API endpoint list. Others review and flag: wrong HTTP methods, bad URL structure, missing status codes, naming inconsistencies. You must respond to each critique with either a fix or a defense.",
            "learningEffect": "API design is subjective but not arbitrary. Defending your decisions forces you to internalize the principles. Hearing alternative perspectives expands your design vocabulary.",
        },
        "points": 0,
        "order": 10,
    },
]


class Command(BaseCommand):
    help = "Seed: REST API Design Best Practices"

    def add_arguments(self, parser):
        parser.add_argument("--dry-run", action="store_true")

    def handle(self, *args, **options):
        from api.courses.publish_guard import allow_ungated_publish

        with allow_ungated_publish():  # staff-only seed: curated courses are created as published
            return self._handle_seed(*args, **options)

    def _handle_seed(self, *args, **options):
        dry_run = options["dry_run"]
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

        self.stdout.write(f"Course: {COURSE['title']} | Category: {category}")
        if dry_run:
            COURSE["category_slug"] = cat_slug
            return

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
        COURSE["category_slug"] = cat_slug

        ar_count = self._apply_arabic(course)
        self.stdout.write(
            self.style.SUCCESS(
                f"Created: {course.title} — {course.total_cards} cards, {ar_count} Arabic fields applied"
            )
        )

    def _apply_arabic(self, course):
        import json
        from pathlib import Path

        ar_file = Path(__file__).parent / "seed_c26_ar.json"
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
