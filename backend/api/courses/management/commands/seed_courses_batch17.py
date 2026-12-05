"""
Management command: seed_courses_batch17
Adds 1 new course:
  1. Docker for Developers  (Technology > Web Development)
"""

from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.utils import timezone
from api.courses.models import CourseCategory, Course, Card

User = get_user_model()

COURSE = {
    "title": "Docker for Developers",
    "slug": "docker-for-developers",
    "subtitle": "Run Anything, Anywhere, Without 'It Works on My Machine'",
    "description": (
        "Docker eliminates the most frustrating problem in software development: "
        "environment inconsistency. "
        "With Docker, your app runs the same on your laptop, your teammate's machine, "
        "and production — every single time. "
        "This course teaches you containers, images, Dockerfiles, docker-compose, "
        "and how to containerize a real full-stack application."
    ),
    "category_slug": "web-development",
    "difficulty": "intermediate",
    "pricing_type": "one_time",
    "price": "59.00",
    "duration_hours": 8,
    "age_group": "18+",
    "language": "en",
    "learning_outcomes": [
        "Understand containers vs virtual machines and why Docker won",
        "Write a Dockerfile that builds a production-ready image",
        "Use docker-compose to run multi-service applications locally",
        "Mount volumes, manage networks, and handle environment variables",
        "Containerize a real full-stack app (API + database + frontend)",
    ],
    "status": "published",
    "is_featured": False,
}

