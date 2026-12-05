from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.utils import timezone
from api.courses.models import CourseCategory, Course, Card

User = get_user_model()
COURSE = {
    "title": "Customer Success Fundamentals",
    "slug": "customer-success-fundamentals",
    "subtitle": "Turn Customers Into Advocates Who Never Leave",
    "description": "Acquiring a customer costs 5x more than retaining one. Customer Success is the discipline of proactively helping customers achieve their goals — reducing churn, increasing lifetime value, and turning users into vocal advocates. This course teaches the frameworks, metrics, and conversations that make it happen.",
    "category_slug": "entrepreneurship",
    "difficulty": "beginner",
    "pricing_type": "one_time",
    "price": "44.00",
    "duration_hours": 5,
    "age_group": "18+",
    "language": "en",
    "learning_outcomes": [
        "Understand the difference between customer support and customer success",
        "Build an onboarding experience that drives activation",
        "Identify at-risk customers before they churn",
        "Run a QBR that strengthens the relationship",
        "Turn satisfied customers into active referrers",
    ],
    "status": "published",
    "is_featured": False,
}
CARDS = [
    {
        "card_id": "k1",
        "card_type": "knowledge",
        "title": "Support vs Success — A Critical Distinction",
        "content": "Customer support is reactive — it fixes problems. Customer success is proactive — it prevents them and ensures customers achieve their goals.",
        "details": {
            "explanation": "Customer Support:\n- Waits for problems\n- Responds to tickets\n- Measures response time\n- Focused on issue resolution\n\nCustomer Success:\n- Anticipates problems\n- Proactively reaches out\n- Measures health scores and outcomes\n- Focused on customer goals\n\nThe shift: from 'did we fix the problem?' to 'is the customer achieving what they paid for?'",
            "example": "Software company:\nSupport: customer files ticket because they can't export reports.\nSuccess: CS manager notices customer hasn't used the reports feature in 30 days. Proactively schedules a call. Discovers they don't know it exists. Trains them. Customer renews.",
            "whyItMatters": "Bain & Company: a 5% increase in customer retention increases profits by 25–95%. CS is not a cost center — it is the highest-ROI growth lever in a subscription business.",
        },
        "points": 10,
        "order": 1,
        "is_preview": True,
    },
    {
        "card_id": "k2",
        "card_type": "knowledge",
        "title": "Onboarding — The Most Critical 30 Days",
        "content": "The first 30 days determine whether a customer stays forever or churns quietly. Great onboarding drives activation — getting customers to their first value moment as fast as possible.",
        "details": {
            "explanation": "The onboarding goal: time-to-value. How fast does the customer experience the core benefit they paid for?\n\nOnboarding framework:\n1. Welcome: set expectations. What will they achieve in 30 days?\n2. Setup: remove friction from getting started\n3. First win: guide to the ONE feature that delivers core value\n4. Habit formation: help them build usage into their workflow\n5. Expansion: introduce additional features once core is adopted\n\nMistake: overwhelming new customers with every feature immediately. They use none of them.",
            "example": "Slack's onboarding: doesn't show all features. It guides you through one thing: sending a message to a teammate. That's the core value. Everything else waits until the habit is formed.",
            "whyItMatters": "Customers who complete onboarding churn at 5x lower rates than those who don't. Onboarding investment pays back in LTV within weeks.",
        },
        "points": 10,
        "order": 2,
    },
    {
        "card_id": "k3",
        "card_type": "knowledge",
        "title": "Customer Health Score — Predict Churn Before It Happens",
        "content": "A health score is a composite metric that predicts how likely a customer is to renew or churn. Building one turns gut feeling into actionable data.",
        "details": {
            "explanation": "Health score components (weight each based on correlation with retention):\n\nUsage signals (40%):\n- Login frequency\n- Feature adoption %\n- API calls / data volume\n- Team seat usage\n\nEngagement signals (30%):\n- Support ticket sentiment\n- Response to CS outreach\n- NPS score\n- Community participation\n\nRelationship signals (30%):\n- Champion presence and seniority\n- Contract length\n- Expansion history\n- Renewal conversation stage\n\nScore 0-100. <60 = red (at-risk). 60-80 = yellow. >80 = green.",
            "example": "Customer drops from daily logins to weekly. Support tickets spike. Champion goes quiet. Health score drops from 85 to 45 in 3 weeks. CS manager calls. Discovers the champion left the company. New stakeholder introduction prevents churn.",
            "whyItMatters": "Without health scores, churn is a surprise. With them, it is predictable — and preventable. Best-in-class SaaS companies catch 70% of churn risk before renewal conversations.",
        },
        "points": 10,
        "order": 3,
    },
    {
        "card_id": "a1",
        "card_type": "action",
        "title": "Design an Onboarding Checklist",
        "content": "For a product you work with (or invent), design a 7-day onboarding checklist. Each day should have one action that moves the customer closer to their first value moment.",
        "details": {
            "timeLimit": "20 minutes",
            "expectedOutput": "7-day plan with: Day 1-7, one action per day, the goal of the action, and the communication channel (email, in-app, call). Day 1 must happen within the first hour of signup.",
            "instructorTip": "The most powerful Day 1 action is the one that gives the customer a quick win — something they can show their boss or team immediately. What is the smallest version of core value they can achieve in 10 minutes?",
        },
        "points": 20,
        "order": 4,
    },
    {
        "card_id": "q1",
        "card_type": "quiz",
        "title": "Health Score Quiz",
        "content": "A customer's health score drops from 80 to 40 in one month. Their contract renews in 60 days. What should the CS manager do FIRST?",
        "details": {
            "options": [
                "Wait for the renewal call — it's still 60 days away",
                "Send an automated check-in email",
                "Schedule an urgent call to understand what changed",
                "Offer a discount to lock in renewal early",
            ],
            "correctAnswer": 2,
            "explanation": "A 50% health score drop is a crisis signal — not a 'check-in email' situation. The CS manager needs to understand what changed: new stakeholder, product issue, budget cut, competitive threat? Only a call reveals this. Discounts without understanding the problem are expensive and ineffective.",
        },
        "points": 15,
        "order": 5,
    },
    {
        "card_id": "k4",
        "card_type": "knowledge",
        "title": "The QBR — Quarterly Business Review",
        "content": "A QBR is a strategic conversation with your customer's leadership. Done well, it shifts the relationship from vendor to partner and makes renewal a non-event.",
        "details": {
            "explanation": "QBR structure (60 minutes):\n1. Their business update (10 min): what changed in their world? New goals?\n2. Value delivered (15 min): what did they achieve with your product? Use their metrics.\n3. Usage analysis (10 min): what features are driving results? What is underused?\n4. Roadmap preview (10 min): upcoming features relevant to their goals\n5. Joint success plan (15 min): 3 goals for next quarter. Owners on both sides.\n\nRule: Never present your own metrics. Always tie to their business outcomes.",
            "example": "Wrong QBR: 'You sent 50,000 emails this quarter. Your open rate was 24%.'\nRight QBR: 'Based on your goal of growing pipeline by 20%, your email campaigns generated 142 qualified leads — 35% above target. Here is what drove that, and here is what we want to build on next quarter.'",
            "whyItMatters": "Customers who have regular QBRs renew at 30% higher rates than those who do not. The QBR makes renewal a summary of an ongoing conversation, not a surprise ask.",
        },
        "points": 10,
        "order": 6,
    },
    {
        "card_id": "q2",
        "card_type": "quiz",
        "title": "Onboarding Quiz",
        "content": "What is the primary goal of customer onboarding?",
        "details": {
            "options": [
                "Collect customer feedback",
                "Upsell to higher tiers as early as possible",
                "Get the customer to their first value moment as quickly as possible",
                "Introduce every product feature in detail",
            ],
            "correctAnswer": 2,
            "explanation": "Time-to-value is the north star of onboarding. The faster a customer experiences the core benefit they paid for, the stronger the habit and the lower the churn. Feature tours and upsells are secondary — customers need to win first.",
        },
        "points": 15,
        "order": 7,
    },
    {
        "card_id": "d1",
        "card_type": "discussion",
        "title": "The Product You Stopped Using",
        "content": "Name a product or service you signed up for and then stopped using. What caused you to disengage? At what point could a CS manager have intervened to save you? What would they have said?",
        "details": {
            "discussionGoal": "Everyone has churned from something. Analyzing your own churn through the CS lens makes abstract concepts visceral — and builds empathy for the customers you serve.",
            "followUp": "Think about your own product or business. What is the ONE signal that most reliably predicts a customer is about to leave? How are you currently monitoring it?",
        },
        "points": 15,
        "order": 8,
    },
    {
        "card_id": "a2",
        "card_type": "action",
        "title": "Build a Customer Health Score",
        "content": "Design a health score for a SaaS product of your choice. Define 3 categories of signals, assign weights that total 100%, and define red/yellow/green thresholds.",
        "details": {
            "timeLimit": "25 minutes",
            "expectedOutput": "3 signal categories with individual metrics listed.\nWeights assigned to each category (total = 100%).\nScoring method for each signal (e.g., daily login = 10pts, weekly = 5pts, no login = 0pts).\nThresholds: what scores trigger a red/yellow/green label?",
            "instructorTip": "Start with what you know correlates with churn in your context. If you do not have data yet, use logic: customers who do not use the core feature within 30 days churn at much higher rates. Make that weighted heavily.",
        },
        "points": 25,
        "order": 9,
    },
    {
        "card_id": "p1",
        "card_type": "power",
        "title": "Rescue the At-Risk Customer",
        "content": "Play this card for a role-play: another learner plays an at-risk customer (low health score, upcoming renewal, cold recently). You are the CS manager. Run the rescue call. 10 minutes.",
        "details": {
            "usageRule": "Post 'CS Role-Play: ready.' Another learner plays the customer with a backstory (lost champion, budget concerns, competitor evaluation). You run the call: open, discover, address concerns, agree on next steps. Group rates: did this customer renew?",
            "learningEffect": "Rescue calls are the highest-stakes CS skill. Practicing them in a safe environment builds the calm and structure needed to run them effectively under real pressure.",
        },
        "points": 0,
        "order": 10,
    },
]


class Command(BaseCommand):
    help = "Seed: Customer Success Fundamentals"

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

        ar_file = Path(__file__).parent / "seed_c34_ar.json"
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
