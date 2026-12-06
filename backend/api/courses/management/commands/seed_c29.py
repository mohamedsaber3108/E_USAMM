from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.utils import timezone
from api.courses.models import CourseCategory, Course, Card

User = get_user_model()
COURSE = {
    "title": "Critical Thinking & Problem Solving",
    "slug": "critical-thinking-problem-solving",
    "subtitle": "Think Clearer, Decide Faster, Solve Smarter",
    "description": "Most people react to problems. Critical thinkers analyze them. This course teaches structured thinking frameworks, cognitive bias recognition, logical reasoning, and systematic problem-solving methods used by consultants, analysts, and top decision-makers.",
    "category_slug": "leadership",
    "difficulty": "intermediate",
    "pricing_type": "one_time",
    "price": "49.00",
    "duration_hours": 6,
    "age_group": "18+",
    "language": "en",
    "learning_outcomes": [
        "Identify and overcome the 7 most common cognitive biases",
        "Apply first-principles thinking to any problem",
        "Use the MECE framework to structure complex problems",
        "Make better decisions under uncertainty",
        "Communicate your reasoning clearly to any audience",
    ],
    "status": "published",
    "is_featured": False,
}
CARDS = [
    {
        "card_id": "k1",
        "card_type": "knowledge",
        "title": "First Principles Thinking",
        "content": "First principles thinking means breaking a problem down to its fundamental truths and reasoning up from there — rather than reasoning by analogy.",
        "details": {
            "explanation": "Reasoning by analogy: 'This is how everyone does it.'\nFirst principles: 'WHY is it done this way? What are the actual constraints?'\n\nSteps:\n1. Identify the problem\n2. List all assumptions\n3. Question each assumption: is this actually true?\n4. Rebuild from what's verified true\n\nElon Musk applied this to rocket costs. Industry assumption: rockets cost $65M. First principles: what do the raw materials actually cost? $2M. The assumption was wrong — they were paying for tradition, not physics.",
            "example": "Battery assumption: 'Batteries cost $600/kWh — that's just the price.'\nFirst principles: what are the component materials? Cobalt, nickel, aluminum, carbon. Market price? ~$80/kWh.\nConclusion: the $600 price was based on historical manufacturing inefficiency, not fundamental limits.\nTesla Gigafactory brought the cost to under $100/kWh.",
            "whyItMatters": "Analogy thinking produces incremental improvement. First-principles thinking produces transformation. Every major innovation in history broke from analogy and rebuilt from fundamentals.",
        },
        "points": 10,
        "order": 1,
        "is_preview": True,
    },
    {
        "card_id": "k2",
        "card_type": "knowledge",
        "title": "The 7 Cognitive Biases That Kill Good Thinking",
        "content": "Your brain takes shortcuts. Some are useful — most lead to systematically wrong decisions. Knowing these biases is the first step to thinking more clearly.",
        "details": {
            "explanation": "1. Confirmation bias: seeking info that confirms what you already believe\n2. Sunk cost fallacy: continuing because of past investment, not future value\n3. Availability heuristic: judging probability by how easily examples come to mind\n4. Anchoring: over-relying on the first number you hear\n5. Dunning-Kruger: the less you know, the more confident you feel\n6. Survivorship bias: learning only from successes, ignoring failures\n7. Bandwagon effect: believing something because many people do",
            "example": "Survivorship bias in business:\nWe study successful startups and look for patterns. But we're ignoring the thousands of failed startups with the SAME patterns.\n\nA VC who invested in 100 companies, 95 of which failed, could generate 5 success stories that all share the same founder traits — by pure luck. We write books about those 5.",
            "whyItMatters": "Daniel Kahneman (Nobel Prize): cognitive biases affect everyone — including experts. The only defense is knowing they exist and building processes that account for them.",
        },
        "points": 10,
        "order": 2,
    },
    {
        "card_id": "k3",
        "card_type": "knowledge",
        "title": "MECE — Structure Any Problem",
        "content": "MECE (Mutually Exclusive, Collectively Exhaustive) is McKinsey's framework for breaking down complex problems. It ensures no overlap and no gaps in your analysis.",
        "details": {
            "explanation": "Mutually Exclusive: categories don't overlap. No item fits in two buckets.\nCollectively Exhaustive: categories cover everything. No item is left out.\n\nMECE issue tree:\n1. Define the problem\n2. Break into 2-4 sub-problems (mutually exclusive)\n3. Each sub-problem breaks into 2-4 sub-sub-problems\n4. Continue until you reach actionable items\n5. Solve each leaf — the tree solution solves the root",
            "example": "Problem: 'Our revenue dropped 20%.'\nNon-MECE: 'Bad marketing, bad product, bad economy' (overlap, incomplete)\n\nMECE:\nRevenue = Volume × Price\nVolume drop:\n  - Fewer new customers (acquisition problem)\n  - More churn (retention problem)\nPrice drop:\n  - Discounting (sales problem)\n  - Mix shift (product problem)\n\nNow you can diagnose each branch independently.",
            "whyItMatters": "Without MECE, complex problems feel overwhelming because they're unstructured. MECE converts chaos into a tree you can climb. McKinsey, BCG, and Bain use it on every engagement.",
        },
        "points": 10,
        "order": 3,
    },
    {
        "card_id": "a1",
        "card_type": "action",
        "title": "Apply First Principles to a Belief",
        "content": "Pick one belief you hold about your industry, career, or business — something you've accepted as true without questioning. Apply first-principles thinking: what assumptions does this belief rely on? Which of those assumptions are actually true?",
        "details": {
            "timeLimit": "20 minutes",
            "expectedOutput": "The belief stated clearly.\nList of 4-6 assumptions it depends on.\nFor each assumption: is it verified true, probably true, or unexamined?\nConclusion: does the belief hold up? What changes if one assumption is wrong?",
            "instructorTip": "Good candidates: 'I need X years of experience before I can charge premium rates.' 'Social media is essential for my business.' 'I need a degree to get this job.'\n\nBreak each down: what would need to be true for this to be a fact vs. a tradition?",
        },
        "points": 20,
        "order": 4,
    },
    {
        "card_id": "q1",
        "card_type": "quiz",
        "title": "Cognitive Bias Quiz",
        "content": "A startup founder continues investing in a failing product because 'we've already spent $500k on it.' Which bias is this?",
        "details": {
            "options": [
                "Confirmation bias",
                "Sunk cost fallacy",
                "Availability heuristic",
                "Dunning-Kruger effect",
            ],
            "correctAnswer": 1,
            "explanation": "Sunk cost fallacy: continuing based on past investment rather than future expected value. The $500k is gone regardless. The only relevant question is: 'Given current data, should we continue?' Past spending should not influence that decision.",
        },
        "points": 15,
        "order": 5,
    },
    {
        "card_id": "k4",
        "card_type": "knowledge",
        "title": "Decision Making Under Uncertainty",
        "content": "You will never have perfect information. Great decision-makers don't wait for certainty — they build frameworks for making good decisions with incomplete data.",
        "details": {
            "explanation": "Decision quality vs decision outcome:\nA good decision can have a bad outcome (bad luck).\nA bad decision can have a good outcome (good luck).\nJudge the process, not the result.\n\nExpected value thinking:\nEV = (probability of outcome A × value of A) + (probability of outcome B × value of B)\n\nReversibility test:\n- Reversible decision: decide fast, learn, adjust\n- Irreversible decision: slow down, gather data, think harder\n\nPre-mortem: before deciding, imagine it's 1 year later and the decision failed. What went wrong? Fix those risks now.",
            "example": "Amazon's Jeff Bezos: 'Most decisions should be made with around 70% of the information you wish you had. If you wait for 90%, in most cases, you're slow.'\n\nBut for irreversible decisions (culture, architecture, partnerships): take the time.",
            "whyItMatters": "Decision fatigue is real — the quality of decisions decreases as the number increases. Pre-deciding rules, using frameworks, and categorizing decisions saves cognitive resources for what matters.",
        },
        "points": 10,
        "order": 6,
    },
    {
        "card_id": "q2",
        "card_type": "quiz",
        "title": "MECE Quiz",
        "content": "You're categorizing website traffic sources. Which option is MECE?",
        "details": {
            "options": [
                "Organic, Paid, Social, Google",
                "Direct, Referral, Organic Search, Paid Search, Social, Email",
                "Google, Facebook, Twitter, Everything else",
                "Online, Offline, Digital",
            ],
            "correctAnswer": 1,
            "explanation": "Option B is MECE: each source is distinct (mutually exclusive) and together they cover all possible traffic sources (collectively exhaustive). Option A has overlap (Google is a subset of Paid and Organic). Option C has overlap (Google could be paid or organic). Option D: 'Online' and 'Digital' overlap significantly.",
        },
        "points": 15,
        "order": 7,
    },
    {
        "card_id": "d1",
        "card_type": "discussion",
        "title": "A Decision You'd Make Differently",
        "content": "Describe a significant decision you made — in work, business, or life — that didn't go as expected. Apply what you've learned: which cognitive bias influenced it? What information were you missing? How would you apply the pre-mortem technique to it today?",
        "details": {
            "discussionGoal": "Analyzing past decisions with new frameworks builds judgment faster than any hypothetical case study. The goal is not to feel regret but to extract maximum learning.",
            "followUp": "What is the biggest decision you're facing in the next 90 days? Is it reversible or irreversible? What's the minimum information you need to make a good decision?",
        },
        "points": 15,
        "order": 8,
    },
    {
        "card_id": "a2",
        "card_type": "action",
        "title": "Build a MECE Problem Tree",
        "content": "Choose a real problem you're facing (in business, work, or life). Build a full MECE issue tree breaking it into root causes. Minimum 3 levels deep. At least 8 leaf nodes.",
        "details": {
            "timeLimit": "30 minutes",
            "expectedOutput": "A visual tree (diagram or indented list).\nRoot problem at the top.\nLevel 1: 2-3 MECE categories\nLevel 2: each category broken into 2-3 sub-issues\nLevel 3: actionable diagnostics or solutions\nLabel each split: is it MECE? Any overlaps?",
            "instructorTip": "Use a simple format: Problem → [Branch A, Branch B] → [A1, A2] → [A1a, A1b]\n\nFor each split, ask: 'Are these truly separate? Do they cover ALL possibilities?'\n\nThe most common error: splitting by solution instead of by cause. Diagnose first, solve second.",
        },
        "points": 25,
        "order": 9,
    },
    {
        "card_id": "p1",
        "card_type": "power",
        "title": "Bias Detector",
        "content": "Play this card to sharpen your bias radar: post a real headline, business decision, or argument you've read recently. Others identify every cognitive bias present. Most biases spotted wins.",
        "details": {
            "usageRule": "Post a real piece of reasoning (news article excerpt, business case, argument). Others reply listing every bias they can identify with evidence. The post author confirms or challenges each identification.",
            "learningEffect": "Detecting biases in others' reasoning is the fastest path to detecting them in your own. Once you see confirmation bias in a political article, you start noticing it in your own thinking.",
        },
        "points": 0,
        "order": 10,
    },
]


class Command(BaseCommand):
    help = "Seed: Critical Thinking & Problem Solving"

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

        ar_file = Path(__file__).parent / "seed_c29_ar.json"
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
