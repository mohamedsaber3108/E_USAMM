"""
Management command: seed_courses_batch2
Adds 2 more courses to the database:
  1. Leadership Essentials       (Soft Skills > Leadership)
  2. Public Speaking Confidence  (Soft Skills > Communication)

Usage:
    python manage.py seed_courses_batch2
    python manage.py seed_courses_batch2 --dry-run
"""

from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.utils import timezone

from api.courses.models import CourseCategory, Course, Card

User = get_user_model()


# ============================================================
# COURSE 3 - Leadership Essentials
# ============================================================
COURSE_3 = {
    "title": "Leadership Essentials",
    "slug": "leadership-essentials",
    "subtitle": "Lead People, Drive Results, Build Trust",
    "description": (
        "Leadership is not a title — it's a set of learnable skills. "
        "This course covers the core principles that separate great leaders from managers: "
        "emotional intelligence, delegation, difficult conversations, "
        "and building a culture of ownership and accountability."
    ),
    "category_slug": "leadership",
    "difficulty": "intermediate",
    "pricing_type": "one_time",
    "price": "69.00",
    "duration_hours": 7,
    "age_group": "22+",
    "language": "en",
    "learning_outcomes": [
        "Understand the difference between managing and leading",
        "Give feedback that people actually act on",
        "Delegate effectively without losing control",
        "Handle difficult conversations with confidence",
        "Build a team culture of trust and ownership",
    ],
    "status": "published",
    "is_featured": True,
}

