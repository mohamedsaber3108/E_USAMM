from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.utils import timezone
from api.courses.models import CourseCategory, Course, Card

User = get_user_model()
COURSE = {
    "title": "Node.js & Express Fundamentals",
    "slug": "nodejs-express-fundamentals",
    "subtitle": "Build Fast, Scalable Backend APIs with JavaScript",
    "description": "Node.js lets you run JavaScript on the server. Express is the most popular framework built on top of it. Together they power backends for Netflix, LinkedIn, and Uber. This course teaches you to build real REST APIs, handle middleware, manage routes, and connect to databases.",
    "category_slug": "web-development",
    "difficulty": "intermediate",
    "pricing_type": "one_time",
    "price": "54.00",
    "duration_hours": 8,
    "age_group": "18+",
    "language": "en",
    "learning_outcomes": [
        "Understand Node.js event loop and async programming",
        "Build and structure an Express REST API",
        "Use middleware for auth, logging, and error handling",
        "Connect to a database and perform CRUD operations",
        "Deploy a Node.js API to production",
    ],
    "status": "published",
    "is_featured": False,
}
CARDS = [
    {
        "card_id": "k1",
        "card_type": "knowledge",
        "title": "Node.js — JavaScript Everywhere",
        "content": "Node.js takes JavaScript out of the browser and onto the server. Its non-blocking, event-driven architecture makes it exceptionally fast for I/O-heavy workloads.",
        "details": {
            "explanation": "Traditional server (PHP, Ruby): each request spawns a thread. Thread waits for DB response. Thread is blocked. 1000 concurrent requests = 1000 blocked threads.\n\nNode.js: single thread. Event loop. When DB is processing, Node serves other requests. When DB responds, callback fires.\n\nResult: Node handles thousands of concurrent connections with minimal memory.",
            "example": "Netflix switched from Java to Node.js. Result: startup time reduced by 70%, server count reduced by 40%. Same traffic, less infrastructure.",
            "whyItMatters": "npm has 2.1 million packages — the largest ecosystem of any language. Node.js powers the backend of some of the most visited sites on earth.",
        },
        "points": 10,
        "order": 1,
        "is_preview": True,
    },
    {
        "card_id": "k2",
        "card_type": "knowledge",
        "title": "Express — The Minimal Framework",
        "content": "Express adds routing, middleware, and request/response helpers to raw Node.js. It's intentionally minimal — you compose the features you need.",
        "details": {
            "explanation": "const express = require('express')\nconst app = express()\napp.use(express.json())\n\napp.get('/users', (req, res) => {\n  res.json({ users: [] })\n})\n\napp.post('/users', (req, res) => {\n  const user = req.body\n  // save to DB\n  res.status(201).json(user)\n})\n\napp.listen(3000, () => console.log('Running on 3000'))",
            "example": "Express handles: routing (app.get/post/put/delete), middleware (app.use), request parsing (req.body, req.params, req.query), and response (res.json, res.status, res.send).",
            "whyItMatters": "Express is used by 10+ million projects on npm. Learning Express means learning the patterns that NestJS, Fastify, and every Node framework builds on.",
        },
        "points": 10,
        "order": 2,
    },
    {
        "card_id": "k3",
        "card_type": "knowledge",
        "title": "Middleware — The Express Superpower",
        "content": "Middleware functions run between the request and response. They're how you add authentication, logging, validation, and error handling without cluttering your route handlers.",
        "details": {
            "explanation": "Middleware signature: (req, res, next) => {}\n\nCall next() to pass to the next middleware.\nDon't call next() to end the request cycle.\n\nTypes:\n- Application-level: app.use() — runs on all routes\n- Router-level: router.use() — runs on specific route groups\n- Error-handling: (err, req, res, next) — 4 parameters\n- Built-in: express.json(), express.static()\n- Third-party: cors, morgan, helmet",
            "example": "Auth middleware:\nconst authMiddleware = (req, res, next) => {\n  const token = req.headers.authorization\n  if (!token) return res.status(401).json({ error: 'Unauthorized' })\n  req.user = verifyToken(token)\n  next()\n}\n\napp.get('/dashboard', authMiddleware, (req, res) => {\n  res.json({ user: req.user })\n})\n\nOnly authenticated requests reach the route handler.",
            "whyItMatters": "Middleware enables separation of concerns — auth logic, logging, error handling all live in their own place. Routes stay clean.",
        },
        "points": 10,
        "order": 3,
    },
    {
        "card_id": "a1",
        "card_type": "action",
        "title": "Build a CRUD API",
        "content": "Build an Express REST API for a 'todos' resource. Include: GET /todos, GET /todos/:id, POST /todos, PUT /todos/:id, DELETE /todos/:id. Use an in-memory array (no DB needed).",
        "details": {
            "timeLimit": "30 minutes",
            "expectedOutput": "Working Express server with all 5 endpoints.\nTest with curl or Postman.\nProper status codes: 200, 201, 204, 404.",
            "instructorTip": "Start with the array: let todos = []. Each todo: { id, title, completed }.\nFor POST: push to array, return 201 with the new todo.\nFor PUT: find by id, update, return 200.\nFor DELETE: filter out by id, return 204 (no body).",
        },
        "points": 20,
        "order": 4,
    },
    {
        "card_id": "q1",
        "card_type": "quiz",
        "title": "Middleware Quiz",
        "content": "In Express middleware, what does calling next() do?",
        "details": {
            "options": [
                "Ends the request-response cycle",
                "Passes control to the next matching middleware or route handler",
                "Sends a 200 response",
                "Moves to the next request in the queue",
            ],
            "correctAnswer": 1,
            "explanation": "next() passes control to the next middleware function or route handler in the stack. Not calling next() (and not sending a response) results in a hanging request. Calling next(err) passes control to the error-handling middleware.",
        },
        "points": 15,
        "order": 5,
    },
    {
        "card_id": "k4",
        "card_type": "knowledge",
        "title": "Async/Await in Express",
        "content": "Node.js is async by nature. Async/await makes asynchronous code readable. But unhandled promise rejections crash your server — you need to handle them correctly.",
        "details": {
            "explanation": "Without error handling:\napp.get('/users/:id', async (req, res) => {\n  const user = await db.findUser(req.params.id)  // throws if DB is down\n  res.json(user)  // never reached\n  // Express hangs — no response sent\n})\n\nWith error handling:\napp.get('/users/:id', async (req, res, next) => {\n  try {\n    const user = await db.findUser(req.params.id)\n    if (!user) return res.status(404).json({ error: 'Not found' })\n    res.json(user)\n  } catch (err) {\n    next(err)  // passes to error middleware\n  }\n})",
            "example": "async wrapper utility:\nconst asyncHandler = fn => (req, res, next) =>\n  Promise.resolve(fn(req, res, next)).catch(next)\n\napp.get('/users', asyncHandler(async (req, res) => {\n  const users = await db.getAll()\n  res.json(users)\n}))\n\nNo try/catch in every route. Errors automatically forwarded to error middleware.",
            "whyItMatters": "Unhandled promise rejections crash Node.js processes. Production APIs need comprehensive async error handling — this pattern is industry standard.",
        },
        "points": 10,
        "order": 6,
    },
    {
        "card_id": "q2",
        "card_type": "quiz",
        "title": "HTTP Methods Quiz",
        "content": "A client sends a PATCH request to /users/42 with { bio: 'new bio' }. What should this endpoint do?",
        "details": {
            "options": [
                "Replace the entire user object with the request body",
                "Partially update the user — only the fields provided",
                "Delete the user and recreate with new data",
                "Return the user's current data without updating",
            ],
            "correctAnswer": 1,
            "explanation": "PATCH is for partial updates — only the fields provided are updated, others remain unchanged. PUT replaces the entire resource. This distinction matters: a PATCH with only { bio } should not clear the user's email, name, or other fields.",
        },
        "points": 15,
        "order": 7,
    },
    {
        "card_id": "d1",
        "card_type": "discussion",
        "title": "API Architecture Decision",
        "content": "You're building a new SaaS product solo. Should you use Node.js/Express (maximum flexibility, you write everything) or NestJS (opinionated, structured, more boilerplate)? What factors would influence your decision?",
        "details": {
            "discussionGoal": "Framework decisions are architectural decisions with long-term consequences. Debating them with concrete tradeoffs builds engineering judgment.",
            "followUp": "What's your current backend stack? What would you change if you were starting today? What pain points does your current choice cause?",
        },
        "points": 15,
        "order": 8,
    },
    {
        "card_id": "a2",
        "card_type": "action",
        "title": "Add Auth Middleware",
        "content": "Extend your CRUD API with JWT authentication. Add: POST /auth/login (returns a token), a middleware that validates the token, and protect all write endpoints (POST, PUT, DELETE) with the middleware.",
        "details": {
            "timeLimit": "35 minutes",
            "expectedOutput": "Working auth flow: login → get token → use token in Authorization header → access protected routes.\nUnprotected GET routes still work without token.\n401 returned for missing/invalid token.",
            "instructorTip": "Use the jsonwebtoken npm package.\njwt.sign({ userId: 1 }, 'secret', { expiresIn: '1h' }) — generates token.\njwt.verify(token, 'secret') — validates it.\nMiddleware: extract from 'Bearer <token>' in Authorization header.",
        },
        "points": 25,
        "order": 9,
    },
    {
        "card_id": "p1",
        "card_type": "power",
        "title": "API Code Review",
        "content": "Play this card: share your API code (from any action card) for group review. Others identify: security holes, missing error handling, incorrect status codes, and performance issues.",
        "details": {
            "usageRule": "Post your API code (GitHub link or paste). Others comment on: security, error handling, status codes, structure. You respond to each — fix or defend. Best review earns 15 bonus points.",
            "learningEffect": "Security vulnerabilities in APIs are found through code review — not by waiting for attacks. Building the habit of review early prevents expensive production incidents.",
        },
        "points": 0,
        "order": 10,
    },
]


class Command(BaseCommand):
    help = "Seed: Node.js & Express Fundamentals"

    def add_arguments(self, parser):
        parser.add_argument("--dry-run", action="store_true")

    def handle(self, *args, **options):
        from api.courses.publish_guard import allow_ungated_publish

        with allow_ungated_publish():  # staff-only seed: curated courses are created as published
            return self._handle_seed(*args, **options)

    def _handle_seed(self, *args, **options):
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
        self._apply_arabic(course)
        COURSE["category_slug"] = cat_slug
        self.stdout.write(
            self.style.SUCCESS(f"Created: {course.title} — {course.total_cards} cards")
        )

    def _apply_arabic(self, course):
        import json
        from pathlib import Path

        ar_file = Path(__file__).parent / "seed_c31_ar.json"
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
