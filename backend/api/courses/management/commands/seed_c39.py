from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.utils import timezone
from api.courses.models import CourseCategory, Course, Card

User = get_user_model()
COURSE = {
    "title": "Email Marketing Automation",
    "slug": "email-marketing-automation",
    "subtitle": "Build Sequences That Sell While You Sleep",
    "description": "Email has a 4200% ROI. But most email marketing is manual, inconsistent, and untargeted. This course teaches you to build automated sequences that welcome, nurture, and convert subscribers on autopilot — using segmentation, triggers, and proven templates.",
    "category_slug": "digital-marketing",
    "difficulty": "intermediate",
    "pricing_type": "one_time",
    "price": "44.00",
    "duration_hours": 6,
    "age_group": "18+",
    "language": "en",
    "learning_outcomes": [
        "Build a lead magnet that grows your list with the right people",
        "Write a 5-email welcome sequence that converts subscribers to buyers",
        "Segment your list to send the right message to the right person",
        "Set up behavioral triggers that fire emails based on actions",
        "Measure open rates, click rates, and revenue per subscriber",
    ],
    "status": "published",
    "is_featured": False,
}
CARDS = [
    {
        "card_id": "k1",
        "card_type": "knowledge",
        "title": "Why Email Beats Every Other Channel",
        "content": "Email has a $42 return for every $1 spent. You own the list — no algorithm can take your audience away. It is the most valuable digital asset in any business.",
        "details": {
            "explanation": "Comparison:\nSocial media reach: 2-6% of followers see any post. Algorithm controls it.\nEmail open rate: 20-40% average. You control delivery.\nPaid ads: stop paying, traffic stops.\nEmail: list keeps working as long as you send.\n\nThe owned media advantage:\n- No platform risk\n- Direct line to inbox\n- Personalization at scale\n- Automation multiplies your effort",
            "example": "A business with 10,000 email subscribers and a 25% open rate reaches 2,500 people per email. A business with 100,000 Instagram followers and 3% reach reaches 3,000 people. Same reach — but the email list is owned. The Instagram following can disappear if the algorithm changes.",
            "whyItMatters": "Every business that has built significant revenue online has email at its core. It is the channel you build other channels toward.",
        },
        "points": 10,
        "order": 1,
        "is_preview": True,
    },
    {
        "card_id": "k2",
        "card_type": "knowledge",
        "title": "The Welcome Sequence — Your First Impression at Scale",
        "content": "The welcome sequence is the most important automation you will build. New subscribers are at peak interest — a great welcome sequence converts them before that interest fades.",
        "details": {
            "explanation": "5-email welcome sequence structure:\n\nEmail 1 (Instant): Deliver what you promised. Welcome. Set expectations for future emails.\n\nEmail 2 (Day 2): Your origin story. Why you do what you do. Build the human connection.\n\nEmail 3 (Day 4): Your best free content. Most valuable thing you know. Establish expertise.\n\nEmail 4 (Day 6): A case study or transformation story. Social proof. Show what is possible.\n\nEmail 5 (Day 8): Soft offer. Introduce your product/service. Not a hard sell — an invitation.",
            "example": "Conversion benchmark: a well-written 5-email welcome sequence converts 3-8% of new subscribers to buyers within 8 days. On a list growing by 200 subscribers/month, that is 6-16 sales per month — on autopilot, forever.",
            "whyItMatters": "Most businesses send a single welcome email and go quiet for weeks. The welcome sequence fills the gap between signup and trust — the most critical period in any subscriber relationship.",
        },
        "points": 10,
        "order": 2,
    },
    {
        "card_id": "k3",
        "card_type": "knowledge",
        "title": "Segmentation — Send the Right Message to the Right Person",
        "content": "The opposite of segmentation is spam. Sending every email to every subscriber destroys open rates, increases unsubscribes, and annoys your best customers.",
        "details": {
            "explanation": "Segmentation dimensions:\n\nBehavioral:\n- Has purchased / has not purchased\n- Opened last 5 emails / has not opened in 90 days\n- Clicked specific link / did not click\n\nDemographic:\n- Location, industry, role\n\nPsychographic:\n- Interests (based on content they engaged with)\n\nStage:\n- New subscriber / active buyer / at-risk / churned\n\nTrigger-based:\n- Abandoned cart → send reminder sequence\n- Viewed pricing page → send ROI-focused email\n- Downloaded specific lead magnet → send relevant content",
            "example": "Wrong: 'New course on Python — send to all 10,000 subscribers.'\nRight: 'Send to segment: interested in programming (clicked Python content) AND has not purchased a technical course.'\n\nResult: 4x higher open rate, 6x higher click rate, fewer unsubscribes, more revenue.",
            "whyItMatters": "Mailchimp data: segmented campaigns get 14.31% higher open rates and 100.95% higher clicks. Segmentation is not optional for serious email marketing.",
        },
        "points": 10,
        "order": 3,
    },
    {
        "card_id": "a1",
        "card_type": "action",
        "title": "Write Your Welcome Sequence",
        "content": "Write 3 of the 5 welcome emails (Emails 1, 3, and 5). For each: subject line, preview text, and full body. Email 5 must include a clear offer with a specific CTA.",
        "details": {
            "timeLimit": "35 minutes",
            "expectedOutput": "3 complete emails with: Subject line, Preview text (50 chars), Body (150-300 words each).\nEmail 1: welcome + deliver promise + what to expect.\nEmail 3: your single best insight/framework/tool.\nEmail 5: your offer with a soft, value-based CTA.",
            "instructorTip": "Subject line formula for Email 1: 'Here is what you asked for + one teaser.' Example: 'Your SEO checklist is inside (+ something most people miss)'\nEmail 5 CTA: 'If you want to go deeper, [product] is how I help people [specific outcome]. [Link].' — not 'BUY NOW.'",
        },
        "points": 20,
        "order": 4,
    },
    {
        "card_id": "q1",
        "card_type": "quiz",
        "title": "Segmentation Quiz",
        "content": "A subscriber has not opened any of your last 10 emails. What is the BEST action?",
        "details": {
            "options": [
                "Continue sending regular emails — they might open eventually",
                "Unsubscribe them immediately to clean the list",
                "Send a re-engagement sequence asking if they still want to hear from you",
                "Increase email frequency to get their attention",
            ],
            "correctAnswer": 2,
            "explanation": "A re-engagement sequence: 'Are you still interested?' + one final value email + 'Last chance before I remove you.' People who re-engage become active subscribers. People who do not are safely removed. This protects deliverability and list health.",
        },
        "points": 15,
        "order": 5,
    },
    {
        "card_id": "k4",
        "card_type": "knowledge",
        "title": "Email Metrics — What to Measure and What to Ignore",
        "content": "Vanity metrics (list size, open rate) feel good but do not pay bills. Revenue per subscriber and conversion rate do.",
        "details": {
            "explanation": "Track these:\nOpen rate: 20-30% = healthy. Below 15% = deliverability problem.\nClick rate: 2-5% = average. 5%+ = strong.\nConversion rate: clicks that become purchases.\nRevenue per subscriber (RPS): total email revenue / list size. Track monthly.\nUnsubscribe rate: below 0.5% per email = healthy.\n\nIgnore (mostly):\nList size — a 1,000-person engaged list beats a 50,000-person cold list.\nTotal opens — absolute numbers without rate context are meaningless.\n\nA/B test priority:\n1. Subject line (highest impact)\n2. Send time\n3. CTA copy\n4. Email length",
            "example": "Two businesses: A has 50,000 subscribers, $0.20 RPS = $10,000 revenue.\nB has 5,000 subscribers, $3.00 RPS = $15,000 revenue.\n\nB earns more with 10x fewer subscribers. Quality and engagement beat size.",
            "whyItMatters": "Optimizing vanity metrics wastes resources. Optimizing RPS builds a sustainable email revenue engine.",
        },
        "points": 10,
        "order": 6,
    },
    {
        "card_id": "q2",
        "card_type": "quiz",
        "title": "Email Metrics Quiz",
        "content": "Your email campaign had a 45% open rate but only a 0.5% click rate. What does this indicate?",
        "details": {
            "options": [
                "Excellent performance — high open rate means success",
                "The subject line worked but the email body or CTA failed to motivate clicks",
                "Deliverability is poor",
                "The list is too large",
            ],
            "correctAnswer": 1,
            "explanation": "45% open rate is outstanding — the subject line nailed it. But 0.5% click rate means the body copy, offer, or CTA failed to deliver on the subject line's promise. The gap between open rate and click rate reveals exactly where in the email the reader disengages.",
        },
        "points": 15,
        "order": 7,
    },
    {
        "card_id": "d1",
        "card_type": "discussion",
        "title": "The Email That Made You Buy",
        "content": "Think of the last time you bought something because of an email. What specifically made you click? Subject line? Timing? The offer? Social proof? Was it the first email from that sender or part of a sequence?",
        "details": {
            "discussionGoal": "You are on someone's email list right now. Analyzing what moved you to action is the fastest way to understand what moves your subscribers to action.",
            "followUp": "What is the current state of your email list? If you have one: what is your open rate? If you do not: what is stopping you from starting? What would your lead magnet be?",
        },
        "points": 15,
        "order": 8,
    },
    {
        "card_id": "a2",
        "card_type": "action",
        "title": "Design a Behavioral Trigger Automation",
        "content": "Design an automated email flow triggered by ONE behavior: a subscriber clicking a link about a specific topic. Map the 3-email sequence that follows: what is each email, when does it send, and what is the goal?",
        "details": {
            "timeLimit": "20 minutes",
            "expectedOutput": "Trigger: the specific link click that starts the flow.\nEmail 1 (same day): subject, goal, key content point.\nEmail 2 (2 days later): subject, goal, key content point.\nEmail 3 (5 days later): subject, goal, offer or CTA.\nFor each: which segment does this target?",
            "instructorTip": "Example trigger: subscriber clicks a link about 'scaling a freelance business.' Follow-up sequence: Day 0 — your best freelance scaling resource. Day 2 — a story about someone who scaled. Day 5 — your coaching offer for freelancers wanting to scale. The behavior told you what they want. The sequence delivers it.",
        },
        "points": 25,
        "order": 9,
    },
    {
        "card_id": "p1",
        "card_type": "power",
        "title": "Subject Line Battle",
        "content": "Play this card for the highest-impact email optimization: write 5 subject lines for the same email. Others vote on which they would open. Highest vote wins. Winner explains the psychology behind their best subject line.",
        "details": {
            "usageRule": "Post the email topic and 5 subject line variations. Others vote with a number (1-5). Explain your winner: which psychological trigger did it use — curiosity, specificity, urgency, personalization, or benefit?",
            "learningEffect": "Subject lines have the highest leverage of any email element. A 10% open rate improvement across a 10,000-person list = 1,000 more readers per email. Writing subject lines under competitive pressure builds this skill faster than any course.",
        },
        "points": 0,
        "order": 10,
    },
]


class Command(BaseCommand):
    help = "Seed: Email Marketing Automation"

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

        ar_file = Path(__file__).parent / "seed_c39_ar.json"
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