CARDS_COURSE_3 = [
    {
        "card_id": "k1",
        "card_type": "knowledge",
        "title": "Manager vs Leader — The Core Difference",
        "content": "Managers control processes. Leaders influence people. You can be a great manager and a poor leader — or lead without any title at all.",
        "details": {
            "explanation": (
                "Manager mindset: 'How do I complete this task?'\n"
                "Leader mindset: 'How do I grow the people completing this task?'\n\n"
                "The shift: from directing to developing. "
                "A manager tells you what to do. A leader makes you want to do it — "
                "and helps you get better at it."
            ),
            "example": (
                "Two tech leads, same team. Manager A assigns tickets and tracks deadlines. "
                "Manager B does the same — but also runs weekly 1-on-1s, asks 'what's blocking you?' "
                "and advocates for team members' promotions. "
                "In 12 months, Manager B's team has 0 turnover. Manager A lost 3 engineers."
            ),
            "whyItMatters": (
                "Gallup: 70% of team engagement variance is explained by the manager. "
                "People don't leave companies — they leave leaders."
            ),
        },
        "points": 10,
        "order": 1,
        "is_preview": True,
    },
    {
        "card_id": "k2",
        "card_type": "knowledge",
        "title": "The Feedback Formula",
        "content": "Most feedback is either too vague ('great job!') or too brutal ('that was wrong'). Great feedback is specific, behavioral, and forward-looking.",
        "details": {
            "explanation": (
                "Use the SBI Framework:\n"
                "• Situation: 'In yesterday's client call...'\n"
                "• Behavior: '...you interrupted the client twice...'\n"
                "• Impact: '...which made them seem dismissed and they went quiet for the rest of the call.'\n\n"
                "Then ask: 'What do you think happened there?'\n"
                "Then suggest: 'Next time, try letting them finish before responding.'"
            ),
            "example": (
                "Bad feedback: 'You need to communicate better.'\n"
                "SBI feedback: 'In this morning's standup (S), you gave your update without mentioning the blocker from yesterday (B). "
                "The team didn't find out until 2pm, which delayed the whole sprint (I). "
                "Can we agree to flag blockers immediately next time?'"
            ),
            "whyItMatters": (
                "Vague feedback creates confusion. Brutal feedback creates defensiveness. "
                "SBI feedback creates clarity and change."
            ),
        },
        "points": 10,
        "order": 2,
    },
    {
        "card_id": "k3",
        "card_type": "knowledge",
        "title": "Delegation — The Art of Letting Go",
        "content": "Delegation is not about offloading tasks. It's about growing people by giving them ownership — with the right support structure.",
        "details": {
            "explanation": (
                "The Delegation Ladder (6 levels):\n"
                "1. Do it yourself (no delegation)\n"
                "2. Research and report back\n"
                "3. Give me options and a recommendation\n"
                "4. Decide and tell me before you act\n"
                "5. Decide and act, then tell me\n"
                "6. Full ownership — no update needed\n\n"
                "Match the level to the person's experience and the task's risk."
            ),
            "example": (
                "New hire → Level 2-3 (build confidence, catch mistakes early). "
                "Senior team member → Level 5-6 (full ownership, trust established). "
                "Critical client decision → Level 4 regardless of seniority (risk management)."
            ),
            "whyItMatters": (
                "Leaders who can't delegate become bottlenecks. "
                "Their teams stop growing. The leader burns out. "
                "Delegation is the only way to scale your impact beyond your own hours."
            ),
        },
        "points": 10,
        "order": 3,
    },
    {
        "card_id": "a1",
        "card_type": "action",
        "title": "Write a Real SBI Feedback",
        "content": "Think of a recent situation where someone on your team (or a peer) did something that could be improved. Write the feedback using the SBI framework.",
        "details": {
            "timeLimit": "15 minutes",
            "expectedOutput": (
                "A written SBI feedback message — ready to deliver. "
                "Situation, Behavior, Impact clearly labeled. "
                "Include the question you'd ask after ('What do you think?') "
                "and the suggestion for next time."
            ),
            "instructorTip": (
                "If you can't think of a real example, use this: "
                "A colleague sent an unfinished report to a client by mistake. "
                "Write SBI feedback for that scenario. "
                "The more specific and behavioral your feedback, the more useful it is."
            ),
        },
        "points": 20,
        "order": 4,
    },
    {
        "card_id": "q1",
        "card_type": "quiz",
        "title": "Delegation Level Quiz",
        "content": "A senior developer with 5 years on your team asks to own the architecture decision for a new microservice. Which delegation level is most appropriate?",
        "details": {
            "options": [
                "Level 2 — Research and report back",
                "Level 3 — Give options and a recommendation",
                "Level 4 — Decide and tell me before you act",
                "Level 5 — Decide and act, then tell me",
            ],
            "correctAnswer": 3,
            "explanation": (
                "A 5-year senior on your team has earned trust. Level 5 gives them full ownership "
                "with a lightweight update loop — you stay informed without micromanaging. "
                "Level 4 might be appropriate if it's their first architecture decision. "
                "Level 6 (no update) would be too risky for a new system component."
            ),
        },
        "points": 15,
        "order": 5,
    },
    {
        "card_id": "k4",
        "card_type": "knowledge",
        "title": "Difficult Conversations — A Framework",
        "content": "Most leaders avoid hard conversations until they explode. The ones who have them early and well build the strongest teams.",
        "details": {
            "explanation": (
                "The COIN Framework:\n"
                "• Context: Set the scene. 'I want to talk about what happened in last week's planning meeting.'\n"
                "• Observation: State facts, not interpretations. 'You arrived 20 minutes late.'\n"
                "• Impact: Connect behavior to consequences. 'We had to restart the agenda, which cost the team 30 minutes.'\n"
                "• Next steps: Agree on a specific change. 'Can we agree you'll join on time going forward?'"
            ),
            "example": (
                "Without a framework, hard conversations become personal attacks or passive-aggressive hints. "
                "With COIN, you stay factual, stay respectful, and leave with a clear agreement — "
                "not a resentment."
            ),
            "whyItMatters": (
                "Avoiding a 10-minute hard conversation today causes a 10-hour crisis in 3 months. "
                "Leaders who give hard feedback early prevent performance problems from becoming firing decisions."
            ),
        },
        "points": 10,
        "order": 6,
    },
    {
        "card_id": "q2",
        "card_type": "quiz",
        "title": "Feedback Quiz",
        "content": "Which of these is an example of good SBI feedback?",
        "details": {
            "options": [
                "'You always rush through things and make mistakes.'",
                "'Great work on the project, keep it up!'",
                "'In the code review yesterday, you merged without approval, which broke the staging build and delayed the release by 4 hours.'",
                "'I feel like you don't care about quality.'",
            ],
            "correctAnswer": 2,
            "explanation": (
                "Option C has all three SBI components: "
                "Situation (code review yesterday), "
                "Behavior (merged without approval), "
                "Impact (broke staging, 4-hour delay). "
                "It's factual, specific, and not personal. "
                "Options A and D are character attacks. Option B is too vague."
            ),
        },
        "points": 15,
        "order": 7,
    },
    {
        "card_id": "d1",
        "card_type": "discussion",
        "title": "The Leader Who Shaped You",
        "content": "Think of the best leader you've ever worked with or observed. What specific behavior made them exceptional? What did they do differently from everyone else?",
        "details": {
            "discussionGoal": (
                "Leadership is learned through observation. "
                "Articulating what great leadership looks like concretely "
                "is the first step to replicating it."
            ),
            "followUp": (
                "Now the harder question: what's one leadership behavior "
                "you've witnessed that you want to avoid? "
                "What impact did it have on the people around that leader?"
            ),
        },
        "points": 15,
        "order": 8,
    },
    {
        "card_id": "a2",
        "card_type": "action",
        "title": "Run a 1-on-1 Agenda",
        "content": "Design a 30-minute 1-on-1 agenda for a team member. Include: a check-in question, a progress update, a feedback moment, and a development question.",
        "details": {
            "timeLimit": "20 minutes",
            "expectedOutput": (
                "A written agenda with 4 sections, each with a specific question or topic. "
                "Keep it to 30 minutes total. "
                "Include the opening question you'd use to set the tone."
            ),
            "instructorTip": (
                "Great 1-on-1 opening questions: "
                "'What's on your mind this week?' "
                "'What's the one thing I can do to make your work easier right now?' "
                "'What are you most proud of since our last 1-on-1?' "
                "The best 1-on-1s are driven by the team member, not the manager."
            ),
        },
        "points": 25,
        "order": 9,
    },
    {
        "card_id": "p1",
        "card_type": "power",
        "title": "Mentor Move — Pay It Forward",
        "content": "Play this card to earn double points on your next discussion card. Condition: share one leadership lesson you've personally learned the hard way.",
        "details": {
            "usageRule": (
                "Post your hard-learned leadership lesson in the discussion. "
                "It must be personal and specific — not generic advice. "
                "Then claim your double points on the next discussion card."
            ),
            "learningEffect": (
                "The best leadership lessons come from failure. "
                "Sharing them publicly accelerates your own processing "
                "and gives others a shortcut you wish you'd had."
            ),
        },
        "points": 0,
        "order": 10,
    },
]


