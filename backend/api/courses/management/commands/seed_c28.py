from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.utils import timezone
from api.courses.models import CourseCategory, Course, Card

User = get_user_model()
COURSE = {
    "title": "Sales Fundamentals",
    "slug": "sales-fundamentals",
    "subtitle": "Sell Without Being Sleazy",
    "description": "Every professional sells — ideas, services, products, or themselves. This course teaches the psychology of buying decisions, how to qualify prospects, run discovery calls, handle objections, and close deals without pressure tactics.",
    "category_slug": "entrepreneurship",
    "difficulty": "beginner",
    "pricing_type": "one_time",
    "price": "44.00",
    "duration_hours": 6,
    "age_group": "18+",
    "language": "en",
    "learning_outcomes": [
        "Understand why people buy and how decisions are really made",
        "Qualify leads so you only sell to people who can say yes",
        "Run a discovery call that makes prospects sell themselves",
        "Handle the 5 most common objections confidently",
        "Close deals without pressure or manipulation",
    ],
    "status": "published",
    "is_featured": False,
}
CARDS = [
    {
        "card_id": "k1",
        "card_type": "knowledge",
        "title": "People Buy Emotions, Justify with Logic",
        "content": "The decision to buy is emotional. The justification is rational. Great salespeople address feelings first, facts second.",
        "details": {
            "explanation": "Neuroscientist Antonio Damasio studied patients with damage to the emotional center of their brain. Despite normal intelligence, they could not make decisions — not even simple ones like what to eat. Emotion is not opposed to decision-making. It IS decision-making.\n\nBuying triggers: fear of missing out, desire for status, need for security, want for belonging, desire for achievement.\n\nSales implication: before presenting features, understand what the prospect fears or desires. Connect your solution to that emotion.",
            "example": "Wrong: 'Our software has 99.9% uptime and 256-bit encryption.'\nRight: 'Imagine never getting a call at 2am because your system went down during a sale. Our 99.9% uptime means that call never happens.'\n\nSame facts. The second version connects to the fear. It sells.",
            "whyItMatters": "Harvard Business School: 95% of purchasing decisions are made subconsciously. Logic closes the deal — emotion opens the door.",
        },
        "points": 10,
        "order": 1,
        "is_preview": True,
    },
    {
        "card_id": "k2",
        "card_type": "knowledge",
        "title": "BANT — Qualify Before You Pitch",
        "content": "Pitching to the wrong person wastes both your time and theirs. BANT qualification ensures you only invest in prospects who can actually buy.",
        "details": {
            "explanation": "BANT = Budget, Authority, Need, Timeline\n\nBudget: Do they have money to spend?\nAuthority: Can they make the decision, or do they need approval?\nNeed: Do they have the problem your solution solves?\nTimeline: Are they looking to solve it now, or 'someday'?\n\nA qualified prospect scores yes on all four. If any is missing:\n- No budget: wrong tier, find the right one\n- No authority: get to the decision-maker\n- No need: disqualify — don't try to create need\n- No timeline: nurture, don't sell",
            "example": "You're selling a $500/month project management tool.\nProspect: 'We've been thinking about this for a while.'\n\nDisqualifying questions:\n'What's your current budget allocated for tools like this?' (Budget)\n'Who else would be involved in this decision?' (Authority)\n'What happens if this problem isn't solved in the next quarter?' (Timeline)\n\nIf they can't answer clearly, they're not ready to buy.",
            "whyItMatters": "The best salespeople close 30-40% of qualified leads. They achieve this by ruthlessly disqualifying unfit prospects early, focusing energy where it converts.",
        },
        "points": 10,
        "order": 2,
    },
    {
        "card_id": "k3",
        "card_type": "knowledge",
        "title": "The Discovery Call — Make Them Sell Themselves",
        "content": "A discovery call is not a pitch. It's a structured conversation designed to understand the prospect's problem so deeply that your solution becomes the obvious answer.",
        "details": {
            "explanation": "Discovery call structure:\n1. Set agenda (2 min): 'I want to understand your situation. I'll ask questions. At the end, if there's a fit, I'll share how we can help.'\n2. Understand current state (10 min): 'Walk me through how you handle X today.'\n3. Find the pain (10 min): 'What's most frustrating about that?' 'What does that cost you?'\n4. Quantify impact (5 min): 'How often does this happen? What's the business impact?'\n5. Explore desired state (5 min): 'What would the ideal solution look like?'\n6. Bridge (5 min): Connect their desired state to your solution.",
            "example": "Bad discovery: 'Let me tell you about our platform...'\nGood discovery: 'Before I share anything, I want to make sure this is relevant to you. Tell me about your current onboarding process.'\n\nThe prospect talks for 25 of 30 minutes. By the end, they've articulated their own pain and desired outcome. Your solution is the natural conclusion — not a pitch.",
            "whyItMatters": "Salespeople who listen more than they talk close 43% more deals (Gong.io research on 25,000+ sales calls).",
        },
        "points": 10,
        "order": 3,
    },
    {
        "card_id": "a1",
        "card_type": "action",
        "title": "Script Your Discovery Call",
        "content": "Write a 7-question discovery call script for a product or service you sell (or want to sell). Each question must reveal a different dimension: current state, pain, impact, timeline, or desired outcome.",
        "details": {
            "timeLimit": "20 minutes",
            "expectedOutput": "7 discovery questions with labels (Current State / Pain / Impact / Timeline / Desired Outcome).\nFor each: the question + the information it reveals + the follow-up if they give a vague answer.",
            "instructorTip": "Avoid yes/no questions. Start every question with: Tell me, Walk me through, What, How, or Why.\nBest question in sales: 'What's been the impact of that on the business?'\nIt quantifies pain in their own words — which is more powerful than any stat you could cite.",
        },
        "points": 20,
        "order": 4,
    },
    {
        "card_id": "q1",
        "card_type": "quiz",
        "title": "BANT Quiz",
        "content": "A prospect says they love your product but need to 'check with the team' before deciding. Which BANT element is missing?",
        "details": {
            "options": ["Budget", "Authority", "Need", "Timeline"],
            "correctAnswer": 1,
            "explanation": "Authority is missing — they cannot make the decision alone. Next step: 'Who else is involved in this decision? Can I join a call with them to answer questions directly?' Getting to the decision-maker is critical. Without authority, no matter how well they like the product, they cannot say yes.",
        },
        "points": 15,
        "order": 5,
    },
    {
        "card_id": "k4",
        "card_type": "knowledge",
        "title": "The 5 Objections and How to Handle Them",
        "content": "There are only 5 real sales objections. Everything a prospect says is a variation of one of them. Know the response to each and no objection will catch you off guard.",
        "details": {
            "explanation": "1. Price: 'It's too expensive.'\n→ Reframe as ROI: 'Compared to what? If this saves you $5k/month, the $500 fee is 10% of what you get back.'\n\n2. Timing: 'Not right now.'\n→ Uncover the real reason: 'What would need to be true for the timing to be right?'\n\n3. Need: 'We don't really need this.'\n→ Revisit pain: 'You mentioned X costs you Y hours/week. At what point does that become a priority?'\n\n4. Trust: 'I've never heard of you.'\n→ Proof: case studies, testimonials, free trial, guarantee.\n\n5. Competition: 'We're already using X.'\n→ Differentiate: 'What do you wish X did differently?'",
            "example": "Prospect: 'Your price is higher than what we pay now.'\nWeak: 'Yes, but we have better features.'\nStrong: 'That makes sense. What are you paying now? And what's the cost of the problem you're trying to solve — in hours, revenue, or stress? Let's see if the math works out.'\n\nMake the prospect do the math. Their numbers are more convincing than yours.",
            "whyItMatters": "Objections are not rejections. They're requests for more information or reassurance. A salesperson who panics at objections loses deals a confident one would close.",
        },
        "points": 10,
        "order": 6,
    },
    {
        "card_id": "q2",
        "card_type": "quiz",
        "title": "Objection Handling Quiz",
        "content": "A prospect says: 'We need to think about it.' What is the most effective response?",
        "details": {
            "options": [
                "'Of course, take all the time you need.'",
                "'What specifically do you need to think about? I want to make sure you have all the information.'",
                "'This offer expires at the end of the week.'",
                "'Most of our customers felt the same way before they signed up.'",
            ],
            "correctAnswer": 1,
            "explanation": "'Think about it' is not a real objection — it's a placeholder for an unexpressed concern. Option B uncovers the real issue. Option A loses the deal by going dark. Option C is pressure and damages trust. Option D (feel-felt-found) can work but doesn't diagnose the real concern first.",
        },
        "points": 15,
        "order": 7,
    },
    {
        "card_id": "d1",
        "card_type": "discussion",
        "title": "A Sale That Got Away",
        "content": "Describe a time you tried to sell something — a product, a service, an idea, or yourself in an interview — and it didn't work. Looking back with what you know now: what went wrong? Which step broke down?",
        "details": {
            "discussionGoal": "Sales failures are more instructive than successes. Analyzing a real loss through a structured framework builds intuition faster than any hypothetical.",
            "followUp": "What's one sale you have coming up in the next 30 days (a client pitch, a job interview, a negotiation)? Which of the 5 objections are you most likely to face? How will you handle it?",
        },
        "points": 15,
        "order": 8,
    },
    {
        "card_id": "a2",
        "card_type": "action",
        "title": "Role-Play an Objection",
        "content": "Choose the objection you fear most. Write both sides of a sales conversation: the prospect's objection (with a realistic follow-up pushback) and your ideal response. The conversation should be at least 6 exchanges.",
        "details": {
            "timeLimit": "25 minutes",
            "expectedOutput": "A written dialogue: Prospect / Salesperson alternating for 6+ exchanges.\nThe objection must escalate once (prospect pushes back after first response).\nYour final close: a specific next step, not 'let me know if you have questions.'",
            "instructorTip": "The best close after handling an objection: 'Does that address your concern? What would you need to see to feel confident moving forward?'\n\nAlways end with a question that moves forward. Statements close nothing.",
        },
        "points": 25,
        "order": 9,
    },
    {
        "card_id": "p1",
        "card_type": "power",
        "title": "Live Objection Drill",
        "content": "Play this card for a real-time challenge: another learner fires 3 back-to-back objections at you for your product. You handle each in under 30 seconds. Then swap.",
        "details": {
            "usageRule": "Post your product/service in the discussion. Another learner replies with 3 realistic objections rapid-fire. You respond to each within 30 seconds (time yourself). Rate each other's responses: too weak, too pushy, or just right.",
            "learningEffect": "Speed builds confidence. Objection responses that feel natural under time pressure become automatic in real sales calls. Pressure training outperforms script memorization.",
        },
        "points": 0,
        "order": 10,
    },
]


class Command(BaseCommand):
    help = "Seed: Sales Fundamentals"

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

        ar_file = Path(__file__).parent / "seed_c28_ar.json"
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
