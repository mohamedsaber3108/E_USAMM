"""
Management command: seed_courses_batch5
Adds 1 new course:
  1. Negotiation Skills  (Soft Skills > Communication)

Usage:
    python manage.py seed_courses_batch5
    python manage.py seed_courses_batch5 --dry-run
"""

from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.utils import timezone
from api.courses.models import CourseCategory, Course, Card

User = get_user_model()

COURSE = {
    "title": "Negotiation Skills",
    "slug": "negotiation-skills",
    "subtitle": "Get More of What You Want Without Burning Bridges",
    "description": (
        "Negotiation is not a battle — it's a conversation about value. "
        "Whether you're negotiating a salary, a contract, a price, or a deadline, "
        "the same principles apply. This course teaches you the psychology, "
        "tactics, and language of effective negotiation so you stop leaving "
        "money and opportunity on the table."
    ),
    "category_slug": "communication",
    "difficulty": "intermediate",
    "pricing_type": "one_time",
    "price": "44.00",
    "duration_hours": 5,
    "age_group": "18+",
    "language": "en",
    "learning_outcomes": [
        "Understand the psychology behind every negotiation",
        "Prepare a negotiation strategy in under 10 minutes",
        "Use anchoring and framing to shift outcomes in your favor",
        "Handle 'no' and turn it into a productive conversation",
        "Negotiate salary, rates, and contracts with confidence",
    ],
    "status": "published",
    "is_featured": False,
}

