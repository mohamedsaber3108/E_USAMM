"""
Management command: seed_courses_batch16
Adds 1 new course:
  1. TypeScript Fundamentals  (Technology > Web Development)
"""

from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.utils import timezone
from api.courses.models import CourseCategory, Course, Card

User = get_user_model()

COURSE = {
    "title": "TypeScript Fundamentals",
    "slug": "typescript-fundamentals",
    "subtitle": "Write JavaScript That Catches Bugs Before They Happen",
    "description": (
        "TypeScript is JavaScript with superpowers. "
        "It adds static typing to JS — catching entire classes of bugs at compile time "
        "instead of at 2am in production. "
        "Used by Google, Airbnb, Slack, and Microsoft, "
        "it's the standard for any serious JavaScript project. "
        "This course takes you from JS developer to TypeScript developer — "
        "types, interfaces, generics, and the patterns that make large codebases maintainable."
    ),
    "category_slug": "web-development",
    "difficulty": "intermediate",
    "pricing_type": "one_time",
    "price": "54.00",
    "duration_hours": 8,
    "age_group": "18+",
    "language": "en",
    "learning_outcomes": [
        "Understand why TypeScript exists and what problems it solves",
        "Annotate variables, functions, and objects with types",
        "Design reusable code with interfaces and type aliases",
        "Use generics to write flexible, type-safe functions",
        "Configure TypeScript in a real project and migrate JS to TS",
    ],
    "status": "published",
    "is_featured": True,
}

