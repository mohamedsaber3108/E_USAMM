"""
Management command: seed_courses_batch8
Adds 1 new course:
  1. React.js for Beginners  (Technology > Web Development)

Usage:
    python manage.py seed_courses_batch8
    python manage.py seed_courses_batch8 --dry-run
"""

from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.utils import timezone
from api.courses.models import CourseCategory, Course, Card

User = get_user_model()

COURSE = {
    "title": "React.js for Beginners",
    "slug": "react-js-for-beginners",
    "subtitle": "Build Modern Web UIs from Scratch",
    "description": (
        "React is the most in-demand frontend library in the world — "
        "used by Facebook, Airbnb, Netflix, and thousands of startups. "
        "This course takes you from zero to building real interactive UIs. "
        "You'll understand components, state, props, hooks, and how React "
        "actually thinks — so you can build anything, not just copy tutorials."
    ),
    "category_slug": "web-development",
    "difficulty": "intermediate",
    "pricing_type": "one_time",
    "price": "59.00",
    "duration_hours": 10,
    "age_group": "18+",
    "language": "en",
    "learning_outcomes": [
        "Understand the React mental model: components, props, and state",
        "Build and compose reusable UI components",
        "Manage state with useState and useEffect hooks",
        "Fetch and display data from a REST API",
        "Build a complete mini-app from scratch",
    ],
    "status": "published",
    "is_featured": True,
}

