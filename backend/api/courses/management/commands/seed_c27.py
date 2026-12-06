from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.utils import timezone
from api.courses.models import CourseCategory, Course, Card

User = get_user_model()

COURSE = {
    "title": "Habit Building Science",
    "slug": "habit-building-science",
    "subtitle": "Use Neuroscience to Build Habits That Actually Stick",
    "description": "Most habit advice fails because it ignores how the brain actually works. This course is grounded in behavioral science — the habit loop, implementation intentions, environment design, and identity-based change. Build habits that run on autopilot.",
    "category_slug": "productivity",
    "difficulty": "beginner",
    "pricing_type": "free",
    "price": "0.00",
    "duration_hours": 4,
    "age_group": "16+",
    "language": "en",
    "learning_outcomes": [
        "Understand the neurological habit loop and how to hack it",
        "Use implementation intentions to make habits automatic",
        "Design your environment to make good habits easy and bad habits hard",
        "Stack new habits onto existing ones using habit stacking",
        "Break bad habits by targeting the cue, not the behavior",
    ],
    "status": "published",
    "is_featured": False,
}

CARDS = [
    {
        "card_id": "k1",
        "card_type": "knowledge",
        "title": "The Habit Loop — Cue, Routine, Reward",
        "content": "Every habit is a three-part neurological loop: a cue triggers a routine, which delivers a reward. Understanding this loop is the foundation of all behavior change.",
        "details": {
            "explanation": "Cue: the trigger that initiates the behavior (time, location, emotion, preceding action, people)\nRoutine: the behavior itself\nReward: the benefit that reinforces the loop\n\nThe basal ganglia stores habits as automatic programs. Once a habit is formed, the prefrontal cortex (decision-making) goes offline — the behavior runs on autopilot.\n\nThis is why willpower fails: you're fighting a chunk stored in your ancient brain with your slow, resource-limited prefrontal cortex.",
            "example": "Morning coffee habit:\nCue: alarm goes off\nRoutine: walk to kitchen, make coffee\nReward: caffeine + warmth + ritual comfort\n\nAfter 66 days (average habit formation time), the routine fires automatically when the alarm sounds — no decision needed.",
            "whyItMatters": "Charles Duhigg estimates 40-45% of daily actions are habits — not decisions. Designing your habits is designing your life. The cue-routine-reward model gives you the lever to change any of them.",
        },
        "points": 10,
        "order": 1,
        "is_preview": True,
    },
    {
        "card_id": "k2",
        "card_type": "knowledge",
        "title": "Implementation Intentions — The If-Then Plan",
        "content": "The #1 evidence-based technique for habit formation is not motivation or willpower — it's writing an if-then plan before you start.",
        "details": {
            "explanation": "Implementation intention format:\n'When [situation X], I will [behavior Y].'\n\nResearch by Peter Gollwitzer (1999): people who wrote if-then plans were 2-3x more likely to follow through than those who just set goals.\n\nWhy it works: pre-deciding removes the decision moment. Your brain links the cue directly to the action, bypassing the need for conscious choice.",
            "example": "Goal: exercise more.\nWeak: 'I'll try to exercise this week.'\nStrong: 'When I sit down at my desk Monday morning, I will immediately put on my gym shoes.'\n\nStudy: 91% of people who used implementation intentions exercised regularly. Only 39% of the control group did. Same motivation. The plan made the difference.",
            "whyItMatters": "Implementation intentions work for exercise, diet, studying, medication adherence, and voting behavior. They're the single most replicated finding in habit science.",
        },
        "points": 10,
        "order": 2,
    },
    {
        "card_id": "k3",
        "card_type": "knowledge",
        "title": "Environment Design — Make It Easy",
        "content": "Your environment is the most powerful habit cue. Design it so good habits require no willpower and bad habits require significant friction.",
        "details": {
            "explanation": "The 2-minute rule: if a habit takes less than 2 minutes, do it now. For longer habits, design the first 2 minutes to be automatic.\n\nFriction as a tool:\n- Increase friction for bad habits: delete apps, move junk food out of sight, unsubscribe\n- Decrease friction for good habits: lay out gym clothes, keep water visible, put book on pillow\n\nEnvironment > motivation: most people eat 22% less when food is served from the stove (more friction) vs from the table.",
            "example": "Want to read more?\n❌ Buy books, set intention, rely on motivation\n✅ Put one book on your pillow every morning. Zero friction at bedtime.\n\nWant to use your phone less?\n❌ Delete apps, reinstall when bored\n✅ Keep phone in another room when working. Physical distance is the most effective intervention.",
            "whyItMatters": "BJ Fogg (Stanford): 'Motivation is unreliable. Environment is permanent.' Designing your space once has compounding returns — unlike daily motivation which must be renewed every day.",
        },
        "points": 10,
        "order": 3,
    },
    {
        "card_id": "a1",
        "card_type": "action",
        "title": "Design One New Habit",
        "content": "Choose one habit you want to build. Apply all three frameworks: (1) identify the cue-routine-reward loop, (2) write an implementation intention, (3) redesign your environment to reduce friction.",
        "details": {
            "timeLimit": "20 minutes",
            "expectedOutput": "1. Habit: what it is, why you want it\n2. Habit loop: the exact cue, the routine steps, the reward\n3. Implementation intention: the exact if-then statement\n4. One environment change you'll make TODAY to reduce friction",
            "instructorTip": "Pick a small habit — not 'exercise every day for an hour'. Pick 'do 5 push-ups when I wake up.' Small wins build the neural pathway. Ambitious habits fail before they start.",
        },
        "points": 20,
        "order": 4,
    },
    {
        "card_id": "q1",
        "card_type": "quiz",
        "title": "Habit Loop Quiz",
        "content": "A person always reaches for their phone when they feel bored. They want to break this habit. Which part of the habit loop should they target FIRST?",
        "details": {
            "options": [
                "The routine — replace phone with a book",
                "The reward — make phone use less satisfying",
                "The cue — identify what triggers the boredom feeling",
                "The loop — ignore it and rely on willpower",
            ],
            "correctAnswer": 2,
            "explanation": "Target the cue first. If you can interrupt or reframe the cue (boredom), the routine never fires. Replacing the routine (option A) is the second step — but if the cue still fires, you still feel the urge. Targeting the reward (option B) is less reliable. Willpower (option D) fails long-term.",
        },
        "points": 15,
        "order": 5,
    },
    {
        "card_id": "k4",
        "card_type": "knowledge",
        "title": "Habit Stacking — Build on What Already Exists",
        "content": "The easiest way to add a new habit is to attach it to an existing one. The existing habit becomes the cue — zero new trigger required.",
        "details": {
            "explanation": "Formula: 'After I [CURRENT HABIT], I will [NEW HABIT].'\n\nExamples:\n'After I pour my morning coffee, I will write in my journal for 5 minutes.'\n'After I sit down at my desk, I will review my top 3 priorities.'\n'After I brush my teeth, I will do 10 squats.'\n\nWhy it works: you're borrowing the neurological momentum of an existing habit. The current habit is already on autopilot — it carries the new one along.",
            "example": "James Clear (Atomic Habits) personal stack:\n1. Wake up → make bed\n2. Make bed → take shower\n3. Take shower → brew coffee\n4. Brew coffee → journal\n5. Journal → review calendar\n\n5 habits chained together. Each one fires automatically because the previous one triggers it.",
            "whyItMatters": "Habit stacking eliminates the biggest obstacle: remembering to do the new habit. The existing habit becomes a reliable alarm clock — one you already obey.",
        },
        "points": 10,
        "order": 6,
    },
    {
        "card_id": "q2",
        "card_type": "quiz",
        "title": "Environment Design Quiz",
        "content": "You want to reduce social media usage during work hours. Which environment design intervention is MOST effective according to behavioral science?",
        "details": {
            "options": [
                "Set a daily screen time limit notification",
                "Rely on willpower to resist checking",
                "Keep your phone in a different room while working",
                "Delete the apps and reinstall when needed",
            ],
            "correctAnswer": 2,
            "explanation": "Physical distance (option C) is the most effective — it adds maximum friction. The phone must be retrieved, creating a pause that breaks the automatic behavior. Screen time limits (A) are easy to dismiss. Willpower (B) depletes. Deleting/reinstalling (D) works but is inconvenient daily.",
        },
        "points": 15,
        "order": 7,
    },
    {
        "card_id": "d1",
        "card_type": "discussion",
        "title": "A Habit That Changed Your Life",
        "content": "Describe a habit — good or bad — that has significantly shaped your life. How did it form? What cue triggers it? Have you ever tried to change it? What happened?",
        "details": {
            "discussionGoal": "Abstract habit theory becomes concrete when connected to personal experience. Analyzing a real habit you have applies the framework and builds self-awareness.",
            "followUp": "What is the one habit — if you built it — would have the most positive impact on your life in the next 12 months? What's the smallest possible version of that habit you could start tomorrow?",
        },
        "points": 15,
        "order": 8,
    },
    {
        "card_id": "a2",
        "card_type": "action",
        "title": "Build Your Habit Stack",
        "content": "Map out your existing morning routine (at least 5 steps). Then insert 3 new micro-habits into it using habit stacking. Each new habit should take under 2 minutes.",
        "details": {
            "timeLimit": "20 minutes",
            "expectedOutput": "Your current morning routine as a numbered list.\n3 new habits inserted at specific points using the 'After I X, I will Y' format.\nFor each new habit: why you chose it and what result you expect after 30 days.",
            "instructorTip": "Keep new habits tiny: 5 push-ups, not 30-minute workout. 1 page, not 10. 1 minute of meditation, not 20. The goal is to build the neural pathway first. Volume comes after consistency, never before.",
        },
        "points": 25,
        "order": 9,
    },
    {
        "card_id": "p1",
        "card_type": "power",
        "title": "30-Day Habit Commitment",
        "content": "Play this card to make your habit public. Post your chosen habit, your implementation intention, and your environment change. Check back in 30 days and report: did it stick?",
        "details": {
            "usageRule": "Post your commitment publicly in the discussion. Others reply with accountability check-in dates. In 30 days, update your post with honest results — what worked, what didn't, what you adjusted.",
            "learningEffect": "Public commitment increases follow-through by 65% (Gail Matthews, Dominican University). Writing it down adds another 42% improvement. This card stacks both effects.",
        },
        "points": 0,
        "order": 10,
    },
]


class Command(BaseCommand):
    help = "Seed: Habit Building Science"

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

        ar_file = Path(__file__).parent / "seed_c27_ar.json"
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
