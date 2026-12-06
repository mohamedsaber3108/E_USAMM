from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.utils import timezone
from api.courses.models import CourseCategory, Course, Card

User = get_user_model()
COURSE = {
    "title": "JavaScript Essentials",
    "slug": "javascript-essentials",
    "subtitle": "The Language Every Web Developer Must Master",
    "description": "JavaScript is the only programming language that runs natively in every browser. It powers interactive websites, web apps, and with Node.js, backends too. This course covers the core: variables, functions, arrays, objects, DOM manipulation, events, and async programming.",
    "category_slug": "web-development",
    "difficulty": "beginner",
    "pricing_type": "free",
    "price": "0.00",
    "duration_hours": 7,
    "age_group": "16+",
    "language": "en",
    "learning_outcomes": [
        "Understand JavaScript data types, variables, and scope",
        "Write functions, loops, and conditional logic",
        "Manipulate the DOM to build interactive pages",
        "Work with arrays and objects confidently",
        "Handle asynchronous code with callbacks, promises, and async/await",
    ],
    "status": "published",
    "is_featured": True,
}
CARDS = [
    {
        "card_id": "k1",
        "card_type": "knowledge",
        "title": "JavaScript — The Language of the Web",
        "content": "JavaScript is the only language browsers understand natively. HTML structures, CSS styles, and JavaScript makes it alive — responding to clicks, fetching data, animating elements.",
        "details": {
            "explanation": "JS runs in two environments:\nBrowser: DOM manipulation, events, fetch API, local storage\nNode.js: file system, HTTP servers, databases\n\nJS characteristics:\n- Dynamically typed: no type declarations needed\n- Single-threaded: one thing at a time, but async via event loop\n- Interpreted: runs line by line, no compilation step\n- Prototype-based: objects inherit from other objects\n\nVersions: ES6 (2015) modernized the language. async/await, arrow functions, destructuring, modules — all ES6+.",
            "example": "Every button click, form submission, modal popup, infinite scroll, and real-time update on every website you use is JavaScript. The language is inescapable in web development.",
            "whyItMatters": "JavaScript is the most used programming language in the world for 11 consecutive years (Stack Overflow survey). It is the entry point to web development, React, Node.js, TypeScript, and more.",
        },
        "points": 10,
        "order": 1,
        "is_preview": True,
    },
    {
        "card_id": "k2",
        "card_type": "knowledge",
        "title": "Functions, Scope, and Closures",
        "content": "Functions are JavaScript's building blocks. Understanding scope — where variables live — and closures — functions that remember their birth environment — unlocks advanced JS patterns.",
        "details": {
            "explanation": "Function declaration:\nfunction greet(name) { return `Hello, ${name}!` }\n\nArrow function (ES6):\nconst greet = (name) => `Hello, ${name}!`\n\nScope:\n- Global: accessible everywhere\n- Function: accessible only inside the function\n- Block (let/const): accessible only inside the block {}\n\nClosure: a function that retains access to its outer function's variables even after the outer function has finished.\n\nfunction counter() {\n  let count = 0\n  return () => ++count  // arrow function closes over count\n}\nconst increment = counter()\nincrement()  // 1\nincrement()  // 2\nincrement()  // 3",
            "example": "Closures power: module patterns, factory functions, memoization, React hooks (useState is a closure), and event handlers.",
            "whyItMatters": "Understanding closures separates beginners from intermediate JS developers. Every advanced pattern — from React hooks to async code — relies on them.",
        },
        "points": 10,
        "order": 2,
    },
    {
        "card_id": "k3",
        "card_type": "knowledge",
        "title": "DOM Manipulation — Make Pages Interactive",
        "content": "The DOM (Document Object Model) is JavaScript's interface to HTML. Manipulate it to change what users see and respond to what they do.",
        "details": {
            "explanation": "Select elements:\ndocument.getElementById('id')\ndocument.querySelector('.class')  // returns first match\ndocument.querySelectorAll('p')    // returns all\n\nModify elements:\nelement.textContent = 'New text'\nelement.innerHTML = '<strong>Bold</strong>'\nelement.style.color = 'red'\nelement.classList.add('active')\n\nCreate elements:\nconst div = document.createElement('div')\ndiv.textContent = 'New item'\ndocument.body.appendChild(div)\n\nHandle events:\nbutton.addEventListener('click', (e) => {\n  e.preventDefault()\n  console.log('clicked!')\n})",
            "example": "Todo list:\n1. Input + button in HTML\n2. addEventListener('click') on button\n3. Read input.value\n4. createElement('li') with that text\n5. appendChild to ul\n6. Clear input\n\nThat is the core of 90% of interactive web features.",
            "whyItMatters": "DOM manipulation is what makes a website feel like an application. Without it, every action requires a full page reload.",
        },
        "points": 10,
        "order": 3,
    },
    {
        "card_id": "a1",
        "card_type": "action",
        "title": "Build an Interactive Todo List",
        "content": "Build a todo list in plain HTML/CSS/JavaScript. Features: add a todo by typing and pressing Enter, display todos in a list, click a todo to mark it complete (strikethrough), delete button per todo.",
        "details": {
            "timeLimit": "30 minutes",
            "expectedOutput": "Working HTML file (no frameworks). Add/complete/delete all working. At least one use of addEventListener, createElement, and classList.",
            "instructorTip": "Start with the HTML: input + button + empty ul. Then JS: listen for button click, read input.value, create li, append to ul, clear input.\nFor strikethrough: toggle a 'completed' class with classList.toggle('completed') on click.",
        },
        "points": 20,
        "order": 4,
    },
    {
        "card_id": "q1",
        "card_type": "quiz",
        "title": "Scope Quiz",
        "content": "What will this code output?\nlet x = 'global'\nfunction test() { let x = 'local'; console.log(x) }\ntest()\nconsole.log(x)",
        "details": {
            "options": [
                "local, local",
                "global, global",
                "local, global",
                "local, undefined",
            ],
            "correctAnswer": 2,
            "explanation": "Inside test(), x refers to the local variable 'local'. Outside the function, x refers to the global variable 'global'. let is block/function scoped — the inner declaration does not affect the outer one.",
        },
        "points": 15,
        "order": 5,
    },
    {
        "card_id": "k4",
        "card_type": "knowledge",
        "title": "Async JavaScript — Promises and Async/Await",
        "content": "JavaScript is single-threaded but non-blocking. Promises and async/await let you write asynchronous code (fetching data, timers) without blocking the entire page.",
        "details": {
            "explanation": "The problem: fetch('/api/users') takes 200ms. If JS waited, the page would freeze.\nThe solution: async operations return a promise — a placeholder for a future value.\n\nPromise:\nfetch('/api/users')\n  .then(res => res.json())\n  .then(data => console.log(data))\n  .catch(err => console.error(err))\n\nAsync/await (cleaner syntax):\nasync function getUsers() {\n  try {\n    const res = await fetch('/api/users')\n    const data = await res.json()\n    console.log(data)\n  } catch (err) {\n    console.error(err)\n  }\n}",
            "example": "Fetching a GitHub user:\nasync function getUser(username) {\n  const res = await fetch(`https://api.github.com/users/${username}`)\n  const user = await res.json()\n  document.getElementById('name').textContent = user.name\n}\ngetUser('torvalds')",
            "whyItMatters": "All modern web development is async: API calls, database queries, file reads, timers. Without async/await, all of it becomes callback hell.",
        },
        "points": 10,
        "order": 6,
    },
    {
        "card_id": "q2",
        "card_type": "quiz",
        "title": "Async Quiz",
        "content": "What does the 'await' keyword do inside an async function?",
        "details": {
            "options": [
                "Stops the entire program until the promise resolves",
                "Pauses only the current async function until the promise resolves, letting other code run",
                "Converts a promise to a callback",
                "Makes the function run synchronously",
            ],
            "correctAnswer": 1,
            "explanation": "await pauses execution of the async function — not the entire program. Other JavaScript continues running. When the promise resolves, the async function resumes. This is what makes JS non-blocking: async operations yield control while waiting.",
        },
        "points": 15,
        "order": 7,
    },
    {
        "card_id": "d1",
        "card_type": "discussion",
        "title": "JavaScript: Love It or Hate It?",
        "content": "JavaScript is famously quirky — null == undefined is true, typeof null is 'object', and NaN !== NaN. Share the most confusing JavaScript behavior you have encountered. How did you figure it out?",
        "details": {
            "discussionGoal": "JavaScript's quirks are a rite of passage. Sharing them bonds the community and helps beginners know that confusion is universal — not a sign of inadequacy.",
            "followUp": "What is the JavaScript concept you understand least well right now? Describe it in your own words — including what you do not understand. Others will explain it in a different way than any tutorial you have read.",
        },
        "points": 15,
        "order": 8,
    },
    {
        "card_id": "a2",
        "card_type": "action",
        "title": "Fetch and Display API Data",
        "content": "Use JavaScript's fetch() to call the public JSONPlaceholder API (jsonplaceholder.typicode.com). Fetch the list of posts, display the first 10 titles as a list on a page. Add a loading state and error handling.",
        "details": {
            "timeLimit": "25 minutes",
            "expectedOutput": "Working HTML/JS page.\nFetches https://jsonplaceholder.typicode.com/posts.\nShows 'Loading...' while fetching.\nDisplays first 10 post titles as li elements.\nShows error message if fetch fails.",
            "instructorTip": "Show loading: element.textContent = 'Loading...'\nThen fetch: const res = await fetch(url)\nThen render: posts.slice(0, 10).forEach(p => { const li = document.createElement('li'); li.textContent = p.title; ul.appendChild(li) })",
        },
        "points": 25,
        "order": 9,
    },
    {
        "card_id": "p1",
        "card_type": "power",
        "title": "JS Quiz Blitz",
        "content": "Play this card for a rapid-fire JS challenge: another learner posts 5 code snippets. You predict the output of each without running them. Score 1 point per correct answer.",
        "details": {
            "usageRule": "Another learner posts 5 JS snippets (typeof, scope, closure, async, prototype). You post your predicted output for each. Run the snippets to verify. Score: 5/5 = JS black belt. 3/5 = solid fundamentals. 1/5 = re-read the cards.",
            "learningEffect": "Predicting output without running code builds mental simulation — the most valuable skill for debugging. It trains you to read code the way the JS engine does.",
        },
        "points": 0,
        "order": 10,
    },
]


class Command(BaseCommand):
    help = "Seed: JavaScript Essentials"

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

        ar_file = Path(__file__).parent / "seed_c37_ar.json"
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