CARDS = [
    {
        "card_id": "k1",
        "card_type": "knowledge",
        "title": "Why TypeScript? The $1B Bug Argument",
        "content": "JavaScript's dynamic typing is its biggest strength and biggest weakness. TypeScript adds a layer of safety that catches entire categories of bugs before your code ever runs.",
        "details": {
            "explanation": (
                "The core problem with JavaScript:\n\n"
                "function getUser(id) {\n"
                "  return users.find(u => u.id === id)\n"
                "}\n\n"
                "const user = getUser(42)\n"
                "console.log(user.name.toUpperCase())  // 💥 TypeError if user is undefined\n\n"
                "TypeScript catches this at compile time:\n"
                "const user = getUser(42)  // type: User | undefined\n"
                "console.log(user.name.toUpperCase())  "
                "// ❌ Error: user might be undefined\n"
                "console.log(user?.name.toUpperCase())  // ✅ Safe"
            ),
            "example": (
                "Airbnb reported that 38% of their bugs could have been prevented by TypeScript. "
                "Microsoft rebuilt VS Code in TypeScript — 1.5M lines of type-safe code. "
                "The Angular framework rewrote itself in TypeScript in 2016.\n\n"
                "The pattern: every major JS project eventually adopts TypeScript "
                "because the cost of runtime bugs at scale exceeds the cost of adding types."
            ),
            "whyItMatters": (
                "TypeScript is the #1 most loved language in Stack Overflow's survey "
                "for 5 consecutive years. "
                "It's required knowledge for NestJS, Angular, and modern React with strict mode. "
                "If you write JavaScript professionally, TypeScript is inevitable."
            ),
        },
        "points": 10,
        "order": 1,
        "is_preview": True,
    },
    {
        "card_id": "k2",
        "card_type": "knowledge",
        "title": "Basic Types & Type Annotations",
        "content": "TypeScript's type system starts simple: annotate variables and function parameters with their expected types, and the compiler catches mismatches instantly.",
        "details": {
            "explanation": (
                "Primitive types:\n"
                "let name: string = 'Mahmoud'\n"
                "let age: number = 25\n"
                "let isActive: boolean = true\n\n"
                "Arrays:\n"
                "let scores: number[] = [88, 92, 71]\n"
                "let tags: string[] = ['react', 'typescript']\n\n"
                "Functions:\n"
                "function greet(name: string): string {\n"
                "  return `Hello, ${name}!`\n"
                "}\n\n"
                "Optional parameters:\n"
                "function log(message: string, level?: string): void {\n"
                "  console.log(`[${level ?? 'INFO'}] ${message}`)\n"
                "}\n\n"
                "Special types:\n"
                "• any — disables type checking (avoid)\n"
                "• unknown — like any but safe\n"
                "• void — function returns nothing\n"
                "• never — function never returns (throws or infinite loop)"
            ),
            "example": (
                "// JavaScript (no safety)\n"
                "function add(a, b) { return a + b }\n"
                "add(5, '10')  // Returns '510' — silent bug\n\n"
                "// TypeScript (compile-time safety)\n"
                "function add(a: number, b: number): number { return a + b }\n"
                "add(5, '10')  // ❌ Error: Argument of type 'string' not assignable to 'number'"
            ),
            "whyItMatters": (
                "Type annotations are documentation that the compiler enforces. "
                "A function signature like calculateTax(price: number, rate: number): number "
                "tells you exactly what it expects and returns — "
                "without reading the implementation."
            ),
        },
        "points": 10,
        "order": 2,
    },
    {
        "card_id": "k3",
        "card_type": "knowledge",
        "title": "Interfaces & Type Aliases — Defining Shapes",
        "content": "Interfaces and type aliases let you define the shape of objects — the contract that every object of that type must satisfy.",
        "details": {
            "explanation": (
                "Interface:\n"
                "interface User {\n"
                "  id: number\n"
                "  email: string\n"
                "  firstName: string\n"
                "  lastName: string\n"
                "  role?: 'admin' | 'student' | 'instructor'  // optional + union\n"
                "}\n\n"
                "Type alias (more flexible):\n"
                "type ApiResponse<T> = {\n"
                "  data: T\n"
                "  status: number\n"
                "  message: string\n"
                "}\n\n"
                "When to use which:\n"
                "• Interface: for object shapes, especially when extending/implementing\n"
                "• Type alias: for unions, intersections, primitives, or complex types"
            ),
            "example": (
                "interface Course {\n"
                "  id: number\n"
                "  title: string\n"
                "  cards: Card[]\n"
                "  instructor: User\n"
                "  status: 'draft' | 'published' | 'archived'\n"
                "}\n\n"
                "function publishCourse(course: Course): Course {\n"
                "  return { ...course, status: 'published' }\n"
                "}\n\n"
                "Now if you try to pass an object missing 'instructor', "
                "TypeScript tells you before you even run the code."
            ),
            "whyItMatters": (
                "Interfaces are how TypeScript enforces contracts between parts of your system. "
                "In a NestJS or Angular codebase, every DTO, entity, and service "
                "uses interfaces or classes with types. "
                "They're the backbone of any large, maintainable TypeScript project."
            ),
        },
        "points": 10,
        "order": 3,
    },
    {
        "card_id": "a1",
        "card_type": "action",
        "title": "Type a Real-World Object",
        "content": "Model an e-commerce system in TypeScript. Define interfaces for: Product, CartItem, Order, and User. Each interface must have at least 4 properties with appropriate types. Use union types where appropriate.",
        "details": {
            "timeLimit": "20 minutes",
            "expectedOutput": (
                "4 TypeScript interfaces with meaningful property names and types.\n"
                "At least one optional property per interface.\n"
                "At least one union type (e.g., status: 'pending' | 'shipped' | 'delivered').\n"
                "A function signature that takes one of these interfaces as a parameter."
            ),
            "instructorTip": (
                "Think about what data each object actually needs:\n"
                "Product: id, name, price, category, inStock\n"
                "CartItem: product, quantity, subtotal\n"
                "Order: id, items, total, status, createdAt\n"
                "User: id, email, firstName, lastName, role\n\n"
                "Use TypeScript Playground (typescriptlang.org/play) to test your code instantly."
            ),
        },
        "points": 20,
        "order": 4,
    },
    {
        "card_id": "q1",
        "card_type": "quiz",
        "title": "Type Annotation Quiz",
        "content": "A function receives a user's age and returns whether they are an adult. What is the correct TypeScript signature?",
        "details": {
            "options": [
                "function isAdult(age): bool { return age >= 18 }",
                "function isAdult(age: number): boolean { return age >= 18 }",
                "function isAdult(age: int): boolean { return age >= 18 }",
                "function isAdult(age: Number): Boolean { return age >= 18 }",
            ],
            "correctAnswer": 1,
            "explanation": (
                "TypeScript uses lowercase 'number' and 'boolean' for primitives. "
                "'int' doesn't exist in TypeScript (use 'number'). "
                "Uppercase 'Number' and 'Boolean' refer to wrapper objects — "
                "never use these for primitives. "
                "'bool' is not a TypeScript type."
            ),
        },
        "points": 15,
        "order": 5,
    },
    {
        "card_id": "k4",
        "card_type": "knowledge",
        "title": "Generics — Write Once, Use Anywhere",
        "content": "Generics let you write functions and interfaces that work with any type — while still being fully type-safe. They're the key to reusable, flexible TypeScript code.",
        "details": {
            "explanation": (
                "Without generics — you lose type safety:\n"
                "function first(arr: any[]): any { return arr[0] }\n"
                "const x = first([1, 2, 3])  // x is 'any' — no type info\n\n"
                "With generics — type-safe AND flexible:\n"
                "function first<T>(arr: T[]): T { return arr[0] }\n"
                "const x = first([1, 2, 3])  // x is 'number' ✅\n"
                "const y = first(['a', 'b'])  // y is 'string' ✅\n\n"
                "Generic interfaces:\n"
                "interface ApiResponse<T> {\n"
                "  data: T\n"
                "  error: string | null\n"
                "  loading: boolean\n"
                "}\n\n"
                "const userResponse: ApiResponse<User> = ...\n"
                "const courseResponse: ApiResponse<Course[]> = ..."
            ),
            "example": (
                "Real use case — a typed API wrapper:\n\n"
                "async function fetchApi<T>(url: string): Promise<ApiResponse<T>> {\n"
                "  const res = await fetch(url)\n"
                "  const data: T = await res.json()\n"
                "  return { data, error: null, loading: false }\n"
                "}\n\n"
                "// Usage:\n"
                "const { data } = await fetchApi<User[]>('/api/users')\n"
                "// data is User[] — fully typed, no casting needed"
            ),
            "whyItMatters": (
                "Generics are used throughout every major TypeScript framework. "
                "React's useState<T>, NestJS's Repository<T>, Angular's Observable<T> — "
                "all generics. Understanding them unlocks the full power of "
                "any TypeScript ecosystem."
            ),
        },
        "points": 10,
        "order": 6,
    },
    {
        "card_id": "q2",
        "card_type": "quiz",
        "title": "Interface vs Type Alias",
        "content": "You need to define a type that is EITHER a string OR a number. Which TypeScript construct is most appropriate?",
        "details": {
            "options": [
                "interface StringOrNumber { value: string | number }",
                "type StringOrNumber = string | number",
                "enum StringOrNumber { string, number }",
                "class StringOrNumber extends string | number {}",
            ],
            "correctAnswer": 1,
            "explanation": (
                "Type aliases handle union types directly: "
                "type StringOrNumber = string | number\n\n"
                "Interfaces can't directly represent union types — "
                "they define object shapes, not primitive unions. "
                "Enums are for fixed sets of named constants. "
                "Classes can't extend primitive types."
            ),
        },
        "points": 15,
        "order": 7,
    },
    {
        "card_id": "d1",
        "card_type": "discussion",
        "title": "Your Worst Runtime Bug",
        "content": "Describe a JavaScript bug that took you a long time to find — a TypeError, undefined is not a function, or a silent wrong-type issue. How long did it take to debug? Could TypeScript have caught it instantly?",
        "details": {
            "discussionGoal": (
                "TypeScript's value is abstract until you've been burned by the bugs it prevents. "
                "Sharing real debugging horror stories makes the case for typed languages "
                "more powerfully than any benchmark."
            ),
            "followUp": (
                "If you haven't used TypeScript yet: "
                "what's the first project you'd convert to TypeScript? "
                "What's holding you back? "
                "What type annotation would you add first?"
            ),
        },
        "points": 15,
        "order": 8,
    },
    {
        "card_id": "a2",
        "card_type": "action",
        "title": "Build a Typed API Response Handler",
        "content": "Write a TypeScript function called handleResponse<T> that accepts an API response object, checks for errors, and returns the typed data. Include: a generic ApiResponse<T> interface, error handling, and a typed example usage with a User interface.",
        "details": {
            "timeLimit": "30 minutes",
            "expectedOutput": (
                "Working TypeScript code with:\n"
                "• ApiResponse<T> generic interface\n"
                "• User interface (4+ properties)\n"
                "• handleResponse<T> generic function\n"
                "• Example: handleResponse<User>(mockResponse)\n"
                "• TypeScript Playground link or .ts file\n\n"
                "Bonus: add a loading state and a custom error type."
            ),
            "instructorTip": (
                "Start with the interfaces:\n"
                "interface ApiResponse<T> { data: T | null; error: string | null; status: number }\n\n"
                "Then the function:\n"
                "function handleResponse<T>(response: ApiResponse<T>): T {\n"
                "  if (response.error) throw new Error(response.error)\n"
                "  if (!response.data) throw new Error('No data')\n"
                "  return response.data\n"
                "}\n\n"
                "This pattern is used in every production React/NestJS app."
            ),
        },
        "points": 25,
        "order": 9,
    },
    {
        "card_id": "p1",
        "card_type": "power",
        "title": "Type Challenge ⚡",
        "content": "Play this card to enter the type arena: post a JavaScript function with no types. Another learner fully annotates it in TypeScript — types, return type, interfaces, generics where needed. Then swap.",
        "details": {
            "usageRule": (
                "Post a JS function (5-15 lines) in the discussion with 'Type this:' as the title. "
                "The first responder fully annotates it in TypeScript. "
                "You review their types and give feedback: "
                "too strict, too loose, or just right? Why?"
            ),
            "learningEffect": (
                "Typing someone else's code forces you to think about edge cases "
                "they may not have considered. "
                "What happens if this argument is null? What does this function really return? "
                "These questions make you a better developer — in any language."
            ),
        },
        "points": 0,
        "order": 10,
    },
]


class Command(BaseCommand):
    help = "Seed 1 new course: TypeScript Fundamentals"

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

        ar_file = Path(__file__).parent / "seed_courses_batch16_ar.json"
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