CARDS = [
    {
        "card_id": "k1",
        "card_type": "knowledge",
        "title": "Why React? The Problem It Solves",
        "content": "Before React, building dynamic UIs meant manually updating the DOM — tedious, error-prone, and impossible to scale. React introduced a better mental model: describe what the UI should look like, React handles the updates.",
        "details": {
            "explanation": (
                "The old way (jQuery/vanilla JS):\n"
                "1. User clicks a button\n"
                "2. You manually find the DOM element\n"
                "3. You manually update it\n"
                "4. You manually sync other elements that depend on it\n"
                "At scale: spaghetti code that nobody can maintain.\n\n"
                "The React way:\n"
                "1. Define state (the data)\n"
                "2. Describe the UI as a function of that state\n"
                "3. When state changes, React re-renders automatically\n"
                "You just manage data — React handles the DOM."
            ),
            "example": (
                "A like button counter in vanilla JS: "
                "find element, read current value, increment, update innerHTML, "
                "update aria-label, update button style...\n\n"
                "In React:\n"
                "const [likes, setLikes] = useState(0)\n"
                "return <button onClick={() => setLikes(likes + 1)}>{likes} Likes</button>\n\n"
                "Same result. One-tenth the code. Zero DOM manipulation."
            ),
            "whyItMatters": (
                "React developers earn an average of $120k+ in the US. "
                "It's the #1 requested frontend skill on job boards globally. "
                "Once you understand React's model, learning Vue, Angular, or any "
                "other framework takes days — not months."
            ),
        },
        "points": 10,
        "order": 1,
        "is_preview": True,
    },
    {
        "card_id": "k2",
        "card_type": "knowledge",
        "title": "Components — The Building Blocks",
        "content": "A React component is a reusable piece of UI. Everything in React is a component — from a button to an entire page. Think in components, build anything.",
        "details": {
            "explanation": (
                "A component is a JavaScript function that returns JSX (HTML-like syntax).\n\n"
                "function Greeting({ name }) {\n"
                "  return <h1>Hello, {name}!</h1>\n"
                "}\n\n"
                "Use it like an HTML tag: <Greeting name='Mahmoud' />\n\n"
                "Rules:\n"
                "• Component names start with uppercase (Greeting, not greeting)\n"
                "• One root element per return (wrap in <div> or <>...)</> if needed)\n"
                "• Props flow DOWN (parent to child), never up"
            ),
            "example": (
                "A product card on an e-commerce site:\n\n"
                "function ProductCard({ title, price, image }) {\n"
                "  return (\n"
                "    <div className='card'>\n"
                "      <img src={image} alt={title} />\n"
                "      <h2>{title}</h2>\n"
                "      <p>${price}</p>\n"
                "    </div>\n"
                "  )\n"
                "}\n\n"
                "Now render 100 products: products.map(p => <ProductCard key={p.id} {...p} />)"
            ),
            "whyItMatters": (
                "Composability is React's superpower. "
                "Build 20 small, focused components and combine them into any UI. "
                "Change one component — every place it's used updates instantly."
            ),
        },
        "points": 10,
        "order": 2,
    },
    {
        "card_id": "k3",
        "card_type": "knowledge",
        "title": "State & useState — Making UIs Dynamic",
        "content": "State is data that changes over time. When state changes, React re-renders the component. useState is the hook that gives a component its own memory.",
        "details": {
            "explanation": (
                "import { useState } from 'react'\n\n"
                "function Counter() {\n"
                "  const [count, setCount] = useState(0)  // [value, setter]\n\n"
                "  return (\n"
                "    <div>\n"
                "      <p>Count: {count}</p>\n"
                "      <button onClick={() => setCount(count + 1)}>+</button>\n"
                "    </div>\n"
                "  )\n"
                "}\n\n"
                "Rules:\n"
                "• Never mutate state directly (no count++)\n"
                "• Always use the setter function (setCount)\n"
                "• State updates trigger a re-render"
            ),
            "example": (
                "A shopping cart badge:\n"
                "const [cartItems, setCartItems] = useState([])\n\n"
                "When user clicks 'Add to Cart':\n"
                "setCartItems([...cartItems, newItem])\n\n"
                "The cart badge updates instantly — no DOM manipulation, no manual sync."
            ),
            "whyItMatters": (
                "State is what separates a static page from an interactive app. "
                "Master useState and you can build: forms, counters, toggles, "
                "shopping carts, filters, modals — any interactive UI element."
            ),
        },
        "points": 10,
        "order": 3,
    },
    {
        "card_id": "a1",
        "card_type": "action",
        "title": "Build a Toggle Component",
        "content": "Build a React component called <DarkModeToggle /> that switches between light and dark mode. When clicked, it changes the background color and button label.",
        "details": {
            "timeLimit": "20 minutes",
            "expectedOutput": (
                "A working component using useState. "
                "State: isDark (boolean). "
                "On click: toggle isDark. "
                "UI: button shows 'Switch to Dark' or 'Switch to Light' based on state. "
                "Background color changes when toggled."
            ),
            "instructorTip": (
                "Start with the state: const [isDark, setIsDark] = useState(false)\n"
                "Then the toggle: () => setIsDark(!isDark)\n"
                "Then the conditional style: style={{ backgroundColor: isDark ? '#1a1a1a' : '#ffffff' }}\n"
                "Then the label: {isDark ? 'Switch to Light' : 'Switch to Dark'}\n"
                "Build it in steps — don't try to write it all at once."
            ),
        },
        "points": 20,
        "order": 4,
    },
    {
        "card_id": "q1",
        "card_type": "quiz",
        "title": "Props vs State",
        "content": "Which statement about props and state in React is TRUE?",
        "details": {
            "options": [
                "State is passed from parent to child; props are managed inside the component",
                "Props are passed from parent to child; state is managed inside the component",
                "Both props and state can be modified directly inside the component",
                "State and props are the same thing with different names",
            ],
            "correctAnswer": 1,
            "explanation": (
                "Props flow DOWN from parent to child — the child cannot modify them. "
                "State lives INSIDE the component and is managed by it. "
                "This one-way data flow is core to React's design. "
                "It makes apps predictable: you always know where data comes from."
            ),
        },
        "points": 15,
        "order": 5,
    },
    {
        "card_id": "k4",
        "card_type": "knowledge",
        "title": "useEffect — Syncing with the Outside World",
        "content": "useEffect lets you run code after a render — for fetching data, subscriptions, timers, or anything that reaches outside React's world.",
        "details": {
            "explanation": (
                "import { useState, useEffect } from 'react'\n\n"
                "function UserProfile({ userId }) {\n"
                "  const [user, setUser] = useState(null)\n\n"
                "  useEffect(() => {\n"
                "    fetch(`/api/users/${userId}`)\n"
                "      .then(res => res.json())\n"
                "      .then(data => setUser(data))\n"
                "  }, [userId])  // dependency array: re-run when userId changes\n\n"
                "  if (!user) return <p>Loading...</p>\n"
                "  return <h1>{user.name}</h1>\n"
                "}\n\n"
                "The dependency array controls WHEN the effect runs:\n"
                "• [] — run once on mount\n"
                "• [userId] — run when userId changes\n"
                "• no array — run after every render (usually wrong)"
            ),
            "example": (
                "Common useEffect use cases:\n"
                "• Fetch data from an API on page load\n"
                "• Set a page title: document.title = 'My App'\n"
                "• Start/stop a timer\n"
                "• Subscribe to a websocket\n"
                "• Sync with localStorage"
            ),
            "whyItMatters": (
                "Without useEffect, React components are isolated bubbles. "
                "useEffect is the bridge between your UI and the rest of the world: "
                "APIs, databases, browser APIs, and external services."
            ),
        },
        "points": 10,
        "order": 6,
    },
    {
        "card_id": "q2",
        "card_type": "quiz",
        "title": "useEffect Dependency Array",
        "content": "You want to fetch user data ONLY when the component first mounts — never again. What dependency array should you use?",
        "details": {
            "options": [
                "No dependency array at all",
                "[userId]",
                "[]  (empty array)",
                "[user]",
            ],
            "correctAnswer": 2,
            "explanation": (
                "An empty array [] means 'run this effect once — on mount only.' "
                "No dependencies = nothing to watch = never re-run. "
                "Omitting the array entirely runs the effect after every render (performance nightmare). "
                "[userId] would re-fetch every time userId prop changes."
            ),
        },
        "points": 15,
        "order": 7,
    },
    {
        "card_id": "d1",
        "card_type": "discussion",
        "title": "Your React 'Click' Moment",
        "content": "Many developers struggle with React until something suddenly clicks. What concept was hardest for you to grasp? What finally made it make sense?",
        "details": {
            "discussionGoal": (
                "React has a steep conceptual curve — not a syntax curve. "
                "The component model, one-way data flow, and declarative rendering "
                "are genuinely different from how most people learned to code. "
                "Sharing your struggle helps others who are currently stuck."
            ),
            "followUp": (
                "If you're new to React: what is the one concept from this course "
                "that still feels fuzzy? Describe it in plain English — "
                "sometimes explaining your confusion is how you resolve it."
            ),
        },
        "points": 15,
        "order": 8,
    },
    {
        "card_id": "a2",
        "card_type": "action",
        "title": "Mini App: GitHub Profile Viewer",
        "content": "Build a React app that takes a GitHub username as input, fetches the user's profile from the GitHub API, and displays their avatar, name, bio, and public repo count.",
        "details": {
            "timeLimit": "40 minutes",
            "expectedOutput": (
                "A working React app with:\n"
                "• A text input for the username\n"
                "• A search button\n"
                "• useEffect (or fetch on click) to hit https://api.github.com/users/{username}\n"
                "• Displays: avatar, name, bio, public_repos\n"
                "• Loading state while fetching\n"
                "• Error message for invalid usernames"
            ),
            "instructorTip": (
                "Break it into steps:\n"
                "1. Input + state for username\n"
                "2. Fetch function that hits the API\n"
                "3. State for user data, loading, error\n"
                "4. Conditional render: loading → error → data\n\n"
                "The GitHub API is free and requires no auth for basic profile data. "
                "Test with: https://api.github.com/users/torvalds"
            ),
        },
        "points": 25,
        "order": 9,
    },
    {
        "card_id": "p1",
        "card_type": "power",
        "title": "Code Review Swap",
        "content": "Play this card to get your code reviewed. Share your component code in the discussion. Another learner will review it and suggest one improvement. Then you review theirs.",
        "details": {
            "usageRule": (
                "Post a component you wrote (from any action card). "
                "Ask for one specific type of feedback: structure, naming, performance, or readability. "
                "The next person to reply gives that feedback AND posts their own component for review."
            ),
            "learningEffect": (
                "Code review is how professional developers improve fastest. "
                "Reading other people's code exposes you to patterns you'd never discover alone. "
                "Reviewing their code forces you to articulate why something is better or worse — "
                "which deepens your own understanding."
            ),
        },
        "points": 0,
        "order": 10,
    },
]


class Command(BaseCommand):
    help = "Seed 1 new course: React.js for Beginners"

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

        ar_file = Path(__file__).parent / "seed_courses_batch8_ar.json"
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
