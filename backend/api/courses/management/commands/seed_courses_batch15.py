"""
Management command: seed_courses_batch15
Adds 1 new course:
  1. Git & GitHub for Developers  (Technology > Web Development)
"""

from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.utils import timezone
from api.courses.models import CourseCategory, Course, Card

User = get_user_model()

COURSE = {
    "title": "Git & GitHub for Developers",
    "slug": "git-github-for-developers",
    "subtitle": "Version Control Every Developer Must Know",
    "description": (
        "Git is the version control system used by every professional developer in the world. "
        "Without it, you're one mistake away from losing everything. "
        "With it, you can collaborate on code, track every change, fix mistakes instantly, "
        "and contribute to open source. "
        "This course goes from your first commit to branching, merging, pull requests, "
        "and resolving conflicts — the real-world workflow used at every tech company."
    ),
    "category_slug": "web-development",
    "difficulty": "beginner",
    "pricing_type": "free",
    "price": "0.00",
    "duration_hours": 5,
    "age_group": "16+",
    "language": "en",
    "learning_outcomes": [
        "Understand how Git tracks changes and why it matters",
        "Create repos, commit changes, and write meaningful commit messages",
        "Use branches to work on features without breaking the main codebase",
        "Merge branches and resolve conflicts confidently",
        "Collaborate on GitHub using pull requests and code reviews",
    ],
    "status": "published",
    "is_featured": False,
}