# ============================================================
# COURSE 4 - Public Speaking Confidence
# ============================================================
COURSE_4 = {
    "title": "Public Speaking Confidence",
    "slug": "public-speaking-confidence",
    "subtitle": "Speak Clearly, Think Fast, Own the Room",
    "description": (
        "Fear of public speaking ranks above fear of death for most people. "
        "This course breaks down the science and practice of confident communication. "
        "From structuring a talk to handling nerves in real-time, "
        "you'll speak with clarity and command any room."
    ),
    "category_slug": "communication",
    "difficulty": "beginner",
    "pricing_type": "one_time",
    "price": "39.00",
    "duration_hours": 5,
    "age_group": "16+",
    "language": "en",
    "learning_outcomes": [
        "Eliminate filler words (um, uh, like) from your speech",
        "Structure any talk using the 3-part framework",
        "Control nerves before and during a presentation",
        "Deliver stories that make audiences lean in",
        "Handle tough questions with confidence",
    ],
    "status": "published",
    "is_featured": False,
}

CARDS_COURSE_4 = [
    {
        "card_id": "k1",
        "card_type": "knowledge",
        "title": "Why People Fear Public Speaking",
        "content": "Glossophobia (fear of public speaking) affects 75% of people. But fear isn't the enemy — it's mismanaged energy. Great speakers feel it too.",
        "details": {
            "explanation": (
                "The fear response is ancient: being watched by a group once meant being judged by your tribe — survival depended on acceptance. "
                "Your brain still fires the same alarm. "
                "The shift: reframe the adrenaline as excitement, not danger. "
                "Research shows saying 'I am excited' before speaking improves performance more than 'I am calm'."
            ),
            "example": (
                "Adele vomits before every major performance. Barbra Streisand avoided concerts for 27 years. "
                "Confidence isn't the absence of fear — it's acting despite it."
            ),
            "whyItMatters": (
                "Warren Buffett says the one skill that doubled his income was a $100 public speaking course at age 20. "
                "'If you can't communicate, it's like winking at a girl in the dark — nothing happens.'"
            ),
        },
        "points": 10,
        "order": 1,
        "is_preview": True,
    },
    {
        "card_id": "k2",
        "card_type": "knowledge",
        "title": "The 3-Part Talk Structure",
        "content": "Every memorable talk follows the same skeleton: Opening hook → Core message (3 points) → Closing call to action.",
        "details": {
            "explanation": (
                "Opening (10% of time): Hook — story, shocking stat, or bold question. "
                "Never start with 'Good morning, my name is...'\n\n"
                "Body (80%): Exactly 3 main points. Not 5, not 7. Three. "
                "People remember 3 things.\n\n"
                "Closing (10%): Echo your opening. End with a clear next step for the audience."
            ),
            "example": (
                "TED Talk structure:\n"
                "Hook: 'In 2010, I lost everything in 30 seconds.' (story)\n"
                "Point 1: What I learned about resilience.\n"
                "Point 2: The system I built to recover.\n"
                "Point 3: How you can apply it today.\n"
                "Close: 'Your worst moment might be your best teacher.'"
            ),
            "whyItMatters": (
                "Structure removes the cognitive load of 'what do I say next?' "
                "When structure is automatic, your brain is free to connect with the audience."
            ),
        },
        "points": 10,
        "order": 2,
    },
    {
        "card_id": "a1",
        "card_type": "action",
        "title": "The 2-Minute Talk",
        "content": "Pick any topic you know well. Record yourself giving a 2-minute talk on it using the 3-part structure. Watch it back once.",
        "details": {
            "timeLimit": "15 minutes (5 prep + 2 min talk + 8 min review)",
            "expectedOutput": (
                "A recorded talk (phone is fine). "
                "After watching: write down (1) one thing you did well, "
                "(2) one thing to improve, (3) how many filler words you used."
            ),
            "instructorTip": (
                "Most people hate watching themselves — do it anyway. "
                "This is the fastest feedback loop in existence. "
                "You will instantly hear the 'ums', the rushed pace, the dropped eye contact. "
                "Record → Watch → Adjust → Repeat."
            ),
        },
        "points": 20,
        "order": 3,
    },
    {
        "card_id": "k3",
        "card_type": "knowledge",
        "title": "Kill Filler Words",
        "content": "Filler words (um, uh, like, you know, basically, literally) signal that you don't trust your own pauses. A deliberate pause is more powerful than any word.",
        "details": {
            "explanation": (
                "Why we use fillers: fear of silence. We think silence = losing control. "
                "Reality: silence = confidence. It says 'I'm thinking deliberately.'\n\n"
                "The fix:\n"
                "1. Record yourself — awareness is step one.\n"
                "2. When you feel an 'um' coming, close your mouth instead.\n"
                "3. Practice the pause: say one sentence, stop, breathe, continue.\n"
                "4. Slow down 20% — fillers come from rushing."
            ),
            "example": (
                "Barack Obama is famous for his pauses. "
                "When asked a hard question, he stops, looks down briefly, then answers. "
                "It reads as thoughtful authority — not weakness."
            ),
            "whyItMatters": (
                "One study found that speakers with fewer fillers are rated 40% more credible "
                "and 35% more intelligent — even when the content is identical."
            ),
        },
        "points": 10,
        "order": 4,
    },
    {
        "card_id": "q1",
        "card_type": "quiz",
        "title": "Talk Structure Quiz",
        "content": "You're giving a 10-minute presentation. How much time should your opening hook take, according to the 3-part framework?",
        "details": {
            "options": ["3 minutes", "1 minute", "5 minutes", "30 seconds"],
            "correctAnswer": 1,
            "explanation": (
                "The opening is 10% of your talk = 1 minute for a 10-minute presentation. "
                "A hook should be sharp and fast — a story, stat, or question that grabs attention instantly. "
                "Long preambles ('So today I want to talk about...') kill momentum."
            ),
        },
        "points": 15,
        "order": 5,
    },
    {
        "card_id": "k4",
        "card_type": "knowledge",
        "title": "Storytelling — The Brain's Favourite Format",
        "content": "Facts tell. Stories sell. The human brain processes stories 22x more memorably than raw data. Every great speaker is, first, a great storyteller.",
        "details": {
            "explanation": (
                "The Story Spine (pixar's formula):\n"
                "• Once upon a time... (context)\n"
                "• Every day... (routine/normal world)\n"
                "• Until one day... (the trigger/problem)\n"
                "• Because of that... (consequence)\n"
                "• Until finally... (resolution)\n"
                "• And ever since then... (new normal / lesson)\n\n"
                "Use this to structure any anecdote in your talk."
            ),
            "example": (
                "Steve Jobs, iPhone launch 2007:\n"
                "'Every once in a while, a revolutionary product comes along that changes everything.' (context)\n"
                "He then told the story of why existing phones were broken. "
                "Then revealed the solution. No specs in the first 5 minutes. Pure story."
            ),
            "whyItMatters": (
                "After a presentation, 63% of people remember stories. "
                "Only 5% remember statistics. "
                "If you want your message to stick — make it a story."
            ),
        },
        "points": 10,
        "order": 6,
    },
    {
        "card_id": "q2",
        "card_type": "quiz",
        "title": "Filler Words Quiz",
        "content": "A speaker pauses for 3 seconds in the middle of a sentence. What does research say audiences perceive this as?",
        "details": {
            "options": [
                "The speaker has forgotten what to say",
                "The speaker is nervous and unprepared",
                "A sign of thoughtfulness and confidence",
                "An awkward mistake to be avoided",
            ],
            "correctAnswer": 2,
            "explanation": (
                "Deliberate pauses are perceived as confidence and authority. "
                "The speaker feels the pause lasts forever — the audience barely notices. "
                "What you fill that pause with (an 'um') is what they actually notice."
            ),
        },
        "points": 15,
        "order": 7,
    },
    {
        "card_id": "d1",
        "card_type": "discussion",
        "title": "Your Speaking Story",
        "content": "Describe a moment when you had to speak in public — formal or informal. What happened? What would you do differently now?",
        "details": {
            "discussionGoal": (
                "Connecting theory to personal experience locks in learning. "
                "Everyone has a public speaking story — good or bad. "
                "Sharing yours helps others feel less alone in their fear."
            ),
            "followUp": (
                "What is the next real situation where you'll need to speak publicly? "
                "How will you prepare differently after this course?"
            ),
        },
        "points": 15,
        "order": 8,
    },
    {
        "card_id": "a2",
        "card_type": "action",
        "title": "Craft Your Signature Story",
        "content": "Write a 90-second personal story using the Story Spine formula. It should be true, include a challenge you faced, and end with a lesson applicable to your audience.",
        "details": {
            "timeLimit": "30 minutes",
            "expectedOutput": (
                "A written story following the Story Spine. "
                "Then record yourself telling it without reading. "
                "Time it: must be 60-90 seconds."
            ),
            "instructorTip": (
                "Pick a story where you failed or struggled — not a success story. "
                "Vulnerability is the fastest trust-builder. "
                "Audiences connect with your worst moments far more than your highlights."
            ),
        },
        "points": 25,
        "order": 9,
    },
    {
        "card_id": "p1",
        "card_type": "power",
        "title": "Hot Seat — Impromptu Speaking",
        "content": "Play this card to trigger an impromptu challenge: you get a random topic and must speak about it for 60 seconds with no preparation. Go.",
        "details": {
            "usageRule": (
                "The moderator (or another learner) gives you a random topic (e.g., 'traffic jams', 'breakfast', 'mistakes'). "
                "You speak for exactly 60 seconds. "
                "Use the structure: Point → Reason → Example → Point (PREP method)."
            ),
            "learningEffect": (
                "Impromptu speaking is the ultimate test. "
                "It trains your brain to structure thoughts under pressure — "
                "the exact skill you need when a client asks a hard question in a meeting."
            ),
        },
        "points": 0,
        "order": 10,
    },
]