CARDS = [
    {
        "card_id": "k1",
        "card_type": "knowledge",
        "title": "Containers vs VMs — Why Docker Won",
        "content": "'It works on my machine' is the most expensive sentence in software. Docker containers package your app and its entire environment — so it works everywhere, every time.",
        "details": {
            "explanation": (
                "Virtual Machine: emulates a full computer — OS, hardware, drivers. "
                "Heavy (GBs), slow to start (minutes), expensive to run.\n\n"
                "Container: packages only the app and its dependencies — "
                "shares the host OS kernel. "
                "Lightweight (MBs), instant to start (seconds), cheap to run.\n\n"
                "What Docker packages in a container:\n"
                "• Your application code\n"
                "• Runtime (Node 18, Python 3.12, etc.)\n"
                "• System libraries your app needs\n"
                "• Environment variables and config\n\n"
                "What it shares with the host:\n"
                "• The OS kernel (Linux)\n"
                "• Hardware resources"
            ),
            "example": (
                "Without Docker:\n"
                "Dev has Node 16 → app works.\n"
                "Staging has Node 18 → app crashes with a breaking change.\n"
                "Production has Node 14 → different crash.\n"
                "3 environments, 3 behaviors, 3 nights of debugging.\n\n"
                "With Docker:\n"
                "The container specifies: FROM node:18-alpine\n"
                "Every environment runs the exact same Node 18. "
                "Same behavior everywhere. Guaranteed."
            ),
            "whyItMatters": (
                "Docker is used by 57% of professional developers (Stack Overflow 2023). "
                "Every major cloud platform (AWS, GCP, Azure) runs containers. "
                "Kubernetes — the container orchestration system — "
                "is built entirely around Docker containers. "
                "Containerization is the foundation of modern cloud infrastructure."
            ),
        },
        "points": 10,
        "order": 1,
        "is_preview": True,
    },
    {
        "card_id": "k2",
        "card_type": "knowledge",
        "title": "Images vs Containers — The Blueprint & The Instance",
        "content": "A Docker image is the blueprint. A container is the running instance. One image can spawn hundreds of containers — like a class and its objects in OOP.",
        "details": {
            "explanation": (
                "Image: read-only template. Built from a Dockerfile. Stored in a registry.\n"
                "Container: a running instance of an image. Has its own filesystem, network, processes.\n\n"
                "Key commands:\n\n"
                "# Pull an image from Docker Hub\n"
                "docker pull nginx\n\n"
                "# Run a container from an image\n"
                "docker run -p 8080:80 nginx\n\n"
                "# List running containers\n"
                "docker ps\n\n"
                "# Stop a container\n"
                "docker stop <container-id>\n\n"
                "# List images\n"
                "docker images\n\n"
                "# Remove a container\n"
                "docker rm <container-id>"
            ),
            "example": (
                "docker run -p 5432:5432 -e POSTGRES_PASSWORD=secret postgres\n\n"
                "This one command:\n"
                "• Downloads the official PostgreSQL image\n"
                "• Creates and starts a container\n"
                "• Maps port 5432 on your machine to 5432 in the container\n"
                "• Sets the DB password via environment variable\n\n"
                "No installation. No config files. No version conflicts. "
                "A full PostgreSQL server in 10 seconds."
            ),
            "whyItMatters": (
                "The image/container model means your entire dev environment "
                "can be described in a single file. "
                "New team member? Run docker-compose up. "
                "Full stack app running in 60 seconds — databases, caches, and all."
            ),
        },
        "points": 10,
        "order": 2,
    },
    {
        "card_id": "k3",
        "card_type": "knowledge",
        "title": "Writing a Dockerfile",
        "content": "A Dockerfile is a recipe for building your custom image. It defines the base image, copies your code, installs dependencies, and specifies how to run your app.",
        "details": {
            "explanation": (
                "# Node.js API Dockerfile\n"
                "FROM node:18-alpine          # base image (small Alpine Linux)\n\n"
                "WORKDIR /app                 # set working directory\n\n"
                "COPY package*.json ./        # copy dependency files first\n"
                "RUN npm ci                   # install dependencies\n\n"
                "COPY . .                     # copy source code\n\n"
                "EXPOSE 3000                  # document the port\n\n"
                "CMD ['node', 'dist/main.js'] # start command\n\n"
                "Build it: docker build -t my-api .\n"
                "Run it:   docker run -p 3000:3000 my-api"
            ),
            "example": (
                "Dockerfile optimization — order matters:\n\n"
                "Docker caches each layer. "
                "If you COPY . . first, every code change invalidates ALL cached layers "
                "(including npm install — slow!).\n\n"
                "Correct order:\n"
                "1. COPY package.json  (changes rarely → cached)\n"
                "2. RUN npm install    (uses cache if package.json unchanged)\n"
                "3. COPY . .          (changes often → only rebuilds from here)\n\n"
                "This turns a 3-minute build into a 10-second rebuild."
            ),
            "whyItMatters": (
                "A well-written Dockerfile is the difference between "
                "a 3-minute CI/CD pipeline and a 15-minute one. "
                "At 50 deployments per day, that's 10+ hours saved daily. "
                "Layer caching is one of the most impactful optimizations in DevOps."
            ),
        },
        "points": 10,
        "order": 3,
    },
    {
        "card_id": "a1",
        "card_type": "action",
        "title": "Dockerize a Simple App",
        "content": "Create a simple Node.js or Python HTTP server (or use any existing project). Write a Dockerfile for it. Build the image. Run a container. Verify it responds on localhost.",
        "details": {
            "timeLimit": "30 minutes",
            "expectedOutput": (
                "A Dockerfile in your project root.\n"
                "Successful output of: docker build -t my-app .\n"
                "Successful output of: docker run -p 3000:3000 my-app\n"
                "curl localhost:3000 (or browser) returns a response.\n\n"
                "Bonus: add a .dockerignore file excluding node_modules and .env"
            ),
            "instructorTip": (
                "Minimal Node.js server to test with:\n"
                "const http = require('http')\n"
                "http.createServer((req, res) => {\n"
                "  res.end('Hello from Docker!')\n"
                "}).listen(3000)\n\n"
                "Always add .dockerignore with: node_modules, .env, .git\n"
                "Otherwise Docker copies your 300MB node_modules into the image."
            ),
        },
        "points": 20,
        "order": 4,
    },
    {
        "card_id": "q1",
        "card_type": "quiz",
        "title": "Dockerfile Layer Cache Quiz",
        "content": "In a Node.js Dockerfile, which order maximizes Docker layer caching to avoid re-running npm install on every code change?",
        "details": {
            "options": [
                "COPY . . → RUN npm install → EXPOSE → CMD",
                "RUN npm install → COPY . . → EXPOSE → CMD",
                "COPY package.json → RUN npm install → COPY . . → EXPOSE → CMD",
                "COPY . . → COPY package.json → RUN npm install → CMD",
            ],
            "correctAnswer": 2,
            "explanation": (
                "Copy package.json first, install dependencies, THEN copy source code. "
                "Docker caches each layer. If package.json hasn't changed, "
                "npm install uses the cache — saving minutes per build. "
                "Copying all files first (option A) busts the cache on every code change."
            ),
        },
        "points": 15,
        "order": 5,
    },
    {
        "card_id": "k4",
        "card_type": "knowledge",
        "title": "docker-compose — Orchestrate Multi-Service Apps",
        "content": "Real apps have multiple services: API, database, cache, worker. docker-compose lets you define and run all of them with a single file and one command.",
        "details": {
            "explanation": (
                "docker-compose.yml example:\n\n"
                "version: '3.8'\n"
                "services:\n"
                "  api:\n"
                "    build: .\n"
                "    ports:\n"
                "      - '3000:3000'\n"
                "    environment:\n"
                "      - DATABASE_URL=postgresql://postgres:secret@db:5432/myapp\n"
                "    depends_on:\n"
                "      - db\n\n"
                "  db:\n"
                "    image: postgres:15\n"
                "    environment:\n"
                "      - POSTGRES_PASSWORD=secret\n"
                "      - POSTGRES_DB=myapp\n"
                "    volumes:\n"
                "      - postgres_data:/var/lib/postgresql/data\n\n"
                "volumes:\n"
                "  postgres_data:\n\n"
                "Run everything: docker-compose up\n"
                "Stop everything: docker-compose down"
            ),
            "example": (
                "A full NestJS + PostgreSQL + Redis stack:\n"
                "docker-compose up  → starts all 3 services\n\n"
                "New developer joins the team:\n"
                "git clone → docker-compose up\n\n"
                "Full local environment running in under 2 minutes. "
                "No README of 15 installation steps. "
                "No 'what version of Postgres do you have?' debugging sessions."
            ),
            "whyItMatters": (
                "docker-compose is the standard for local development environments. "
                "The same compose file can also be used for staging and production "
                "with Docker Swarm. "
                "A well-written compose file is worth weeks of onboarding time "
                "every time a new developer joins the team."
            ),
        },
        "points": 10,
        "order": 6,
    },
    {
        "card_id": "q2",
        "card_type": "quiz",
        "title": "docker-compose Quiz",
        "content": "In a docker-compose file, your API service needs to connect to a PostgreSQL database. The database service is named 'db'. What should the database hostname be in the API's connection string?",
        "details": {
            "options": [
                "localhost",
                "127.0.0.1",
                "db",
                "postgres",
            ],
            "correctAnswer": 2,
            "explanation": (
                "In docker-compose, services communicate using their service name as the hostname. "
                "The 'db' service is reachable at 'db' from other services in the same network. "
                "localhost/127.0.0.1 refers to the container itself — not other containers. "
                "This is why the DATABASE_URL includes 'db' as the host: "
                "postgresql://user:pass@db:5432/myapp"
            ),
        },
        "points": 15,
        "order": 7,
    },
    {
        "card_id": "d1",
        "card_type": "discussion",
        "title": "Your Environment Setup Horror Story",
        "content": "Describe the worst 'it works on my machine' experience you've had — or the most painful dev environment setup you've ever gone through. How long did it take? What would Docker have changed?",
        "details": {
            "discussionGoal": (
                "Environment setup pain is universal and deeply motivating. "
                "Every developer has lost hours or days to dependency conflicts, "
                "version mismatches, or undocumented setup steps. "
                "Sharing these stories cements Docker's value better than any demo."
            ),
            "followUp": (
                "What's your current dev setup? "
                "Do you use Docker locally? "
                "If not: which service in your current project would you containerize first? "
                "What's the one dependency that causes the most environment headaches?"
            ),
        },
        "points": 15,
        "order": 8,
    },
    {
        "card_id": "a2",
        "card_type": "action",
        "title": "Full Stack docker-compose Setup",
        "content": "Write a docker-compose.yml for a full-stack app with 3 services: a Node.js/Python API, a PostgreSQL database, and a Redis cache. The API must connect to both. Include volumes for database persistence.",
        "details": {
            "timeLimit": "35 minutes",
            "expectedOutput": (
                "A valid docker-compose.yml with 3 services.\n"
                "API service: built from local Dockerfile, port 3000:3000, env vars for DB + Redis URLs.\n"
                "DB service: postgres:15 image, volume for persistence, POSTGRES_* env vars.\n"
                "Redis service: redis:7-alpine image, port 6379:6379.\n"
                "docker-compose up should start all 3 without errors."
            ),
            "instructorTip": (
                "Redis connection string: redis://redis:6379\n"
                "PostgreSQL URL: postgresql://postgres:password@db:5432/mydb\n\n"
                "Note the hostname is the SERVICE NAME ('db', 'redis') — not localhost.\n\n"
                "Add healthchecks so the API waits for the DB to be ready:\n"
                "depends_on:\n"
                "  db:\n"
                "    condition: service_healthy"
            ),
        },
        "points": 25,
        "order": 9,
    },
    {
        "card_id": "p1",
        "card_type": "power",
        "title": "Container Escape Room 🐳",
        "content": "Play this card for a debugging challenge: another learner posts a broken Dockerfile or docker-compose.yml with 3 deliberate errors. You find and fix all 3. Then you set one for them.",
        "details": {
            "usageRule": (
                "Post 'Container Escape Room: ready.' "
                "Another learner pastes a Dockerfile or docker-compose.yml with 3 intentional bugs "
                "(wrong port mapping, missing env var, bad image name, wrong volume path, etc.). "
                "You identify and fix all 3. "
                "Then you create a broken config for them."
            ),
            "learningEffect": (
                "Debugging Docker configs teaches you how Docker actually works — "
                "not just how to copy-paste working examples. "
                "The errors you encounter in this challenge are the same ones "
                "you'll face in real projects — now you'll recognize them instantly."
            ),
        },
        "points": 0,
        "order": 10,
    },
]


class Command(BaseCommand):
    help = "Seed 1 new course: Docker for Developers"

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

        ar_file = Path(__file__).parent / "seed_courses_batch17_ar.json"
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