CARDS = [
    {
        "card_id": "k1",
        "card_type": "knowledge",
        "title": "Why Git Exists — The Problem It Solves",
        "content": "Before Git, developers emailed zip files, overwrote each other's work, and had no way to undo mistakes. Git solved all of that — and became the backbone of all modern software development.",
        "details": {
            "explanation": (
                "Git is a distributed version control system. It:\n"
                "• Tracks every change to every file — forever\n"
                "• Lets multiple developers work on the same codebase simultaneously\n"
                "• Makes any mistake reversible — you can always go back\n"
                "• Works offline — full history is stored locally\n"
                "• Enables branching — work on features without touching production code\n\n"
                "GitHub is a cloud hosting platform for Git repositories. "
                "Git is the tool. GitHub is where you store and share it."
            ),
            "example": (
                "The horror story without Git:\n"
                "Developer A works on the login page all week.\n"
                "Developer B, not knowing, rewrites the same file.\n"
                "B uploads their version — A's week of work is gone. Forever.\n\n"
                "With Git:\n"
                "Both work on separate branches.\n"
                "Git merges their changes automatically.\n"
                "Conflicts are flagged and resolved explicitly.\n"
                "Nothing is ever truly lost."
            ),
            "whyItMatters": (
                "Git is used by 94% of professional developers (Stack Overflow survey). "
                "It's not optional — it's infrastructure. "
                "A developer without Git is like a writer without Save. "
                "Every job posting for any developer role assumes you know it."
            ),
        },
        "points": 10,
        "order": 1,
        "is_preview": True,
    },
    {
        "card_id": "k2",
        "card_type": "knowledge",
        "title": "Core Git Workflow — Init, Add, Commit",
        "content": "Three commands form the heartbeat of Git: git add (stage changes), git commit (save a snapshot), git push (sync to remote). Everything else builds on this loop.",
        "details": {
            "explanation": (
                "The basic Git workflow:\n\n"
                "1. git init  — create a new repository\n"
                "   (or git clone <url> to copy an existing one)\n\n"
                "2. Make changes to your files\n\n"
                "3. git add <file>  — stage specific changes\n"
                "   git add .       — stage ALL changes\n\n"
                "4. git commit -m 'Your message'  — save a snapshot\n\n"
                "5. git push origin main  — upload to GitHub\n\n"
                "Check status anytime: git status\n"
                "See history: git log --oneline"
            ),
            "example": (
                "Building a feature:\n"
                "$ git init\n"
                "$ git add index.html style.css\n"
                "$ git commit -m 'Add homepage layout and base styles'\n"
                "$ git push origin main\n\n"
                "Tomorrow you add a bug by accident:\n"
                "$ git log --oneline  → see all your commits\n"
                "$ git revert <commit-hash>  → undo that commit safely\n\n"
                "Your work from yesterday is intact. The bug is gone."
            ),
            "whyItMatters": (
                "Every professional commit is a checkpoint. "
                "The ability to revert any change at any time eliminates the "
                "'I accidentally deleted everything' disaster permanently."
            ),
        },
        "points": 10,
        "order": 2,
    },
    {
        "card_id": "k3",
        "card_type": "knowledge",
        "title": "Branches — Work Without Breaking Things",
        "content": "A branch is an independent line of development. It lets you build a new feature, experiment, or fix a bug — completely isolated from the stable codebase.",
        "details": {
            "explanation": (
                "Branch commands:\n\n"
                "git branch feature/login     — create a new branch\n"
                "git checkout feature/login   — switch to it\n"
                "(or combined: git checkout -b feature/login)\n\n"
                "git branch                   — list all branches\n"
                "git checkout main            — switch back to main\n"
                "git merge feature/login      — merge your branch into main\n"
                "git branch -d feature/login  — delete after merging\n\n"
                "Branch naming conventions:\n"
                "feature/<name> — new features\n"
                "fix/<name>     — bug fixes\n"
                "hotfix/<name>  — urgent production fixes"
            ),
            "example": (
                "Your app is live. You need to add a dark mode feature.\n\n"
                "Wrong way: edit main directly — if something breaks, production is broken.\n\n"
                "Right way:\n"
                "$ git checkout -b feature/dark-mode\n"
                "... build the feature ...\n"
                "$ git commit -m 'Add dark mode toggle and theme system'\n"
                "$ git checkout main\n"
                "$ git merge feature/dark-mode\n\n"
                "Main was untouched the entire time. "
                "Dark mode was developed and tested in isolation."
            ),
            "whyItMatters": (
                "Every professional Git workflow uses branches. "
                "The Git Flow model (main, develop, feature branches) "
                "is the standard at companies from startups to FAANG. "
                "Without branching, you can't work on a team."
            ),
        },
        "points": 10,
        "order": 3,
    },
    {
        "card_id": "a1",
        "card_type": "action",
        "title": "Your First Repository",
        "content": "Create a GitHub account (if you don't have one). Create a new public repository. Clone it locally. Create a README.md with your name and what you're learning. Commit and push it.",
        "details": {
            "timeLimit": "20 minutes",
            "expectedOutput": (
                "A live GitHub repository URL you can share.\n"
                "The repo should have at least 2 commits:\n"
                "1. 'Initial commit' (auto-created by GitHub)\n"
                "2. 'Add README with intro'\n\n"
                "Share your GitHub profile URL in the discussion."
            ),
            "instructorTip": (
                "Your GitHub profile is your developer portfolio. "
                "Every commit you make is visible. "
                "Recruiters check GitHub before interviews. "
                "The earlier you start building your commit history, the better.\n\n"
                "Use this README template:\n"
                "# Hi, I'm [Name]\n"
                "Currently learning: [what]\n"
                "Building: [project idea]\n"
                "Goal: [where you want to be in 6 months]"
            ),
        },
        "points": 20,
        "order": 4,
    },
    {
        "card_id": "q1",
        "card_type": "quiz",
        "title": "Git Staging Quiz",
        "content": "You modified 5 files. You only want to commit changes to 2 specific files. What command stages only those 2 files?",
        "details": {
            "options": [
                "git commit file1.js file2.js",
                "git add .",
                "git add file1.js file2.js",
                "git stage file1.js file2.js",
            ],
            "correctAnswer": 2,
            "explanation": (
                "git add file1.js file2.js stages only those specific files. "
                "git add . stages ALL changed files (not what you want here). "
                "git commit doesn't stage — it commits what's already staged. "
                "git stage is not a valid Git command."
            ),
        },
        "points": 15,
        "order": 5,
    },
    {
        "card_id": "k4",
        "card_type": "knowledge",
        "title": "Pull Requests — The Collaboration Superpower",
        "content": "A Pull Request (PR) is a proposal to merge your branch into another. It's how every professional team reviews code before it reaches production.",
        "details": {
            "explanation": (
                "Pull Request workflow:\n\n"
                "1. Create a feature branch and push it to GitHub\n"
                "2. Open a PR on GitHub: base branch ← compare branch\n"
                "3. Write a description: what changed, why, how to test\n"
                "4. Request reviewers\n"
                "5. Reviewers leave comments, request changes, or approve\n"
                "6. You address feedback with new commits\n"
                "7. Once approved: merge the PR\n"
                "8. Delete the feature branch\n\n"
                "PR best practices:\n"
                "• Keep PRs small — easier to review\n"
                "• One feature per PR\n"
                "• Write a clear description (not just 'fixes bug')\n"
                "• Respond to all comments before requesting re-review"
            ),
            "example": (
                "A junior dev pushes a PR with a SQL query that could cause an N+1 problem.\n"
                "A senior dev reviews it, leaves a comment: "
                "'This will run 1 query per user — use select_related() instead.'\n"
                "The junior dev learns something, fixes it, and the code ships clean.\n\n"
                "Without PR review: that bug reaches production, slows the app, "
                "and nobody knows why. PR review is how teams maintain quality at scale."
            ),
            "whyItMatters": (
                "PR culture is why software teams can scale. "
                "No individual is perfect — code review catches bugs, improves design, "
                "and spreads knowledge across the team. "
                "Open source projects like React, Django, and Linux are built entirely via PRs."
            ),
        },
        "points": 10,
        "order": 6,
    },
    {
        "card_id": "q2",
        "card_type": "quiz",
        "title": "Branching Quiz",
        "content": "You're on the 'main' branch. You want to create AND switch to a new branch called 'feature/search' in one command. Which command does this?",
        "details": {
            "options": [
                "git branch feature/search",
                "git checkout feature/search",
                "git checkout -b feature/search",
                "git switch --create feature/search",
            ],
            "correctAnswer": 2,
            "explanation": (
                "git checkout -b feature/search creates the branch AND switches to it in one step. "
                "git branch feature/search only creates it (you stay on main). "
                "git checkout feature/search switches to an existing branch (fails if it doesn't exist). "
                "Option D is also valid in newer Git versions, but C is the most universal."
            ),
        },
        "points": 15,
        "order": 7,
    },
    {
        "card_id": "d1",
        "card_type": "discussion",
        "title": "Your Worst Code Loss Story",
        "content": "Describe a time you lost code, overwrote something important, or had a collaboration disaster — before you used Git (or before you used it properly). What happened? What would Git have prevented?",
        "details": {
            "discussionGoal": (
                "Every developer has a horror story. "
                "Sharing them makes Git's value visceral — not theoretical. "
                "If you haven't had one yet, you will. This discussion is your warning."
            ),
            "followUp": (
                "What's your current Git workflow? "
                "Do you use branches for every feature? "
                "Do you write meaningful commit messages? "
                "What's the one Git habit you want to build after this course?"
            ),
        },
        "points": 15,
        "order": 8,
    },
    {
        "card_id": "a2",
        "card_type": "action",
        "title": "Feature Branch Workflow",
        "content": "On your existing repo: create a new branch called 'feature/about-page'. Add an about.html file with a short bio. Commit with a meaningful message. Push the branch to GitHub. Open a Pull Request from feature/about-page into main.",
        "details": {
            "timeLimit": "25 minutes",
            "expectedOutput": (
                "A GitHub Pull Request URL (open, not yet merged).\n"
                "The PR should have:\n"
                "• A descriptive title: 'Add about page with bio'\n"
                "• A description: what you added and why\n"
                "• At least 1 commit on the branch"
            ),
            "instructorTip": (
                "Write your PR description like you're explaining the change to a teammate:\n"
                "'## What changed\nAdded about.html with personal bio and skills section.\n\n"
                "## Why\nThe repo was missing an about page for visitors.\n\n"
                "## How to test\nOpen about.html in a browser — should display name and bio.'\n\n"
                "This is exactly how PRs look at professional companies. "
                "Practice it now and it'll be natural on the job."
            ),
        },
        "points": 25,
        "order": 9,
    },
    {
        "card_id": "p1",
        "card_type": "power",
        "title": "First Contribution — Go Open Source",
        "content": "Play this card for the ultimate Git challenge: make your first contribution to a real open source project. Even fixing a typo in documentation counts.",
        "details": {
            "usageRule": (
                "Find a beginner-friendly open source repo on GitHub "
                "(search: 'good first issue' label). "
                "Fork the repo, make one improvement, open a PR. "
                "Share the PR link in the discussion — "
                "whether it gets merged or not, you did it."
            ),
            "learningEffect": (
                "Contributing to open source teaches you real-world Git workflow faster "
                "than any tutorial. You'll face a real codebase, real maintainers, "
                "real review comments. "
                "Your first merged PR to an open source project is a career milestone."
            ),
        },
        "points": 0,
        "order": 10,
    },
]


class Command(BaseCommand):
    help = "Seed 1 new course: Git & GitHub for Developers"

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

        ar_file = Path(__file__).parent / "seed_courses_batch15_ar.json"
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