class Command(BaseCommand):
    help = "Seed 2 more courses: Leadership Essentials & Public Speaking Confidence"

    def add_arguments(self, parser):
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Preview without saving to the database",
        )
        parser.add_argument(
            "--instructor-email",
            type=str,
            default=None,
            help="Email of existing user to set as instructor (defaults to first superuser)",
        )

    def handle(self, *args, **options):
        from api.courses.publish_guard import allow_ungated_publish

        with allow_ungated_publish():  # staff-only seed: curated courses are created as published
            return self._handle_seed(*args, **options)

    def _handle_seed(self, *args, **options):
        dry_run = options["dry_run"]
        instructor_email = options.get("instructor_email")

        if dry_run:
            self.stdout.write(
                self.style.WARNING("🔍 DRY RUN — nothing will be saved.\n")
            )

        # ── Resolve instructor ──────────────────────────────────────────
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
                        "❌ No users found. Create a superuser first:\n"
                        "   python manage.py createsuperuser"
                    )
                )
                return

        self.stdout.write(f"👤 Instructor: {instructor.email}\n")

        self._seed_course(COURSE_3, CARDS_COURSE_3, instructor, dry_run)
        self._seed_course(COURSE_4, CARDS_COURSE_4, instructor, dry_run)

        if not dry_run:
            self.stdout.write(
                self.style.SUCCESS("\n✅ Done! 2 courses seeded successfully.")
            )
        else:
            self.stdout.write(
                self.style.WARNING(
                    "\n🔍 Dry run complete. Run without --dry-run to save."
                )
            )

    def _seed_course(self, course_data, cards_data, instructor, dry_run):
        slug = course_data["slug"]

        if Course.objects.filter(slug=slug).exists():
            self.stdout.write(
                self.style.WARNING(
                    f"⚠️  Already exists (skipped): {course_data['title']}\n"
                )
            )
            return

        category_slug = course_data.pop("category_slug")
        category = CourseCategory.objects.filter(slug=category_slug).first()

        if not category:
            self.stdout.write(
                self.style.WARNING(
                    f"   ⚠️  Category '{category_slug}' not found — using first available sub-category."
                )
            )
            category = (
                CourseCategory.objects.filter(parent__isnull=False).first()
                or CourseCategory.objects.first()
            )

        if not category:
            self.stderr.write(
                self.style.ERROR("❌ No categories found. Run migrations first.")
            )
            course_data["category_slug"] = category_slug
            return

        self.stdout.write(f"📚 Course : {course_data['title']}")
        self.stdout.write(f"   Category  : {category}")
        self.stdout.write(f"   Difficulty: {course_data['difficulty']}")
        self.stdout.write(
            f"   Pricing   : {course_data['pricing_type']} / ${course_data['price']}"
        )
        self.stdout.write(f"   Cards     : {len(cards_data)}")

        if dry_run:
            for card in cards_data:
                self.stdout.write(
                    f"   [{card['card_type'].upper():12}] {card['card_id']} — {card['title']} ({card['points']}pts)"
                )
            self.stdout.write("")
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
            instructor_bio=course_data.get("instructor_bio", ""),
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

        self.stdout.write(
            self.style.SUCCESS(
                f"   ✅ Created — {course.total_cards} cards / {course.total_points} total points\n"
            )
        )

        course_data["category_slug"] = category_slug
