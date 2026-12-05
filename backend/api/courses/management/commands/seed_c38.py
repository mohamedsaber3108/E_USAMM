from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.utils import timezone
from api.courses.models import CourseCategory, Course, Card

User = get_user_model()
COURSE = {
    "title": "Agile & Scrum for Teams",
    "slug": "agile-scrum-for-teams",
    "subtitle": "Ship Faster with Less Chaos",
    "description": "Agile transformed how software teams work. Scrum is the most widely adopted Agile framework — used by teams at Spotify, Amazon, and thousands of companies worldwide. This course teaches Scrum ceremonies, roles, artifacts, and the mindset shift that makes teams deliver consistently.",
    "category_slug": "entrepreneurship",
    "difficulty": "beginner",
    "pricing_type": "one_time",
    "price": "39.00",
    "duration_hours": 5,
    "age_group": "18+",
    "language": "en",
    "learning_outcomes": [
        "Understand the Agile manifesto and why it replaced waterfall",
        "Run effective sprint planning, standups, reviews, and retros",
        "Write and prioritize a product backlog",
        "Measure team velocity and use it for planning",
        "Identify and remove the most common Scrum anti-patterns",
    ],
    "status": "published",
    "is_featured": False,
}
CARDS = [
    {
        "card_id": "k1",
        "card_type": "knowledge",
        "title": "Why Agile Replaced Waterfall",
        "content": "Waterfall plans everything upfront. Agile embraces change. In a world where requirements shift weekly, the team that adapts fastest wins.",
        "details": {
            "explanation": "Waterfall: Requirements → Design → Development → Testing → Deployment. Each phase complete before the next. Problem: requirements change. By the time the product ships, the world has moved.\n\nAgile Manifesto (2001) values:\n- Individuals and interactions over processes and tools\n- Working software over comprehensive documentation\n- Customer collaboration over contract negotiation\n- Responding to change over following a plan\n\nThe insight: deliver something working every 2 weeks. Get feedback. Adjust. Repeat.",
            "example": "A bank spent 3 years building a mobile app using waterfall. By launch, competitors had already shipped v3. They built the wrong product perfectly.\n\nAn agile team shipping every 2 weeks would have discovered this mismatch at week 2 — not year 3.",
            "whyItMatters": "The Standish Group: 66% of waterfall projects fail or are challenged. Agile projects succeed at 3x the rate.",
        },
        "points": 10,
        "order": 1,
        "is_preview": True,
    },
    {
        "card_id": "k2",
        "card_type": "knowledge",
        "title": "Scrum Roles — Three People, Clear Accountability",
        "content": "Scrum has exactly three roles. No managers, no committees. Each role owns a distinct responsibility.",
        "details": {
            "explanation": "Product Owner (PO):\n- Owns the product backlog\n- Prioritizes work by business value\n- Says YES or NO to scope changes\n- Represents the customer\n- Not a manager — a maximizer of value\n\nScrum Master (SM):\n- Facilitates ceremonies\n- Removes impediments\n- Coaches the team on Scrum\n- Shield from external distractions\n- NOT a project manager\n\nDevelopment Team:\n- Cross-functional (dev, design, QA)\n- Self-organizing — decides HOW to build\n- 3-9 people\n- Collectively owns the sprint commitment",
            "example": "Anti-pattern: PO tells the team exactly how to implement stories. This removes team autonomy and kills ownership. PO defines WHAT and WHY. Team decides HOW.",
            "whyItMatters": "Clear role boundaries prevent the most common Scrum dysfunction: the PO or manager micromanaging the HOW, which destroys team morale and productivity.",
        },
        "points": 10,
        "order": 2,
    },
    {
        "card_id": "k3",
        "card_type": "knowledge",
        "title": "The Sprint — Your 2-Week Delivery Engine",
        "content": "A sprint is a time-boxed iteration. Every sprint produces a potentially shippable product increment. No extensions. No scope creep. Discipline creates momentum.",
        "details": {
            "explanation": "Sprint cycle:\nSprint Planning (4 hours): PO presents top backlog items. Team selects and commits to sprint goal.\n\nDaily Standup (15 min): three questions:\n1. What did I do yesterday?\n2. What will I do today?\n3. What is blocking me?\n\nSprint Review (2 hours): team demos working software to stakeholders. Real feedback, not PowerPoints.\n\nSprint Retrospective (90 min): what went well? What could improve? One actionable change for next sprint.",
            "example": "Sprint goal: 'Users can complete checkout without calling support.'\nNot a list of features — a user outcome. The team aligns all sprint work to this goal.",
            "whyItMatters": "The sprint cycle creates a heartbeat. Teams without it drift. Features take months. Nobody knows what anyone is working on. The 2-week cadence forces decisions and surfaces problems early.",
        },
        "points": 10,
        "order": 3,
    },
    {
        "card_id": "a1",
        "card_type": "action",
        "title": "Write Your First Sprint Planning",
        "content": "You are the PO for a task management app. Your backlog has 20 items. Write a sprint goal, select 5 stories for the sprint, and write acceptance criteria for each story.",
        "details": {
            "timeLimit": "25 minutes",
            "expectedOutput": "One sprint goal (one sentence, outcome-focused).\n5 user stories in format: As a [user], I want [action], so that [benefit].\nFor each story: 3 acceptance criteria (testable, specific).",
            "instructorTip": "Sprint goals should be outcomes, not feature lists. Wrong: 'Build the notification system.' Right: 'Users are notified of important events without checking the app manually.' The goal frames why the sprint matters.",
        },
        "points": 20,
        "order": 4,
    },
    {
        "card_id": "q1",
        "card_type": "quiz",
        "title": "Scrum Role Quiz",
        "content": "During sprint planning, the development team tells the Scrum Master that the sprint has too many stories and they cannot commit to all of them. What should the Scrum Master do?",
        "details": {
            "options": [
                "Pressure the team to commit anyway — the deadline is important",
                "Remove items from the sprint with the Product Owner",
                "Tell the team to work overtime to fit everything in",
                "Add more developers to the sprint",
            ],
            "correctAnswer": 1,
            "explanation": "The Scrum Master facilitates the conversation between the team and PO to right-size the sprint. The team owns the commitment — they cannot be forced to take more than they can deliver. The PO reprioritizes which items are most valuable for this sprint.",
        },
        "points": 15,
        "order": 5,
    },
    {
        "card_id": "k4",
        "card_type": "knowledge",
        "title": "The Retrospective — Where Teams Actually Improve",
        "content": "The retro is the most underrated Scrum ceremony. Teams that run honest retros compound their improvement. Teams that skip them repeat the same problems forever.",
        "details": {
            "explanation": "Retro format (Start/Stop/Continue):\nStart: things we should begin doing\nStop: things that are hurting us\nContinue: things working well to protect\n\nRetro rules:\n- Safe space: no blame, no judgment\n- Every voice equal — not just senior people\n- One concrete action item: vague retros produce no change\n- Review last sprint's action item first: did we do it?\n\n5 Dysfunctions of retros:\n1. Skipping it when busy (exactly when you need it most)\n2. Not following up on action items\n3. Only positive feedback\n4. Same people talking every time\n5. Actions with no owner",
            "example": "Spotify Engineering: 'The retrospective is the most valuable hour in our sprint. We have gone from monthly deployments to daily deployments over 18 months — entirely through retro improvements.'",
            "whyItMatters": "Kaizen (continuous improvement): 1% improvement per sprint compounds to 26x improvement per year. The retro is the engine of that compounding.",
        },
        "points": 10,
        "order": 6,
    },
    {
        "card_id": "q2",
        "card_type": "quiz",
        "title": "Daily Standup Quiz",
        "content": "The daily standup is running 45 minutes because developers are solving problems in the meeting. What is the Scrum Master's correct response?",
        "details": {
            "options": [
                "Let it run — the problems need to be solved",
                "End the meeting after 15 minutes — problems get solved offline",
                "Move the standup to 1 hour",
                "Remove the standup entirely",
            ],
            "correctAnswer": 1,
            "explanation": "The standup is for synchronization, not problem-solving. When a blocker is identified, the SM notes it and schedules a separate conversation with only the relevant people. 'Take it offline' is not dismissive — it protects everyone else's time.",
        },
        "points": 15,
        "order": 7,
    },
    {
        "card_id": "d1",
        "card_type": "discussion",
        "title": "Your Worst Team Coordination Failure",
        "content": "Describe a project where your team's coordination broke down — unclear ownership, missed deadlines, rework, or communication gaps. What specifically went wrong? How would Scrum have helped?",
        "details": {
            "discussionGoal": "Agile principles solve real, painful problems. Connecting the framework to personal experience converts theory into conviction.",
            "followUp": "What Scrum ceremony would have the highest impact in your current team or project? Which ceremony is most likely to be skipped or done poorly? Why?",
        },
        "points": 15,
        "order": 8,
    },
    {
        "card_id": "a2",
        "card_type": "action",
        "title": "Run a Retrospective on a Past Project",
        "content": "Think of a recent project or work period. Run a Start/Stop/Continue retro on it solo. List 3 items for each category. Then choose ONE Stop item — write an action plan to address it in the next 2 weeks.",
        "details": {
            "timeLimit": "20 minutes",
            "expectedOutput": "3 Start / 3 Stop / 3 Continue items.\nOne Stop item selected with: the problem clearly stated, root cause, specific action plan, and how you will know it is resolved.",
            "instructorTip": "The most valuable Stop items are systemic — things you keep doing out of habit despite knowing they hurt you. Common examples: checking email first thing, saying yes to every meeting, starting code before requirements are clear.",
        },
        "points": 25,
        "order": 9,
    },
    {
        "card_id": "p1",
        "card_type": "power",
        "title": "Scrum Anti-Pattern Hunt",
        "content": "Play this card: describe your current team's workflow (or a past team's). Others identify every Scrum anti-pattern present. Anti-patterns are dysfunction patterns — common mistakes that look reasonable but kill agility.",
        "details": {
            "usageRule": "Describe how your team currently works (tools, ceremonies, roles, communication). Others list every anti-pattern they spot: missing retros, PO micromanaging HOW, sprints without goals, etc. You respond with: which ones are accurate? Which are you fixing first?",
            "learningEffect": "Anti-patterns are easier to spot in others than in yourself. Getting an outside perspective on your team's workflow reveals blind spots that internal familiarity hides.",
        },
        "points": 0,
        "order": 10,
    },
]


class Command(BaseCommand):
    help = "Seed: Agile & Scrum for Teams"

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

        ar_file = Path(__file__).parent / "seed_c38_ar.json"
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
