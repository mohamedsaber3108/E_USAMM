from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.utils import timezone
from api.courses.models import CourseCategory, Course, Card

User = get_user_model()
COURSE = {
    "title": "Emotional Resilience",
    "slug": "emotional-resilience",
    "subtitle": "Recover Faster, Feel Steadier, Adapt to Anything",
    "description": "Resilience is not toughness — it is the ability to recover, adapt, and grow through adversity. This course teaches evidence-based techniques from positive psychology and neuroscience to regulate emotions under pressure and bounce back stronger.",
    "category_slug": "communication",
    "difficulty": "beginner",
    "pricing_type": "free",
    "price": "0.00",
    "duration_hours": 4,
    "age_group": "16+",
    "language": "en",
    "learning_outcomes": [
        "Understand the neuroscience of stress and emotional regulation",
        "Use the STOP technique to interrupt automatic reactions",
        "Build a personal stress response toolkit",
        "Reframe adversity using cognitive restructuring",
        "Develop post-traumatic growth from hard experiences",
    ],
    "status": "published",
    "is_featured": False,
}
CARDS = [
    {
        "card_id": "k1",
        "card_type": "knowledge",
        "title": "Stress Is Not the Enemy",
        "content": "Your stress response evolved to save your life. The problem is not stress — it is unmanaged stress. Understanding it is the first step to working with it.",
        "details": {
            "explanation": "Acute stress (short-term): sharpens focus, boosts performance, mobilizes energy. Athletes use this.\nChronic stress (long-term): damages health, impairs memory, weakens immune system.\n\nThe stress response (cortisol + adrenaline):\n- Heart rate increases\n- Blood diverts to muscles\n- Prefrontal cortex (reasoning) goes partially offline\n- Amygdala (threat detection) takes over\n\nThe reframe: a pounding heart before a presentation is your body preparing you to perform — not a sign you are failing.",
            "example": "Stanford study (Keller et al.): people who believed stress was harmful had 43% increased mortality risk. People who believed stress was helpful had NO increased risk — even at the same stress level.\n\nYour belief about stress matters as much as the stress itself.",
            "whyItMatters": "Trying to eliminate stress is a losing battle. Learning to use it is a superpower.",
        },
        "points": 10,
        "order": 1,
        "is_preview": True,
    },
    {
        "card_id": "k2",
        "card_type": "knowledge",
        "title": "The STOP Technique",
        "content": "Between stimulus and response there is a space. STOP gives you that space — interrupting automatic reactions before they become regrettable actions.",
        "details": {
            "explanation": "S — Stop: pause. Do not react immediately.\nT — Take a breath: one slow, deep breath. This activates the parasympathetic nervous system.\nO — Observe: what am I feeling? What thoughts are arising? What does my body feel?\nP — Proceed: respond intentionally, not reactively.\n\nThe science: a slow exhale activates the vagus nerve, reducing cortisol within seconds. This is not mystical — it is physiology.",
            "example": "Your manager sends a critical email on a Friday. Old response: fire back immediately with a defensive reply.\n\nWith STOP:\nS: close the email. Do not type.\nT: inhale 4 counts, exhale 6 counts. Once.\nO: I feel defensive. My first draft would escalate this.\nP: reply Monday with a clear, calm response after sleeping on it.\n\nOne technique. Relationship preserved. Weekend saved.",
            "whyItMatters": "The most costly professional decisions are made in emotional reactivity. STOP is a micro-intervention with outsized returns.",
        },
        "points": 10,
        "order": 2,
    },
    {
        "card_id": "k3",
        "card_type": "knowledge",
        "title": "Cognitive Restructuring — Challenge the Story",
        "content": "Emotions follow thoughts. Thoughts are often distorted. Cognitive restructuring examines the automatic story your mind tells and asks: is this actually true?",
        "details": {
            "explanation": "Common cognitive distortions:\n1. Catastrophizing: 'This will ruin everything.'\n2. Mind reading: 'They definitely hate me now.'\n3. All-or-nothing: 'I completely failed.'\n4. Personalization: 'It's all my fault.'\n\nThe restructuring questions:\n- What is the evidence FOR this thought?\n- What is the evidence AGAINST it?\n- What would I say to a friend thinking this?\n- What is the most realistic interpretation?",
            "example": "Thought: 'I made a mistake in the presentation. My career is over.'\n\nEvidence for: I did stumble on slide 7.\nEvidence against: rest of presentation went well. Manager smiled. No one mentioned it.\nRealistic: one stumble in a good presentation. Everyone has had worse. This is not a career event.",
            "whyItMatters": "CBT (Cognitive Behavioral Therapy) — which uses cognitive restructuring — has the strongest evidence base of any psychological intervention for anxiety, depression, and stress resilience.",
        },
        "points": 10,
        "order": 3,
    },
    {
        "card_id": "a1",
        "card_type": "action",
        "title": "Apply STOP to a Real Situation",
        "content": "Think of a recent situation where you reacted emotionally in a way you regret. Replay it using the STOP technique. Write what you would do differently at each of the 4 steps.",
        "details": {
            "timeLimit": "15 minutes",
            "expectedOutput": "The situation described in 2 sentences.\nWhat you actually did.\nS: what you would stop doing.\nT: the breath you would take.\nO: what you would observe (feeling, thought, body).\nP: the intentional response you would give instead.",
            "instructorTip": "Choose a real situation — not a hypothetical. Embarrassing is fine. The more emotionally charged, the more valuable the exercise. You are building the STOP muscle for future high-stakes moments.",
        },
        "points": 20,
        "order": 4,
    },
    {
        "card_id": "q1",
        "card_type": "quiz",
        "title": "Stress Response Quiz",
        "content": "A slow, extended exhale (longer than inhale) activates the parasympathetic nervous system. What is the practical effect of this?",
        "details": {
            "options": [
                "Increases heart rate and alertness",
                "Reduces cortisol and activates the calm response",
                "Improves memory formation",
                "Increases blood pressure",
            ],
            "correctAnswer": 1,
            "explanation": "The extended exhale activates the vagus nerve, which triggers the parasympathetic (rest-and-digest) system, reducing cortisol and heart rate. This is why 4-count inhale / 6-count exhale breathing is used by Navy SEALs, athletes, and therapists as an immediate stress response tool.",
        },
        "points": 15,
        "order": 5,
    },
    {
        "card_id": "k4",
        "card_type": "knowledge",
        "title": "Post-Traumatic Growth",
        "content": "Not all adversity leaves scars. Research shows that many people emerge from difficult experiences with greater strength, perspective, and meaning — a phenomenon called post-traumatic growth.",
        "details": {
            "explanation": "Post-traumatic growth (PTG) was defined by psychologists Tedeschi and Calhoun. It occurs in 5 domains:\n1. Personal strength: 'I am stronger than I thought.'\n2. New possibilities: 'This opened a door I never would have found.'\n3. Relating to others: deeper empathy and connection.\n4. Appreciation of life: gratitude for what remained.\n5. Spiritual/existential change: new sense of meaning.\n\nPTG does not deny the pain. It exists alongside it.",
            "example": "Viktor Frankl survived Nazi concentration camps. He wrote that those who found meaning in their suffering were more likely to survive than those who did not. His book Man's Search for Meaning became one of the most influential books of the 20th century.\n\nThe lesson: meaning does not remove suffering. It transforms it.",
            "whyItMatters": "Resilience is not returning to baseline. For many, adversity becomes the turning point. Building a framework for extracting meaning from difficulty converts suffering into fuel.",
        },
        "points": 10,
        "order": 6,
    },
    {
        "card_id": "q2",
        "card_type": "quiz",
        "title": "Cognitive Distortion Quiz",
        "content": "After not getting a promotion, someone thinks: 'I am a complete failure. I will never succeed at anything.' Which cognitive distortion is this?",
        "details": {
            "options": [
                "Mind reading",
                "Personalization",
                "All-or-nothing thinking and catastrophizing",
                "Availability heuristic",
            ],
            "correctAnswer": 2,
            "explanation": "Two distortions: all-or-nothing ('complete failure' — no middle ground) and catastrophizing ('never succeed at anything' — permanent, global). The reality: not getting one promotion is a single event, not a verdict on an entire life or career.",
        },
        "points": 15,
        "order": 7,
    },
    {
        "card_id": "d1",
        "card_type": "discussion",
        "title": "Your Hardest Bounce-Back",
        "content": "Describe a time you faced genuine adversity — professionally or personally — and eventually came back from it. What helped? What made it harder? Looking back, did you grow from it in any of the 5 PTG domains?",
        "details": {
            "discussionGoal": "Resilience stories normalize struggle and demonstrate that recovery is possible. Hearing how others navigated real adversity is more powerful than any framework.",
            "followUp": "What is the most stressful thing in your life right now? Which tool from this course — STOP, cognitive restructuring, or PTG reframing — would help most? How would you apply it this week?",
        },
        "points": 15,
        "order": 8,
    },
    {
        "card_id": "a2",
        "card_type": "action",
        "title": "Build Your Resilience Toolkit",
        "content": "Design a personal resilience toolkit: 3 techniques you commit to using when stress hits. For each: the technique, the trigger situation, and the exact steps you will take.",
        "details": {
            "timeLimit": "20 minutes",
            "expectedOutput": "3 techniques with: name, when you will use it, exact steps. Realistic — these must be things you will actually do under pressure, not aspirational habits.",
            "instructorTip": "Best toolkit elements: one immediate (STOP — seconds), one short-term (journaling, exercise — 20 minutes), one medium-term (talking to someone, taking a day — hours). Covering all time horizons means you have a response at every stage of a stressful event.",
        },
        "points": 25,
        "order": 9,
    },
    {
        "card_id": "p1",
        "card_type": "power",
        "title": "Reframe Challenge",
        "content": "Play this card: post a negative self-talk statement you actually believe. Others apply cognitive restructuring to challenge it — finding evidence against it and offering the realistic alternative.",
        "details": {
            "usageRule": "Post a real negative belief (anonymously if preferred). Others reply with: evidence against it, evidence for it, and the realistic reframe. You then write your updated belief statement.",
            "learningEffect": "We cannot always restructure our own cognitive distortions — we are too close to them. External restructuring shows us the blind spots our mind creates to protect its existing beliefs.",
        },
        "points": 0,
        "order": 10,
    },
]


class Command(BaseCommand):
    help = "Seed: Emotional Resilience"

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

        ar_file = Path(__file__).parent / "seed_c33_ar.json"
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