CARDS = [
    {
        "card_id": "k1",
        "card_type": "knowledge",
        "title": "Everything is a Negotiation",
        "content": "Most people think negotiation is reserved for boardrooms and car dealerships. In reality, you negotiate every day — with clients, employers, teammates, and yourself.",
        "details": {
            "explanation": (
                "A negotiation is any conversation where two parties have different preferences "
                "and need to reach an agreement. That includes:\n"
                "• Asking for a deadline extension\n"
                "• Deciding where to eat with a partner\n"
                "• Setting your freelance rate\n"
                "• Getting a refund from customer support\n\n"
                "The good news: negotiation is a learnable skill, not a personality trait. "
                "Introverts often outperform extroverts because they listen more."
            ),
            "example": (
                "Chris Voss spent 24 years as the FBI's lead hostage negotiator. "
                "His techniques — developed under life-or-death pressure — "
                "work just as well when negotiating a software contract or a hotel room upgrade. "
                "The psychology is identical."
            ),
            "whyItMatters": (
                "A Harvard study found that MBA graduates who negotiated their first salary "
                "earned $5,000 more on average than those who didn't. "
                "Over a 40-year career, that one 10-minute conversation compounds to over $600,000."
            ),
        },
        "points": 10,
        "order": 1,
        "is_preview": True,
    },
    {
        "card_id": "k2",
        "card_type": "knowledge",
        "title": "BATNA — Your Secret Weapon",
        "content": "BATNA (Best Alternative To a Negotiated Agreement) is the most powerful concept in negotiation. It determines how much leverage you actually have.",
        "details": {
            "explanation": (
                "Your BATNA is what you do if this negotiation fails. "
                "The stronger your BATNA, the more power you have.\n\n"
                "If your BATNA is weak (no other options), you'll cave under pressure. "
                "If your BATNA is strong (multiple alternatives), you can walk away without fear.\n\n"
                "Rule: before every negotiation, write down your BATNA. "
                "Then try to strengthen it before the conversation starts."
            ),
            "example": (
                "Negotiating a salary with one job offer = weak BATNA. You need this job.\n"
                "Negotiating a salary with three competing offers = strong BATNA. "
                "You can walk away.\n\n"
                "Same candidate. Same skills. "
                "The one with three offers gets paid more — every time."
            ),
            "whyItMatters": (
                "Negotiation leverage is not about who shouts louder. "
                "It's about who needs the deal less. "
                "Improving your BATNA before negotiating is more powerful "
                "than any tactic at the table."
            ),
        },
        "points": 10,
        "order": 2,
    },
    {
        "card_id": "k3",
        "card_type": "knowledge",
        "title": "The Anchoring Effect",
        "content": "The first number in a negotiation sets the psychological anchor — it pulls the final result toward it. Whoever speaks first controls the range.",
        "details": {
            "explanation": (
                "Anchoring is a cognitive bias: the first piece of information "
                "we hear disproportionately influences our judgment.\n\n"
                "In negotiations:\n"
                "• If you anchor high, the final number will be higher\n"
                "• If you let the other side anchor first, you're reacting to their frame\n\n"
                "Counter-anchoring: when hit with an extreme anchor, "
                "don't counter with a number — react with surprise first. "
                "'Wow, that's much higher than I expected.' "
                "Then anchor your own number."
            ),
            "example": (
                "Researcher Dan Ariely asked people to write the last 2 digits of their "
                "Social Security number, then bid on a bottle of wine. "
                "People with high SS numbers bid 60-120% more than those with low numbers. "
                "A random number anchored their willingness to pay."
            ),
            "whyItMatters": (
                "When a client asks 'what's your rate?', "
                "the freelancer who answers first and anchors high earns more — "
                "even controlling for skill and experience. "
                "Anchoring alone can shift outcomes by 20-40%."
            ),
        },
        "points": 10,
        "order": 3,
    },
    {
        "card_id": "a1",
        "card_type": "action",
        "title": "Map Your BATNA",
        "content": "Pick a real negotiation coming up in your life (salary, rate, price, deadline). Write out your BATNA, their likely BATNA, and your walk-away point.",
        "details": {
            "timeLimit": "20 minutes",
            "expectedOutput": (
                "A written BATNA map with 3 parts:\n"
                "1. Your BATNA — what you'll do if this deal falls through\n"
                "2. Their likely BATNA — what they'll do if YOU walk away\n"
                "3. Your reservation point — the worst deal you'd still accept\n\n"
                "Bonus: list one thing you could do THIS WEEK to strengthen your BATNA."
            ),
            "instructorTip": (
                "Most people only think about their own BATNA. "
                "The advanced move is analyzing THEIR BATNA. "
                "If you know they have no other suppliers, their BATNA is weak — "
                "and you have more leverage than you think."
            ),
        },
        "points": 20,
        "order": 4,
    },
    {
        "card_id": "q1",
        "card_type": "quiz",
        "title": "Anchoring Quiz",
        "content": "A client asks: 'How much do you charge for a logo design?' You want to get at least $800. What is the best response?",
        "details": {
            "options": [
                "Say $800 — your minimum — to avoid scaring them off",
                "Say 'it depends' and wait for them to give a number first",
                "Anchor high at $1,200–$1,500 and leave room to negotiate",
                "Ask what their budget is before giving any number",
            ],
            "correctAnswer": 2,
            "explanation": (
                "Anchoring high (C) sets the psychological range in your favor. "
                "The final price will be pulled toward your anchor, not theirs. "
                "Saying your minimum (A) leaves no room. "
                "Asking budget first (D) gives them the anchor. "
                "Saying 'it depends' (B) looks evasive and stalls momentum."
            ),
        },
        "points": 15,
        "order": 5,
    },
    {
        "card_id": "k4",
        "card_type": "knowledge",
        "title": "Tactical Empathy — The Most Underrated Weapon",
        "content": "People don't make deals with people who understand their position. They make deals with people who make them feel understood. Those are different things.",
        "details": {
            "explanation": (
                "Tactical empathy (Chris Voss's term): "
                "identifying and articulating the other side's feelings and perspective "
                "— not to agree with them, but to make them feel heard.\n\n"
                "Tool: Labeling. 'It sounds like you're frustrated with the timeline.' "
                "'It seems like budget is the main concern here.'\n\n"
                "When someone feels heard, their defensiveness drops. "
                "They become more flexible. They reveal information. "
                "You didn't concede anything — you just listened well."
            ),
            "example": (
                "FBI hostage scenario: negotiator says 'It sounds like you feel cornered and don't see a way out.'\n"
                "The subject: 'Exactly! Nobody understands that!'\n"
                "Now they're talking — not escalating.\n\n"
                "Same technique in a salary negotiation: "
                "'It seems like budget constraints are a real concern for you right now.' "
                "Manager: 'Yes, our headcount budget is frozen until Q3.' "
                "Now you know when to push for a mid-year review."
            ),
            "whyItMatters": (
                "Hard bargaining escalates. Tactical empathy de-escalates. "
                "You get more information, more flexibility, and a better deal — "
                "and the other side feels good about the outcome."
            ),
        },
        "points": 10,
        "order": 6,
    },
    {
        "card_id": "q2",
        "card_type": "quiz",
        "title": "BATNA Quiz",
        "content": "You're negotiating a contract renewal with your only client. You have no other clients lined up. What does this mean for your negotiation?",
        "details": {
            "options": [
                "You have strong leverage because they depend on your work",
                "You have weak leverage because your BATNA is poor",
                "Leverage doesn't matter — just negotiate assertively",
                "You should anchor high to compensate for lack of options",
            ],
            "correctAnswer": 1,
            "explanation": (
                "Having only one client = weak BATNA. You need the deal. "
                "They likely sense this, which gives them leverage. "
                "The fix is not a tactic — it's improving your BATNA first "
                "by getting other clients or options before the renewal conversation."
            ),
        },
        "points": 15,
        "order": 7,
    },
    {
        "card_id": "d1",
        "card_type": "discussion",
        "title": "A Deal You Wish You'd Negotiated",
        "content": "Think of a time you accepted the first offer — salary, price, rate, or terms — without pushing back. What would you do differently today? How much did it cost you?",
        "details": {
            "discussionGoal": (
                "Most people have never negotiated anything. "
                "Identifying one missed opportunity makes the cost of not negotiating real and personal — "
                "which is the best motivation to change."
            ),
            "followUp": (
                "What's one negotiation coming up in the next 30 days? "
                "How will you prepare for it differently after this course?"
            ),
        },
        "points": 15,
        "order": 8,
    },
    {
        "card_id": "a2",
        "card_type": "action",
        "title": "Script Your Salary Negotiation",
        "content": "You've received a job offer for $60,000. Your target is $72,000. Script the exact words you'd use to counter — including your anchor, your tactical empathy label, and how you'd handle 'that's the max we can offer'.",
        "details": {
            "timeLimit": "25 minutes",
            "expectedOutput": (
                "A written script with 3 parts:\n"
                "1. Your counter-offer (with anchor)\n"
                "2. A tactical empathy label to use if they push back\n"
                "3. Your response if they say 'that's our maximum'\n\n"
                "Keep it conversational — not a monologue."
            ),
            "instructorTip": (
                "Don't just ask for more money — justify it. "
                "'Based on my research on market rates and the value I'll bring to X project, "
                "I was expecting something closer to $75,000. Is there flexibility there?'\n\n"
                "If they say no, pivot: "
                "'I understand. Can we build in a 6-month review with a clear path to $72k?' "
                "Non-salary items (remote work, extra PTO, sign-on bonus) are often easier to negotiate."
            ),
        },
        "points": 25,
        "order": 9,
    },
    {
        "card_id": "p1",
        "card_type": "power",
        "title": "The Mirror Technique",
        "content": "Play this card to practice the most powerful 2-word negotiation tool: mirroring. Repeat the last 1-3 words of what someone says as a question. It makes them keep talking.",
        "details": {
            "usageRule": (
                "In the next discussion reply you give, use mirroring at least once. "
                "Quote someone's comment, then repeat their last 3 words as a question. "
                "Watch what happens. Share the result in your reply."
            ),
            "learningEffect": (
                "Mirroring (FBI technique) triggers the other person to elaborate. "
                "They reveal more information. You learn their real concerns. "
                "The best negotiators talk less and listen more — mirroring is how you do it."
            ),
        },
        "points": 0,
        "order": 10,
    },
]


class Command(BaseCommand):
    help = "Seed 1 new course: Negotiation Skills"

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

        ar_file = Path(__file__).parent / "seed_courses_batch5_ar.json"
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
