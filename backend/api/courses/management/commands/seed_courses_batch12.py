"""
Management command: seed_courses_batch12
Adds 1 new course:
  1. Social Media Strategy  (Business > Marketing)
"""

from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.utils import timezone
from api.courses.models import CourseCategory, Course, Card

User = get_user_model()

COURSE = {
    "title": "Social Media Strategy",
    "slug": "social-media-strategy",
    "subtitle": "Build an Audience That Actually Buys",
    "description": (
        "Posting on social media and having a social media strategy are two different things. "
        "One wastes hours for likes. The other builds a compounding asset that drives real revenue. "
        "This course teaches you how to pick the right platform, create content that converts, "
        "grow an engaged audience, and turn followers into customers — without burning out."
    ),
    "category_slug": "digital-marketing",
    "difficulty": "beginner",
    "pricing_type": "one_time",
    "price": "44.00",
    "duration_hours": 6,
    "age_group": "18+",
    "language": "en",
    "learning_outcomes": [
        "Choose the right platform for your audience and goals",
        "Build a content strategy using the 3-type content framework",
        "Create a 30-day content calendar in under 2 hours",
        "Write hooks that stop the scroll in the first 3 seconds",
        "Convert followers into leads and customers systematically",
    ],
    "status": "published",
    "is_featured": False,
}

CARDS = [
    {
        "card_id": "k1",
        "card_type": "knowledge",
        "title": "Strategy vs Posting — The Critical Difference",
        "content": "Most people post on social media. Very few have a strategy. The difference: a strategy has a goal, a target audience, a content plan, and a conversion path.",
        "details": {
            "explanation": (
                "Posting without strategy:\n"
                "• Post when inspired\n"
                "• Mix personal and business content randomly\n"
                "• Chase trends and algorithms\n"
                "• Measure likes and followers\n"
                "• Wonder why it's not generating revenue\n\n"
                "Posting WITH strategy:\n"
                "• Post consistently to a defined schedule\n"
                "• Every post serves a purpose (attract, nurture, or convert)\n"
                "• Content speaks to one specific audience\n"
                "• Measure leads, clicks, and sales\n"
                "• Build toward a clear business goal"
            ),
            "example": (
                "Two freelancers. Both post daily on LinkedIn.\n\n"
                "Freelancer A: shares random thoughts, reposts memes, posts about their weekend.\n"
                "Freelancer B: every post teaches one thing their ideal client struggles with, "
                "ends with a soft CTA to their newsletter.\n\n"
                "Same time invested. After 6 months: A has 500 followers and 0 clients from LinkedIn. "
                "B has 800 followers and 4 clients — $12,000 in revenue."
            ),
            "whyItMatters": (
                "Social media is the only marketing channel where you can build "
                "a direct relationship with thousands of people for free. "
                "But only if you approach it as a business asset — not a hobby."
            ),
        },
        "points": 10,
        "order": 1,
        "is_preview": True,
    },
    {
        "card_id": "k2",
        "card_type": "knowledge",
        "title": "Choose Your Platform — The One Platform Rule",
        "content": "Trying to be everywhere is the fastest way to be nowhere. Pick ONE platform, master it, and only expand when you have traction.",
        "details": {
            "explanation": (
                "Platform selection by audience and goal:\n\n"
                "LinkedIn: B2B, professionals, freelancers, consultants — best for lead generation\n"
                "Instagram: Visual brands, lifestyle, e-commerce, coaches — best for brand building\n"
                "TikTok/Reels: Wide reach, entertainment, education — best for fast audience growth\n"
                "Twitter/X: Tech, startups, thought leadership — best for network building\n"
                "YouTube: Long-form education, tutorials — best for SEO and trust\n\n"
                "Decision framework:\n"
                "1. Where does your ideal customer spend time?\n"
                "2. What format suits your content style (writing, video, images)?\n"
                "3. Where can you show up consistently for 6+ months?"
            ),
            "example": (
                "A UX designer choosing between Instagram and LinkedIn:\n"
                "• Their clients are startup founders and product managers → LinkedIn\n"
                "• Their content is case studies and process breakdowns → LinkedIn (text-heavy)\n"
                "• They hate filming videos → eliminates TikTok/YouTube\n\n"
                "Decision: LinkedIn. Obvious once you run the framework."
            ),
            "whyItMatters": (
                "Gary Vaynerchuk built a $200M business from one YouTube channel. "
                "MrBeast mastered YouTube before expanding. "
                "Every major creator dominated one platform before diversifying. "
                "Depth beats breadth — always."
            ),
        },
        "points": 10,
        "order": 2,
    },
    {
        "card_id": "k3",
        "card_type": "knowledge",
        "title": "The 3-Type Content Framework",
        "content": "Every piece of content you post should do one of three jobs: attract new people, nurture existing followers, or convert them to take action.",
        "details": {
            "explanation": (
                "Type 1 — Attract (40% of content):\n"
                "Broad, shareable, reaches beyond your current followers. "
                "Hook-driven, entertaining or highly educational. "
                "Goal: new eyes on your profile.\n\n"
                "Type 2 — Nurture (40% of content):\n"
                "Deeper value, builds trust and relationship. "
                "Stories, case studies, behind-the-scenes, lessons. "
                "Goal: followers who know, like, and trust you.\n\n"
                "Type 3 — Convert (20% of content):\n"
                "Direct CTA. Offer, service, lead magnet, product. "
                "Goal: turn followers into leads or customers.\n\n"
                "The 40/40/20 rule: most people do 90% convert and wonder why nobody buys."
            ),
            "example": (
                "A business coach on LinkedIn:\n\n"
                "Attract: '5 signs you're ready to quit your job and freelance' (shareable, broad)\n"
                "Nurture: 'The story of how I got my first client with zero network' (trust-building)\n"
                "Convert: 'I have 2 spots open for 1-on-1 coaching this month — DM me READY'"
            ),
            "whyItMatters": (
                "Without Attract content, your audience stops growing. "
                "Without Nurture content, no one trusts you enough to buy. "
                "Without Convert content, you have an audience but no revenue. "
                "All three are required — in the right balance."
            ),
        },
        "points": 10,
        "order": 3,
    },
    {
        "card_id": "a1",
        "card_type": "action",
        "title": "Define Your Social Media Strategy",
        "content": "Answer these 5 questions to build the foundation of your social media strategy. Be specific — vague answers produce vague results.",
        "details": {
            "timeLimit": "20 minutes",
            "expectedOutput": (
                "Written answers to all 5 questions:\n"
                "1. Who is your exact target audience? (Job title, pain, goal — one person)\n"
                "2. What ONE platform will you focus on?\n"
                "3. What is your content topic? (One niche, not 5)\n"
                "4. What action do you want followers to take? (One CTA)\n"
                "5. How many times per week will you post? (Be realistic — 3 is better than 7 if 7 burns you out)"
            ),
            "instructorTip": (
                "The target audience answer is the most important. "
                "'Entrepreneurs' is not specific enough. "
                "'First-year freelance designers who struggle to find their first client' is. "
                "The more specific your audience, the more your content resonates — "
                "and paradoxically, the more people it attracts."
            ),
        },
        "points": 20,
        "order": 4,
    },
    {
        "card_id": "q1",
        "card_type": "quiz",
        "title": "Content Type Quiz",
        "content": "A nutritionist posts: 'Last year I lost a client because I gave advice that wasn't right for their condition. Here's what I learned and how I changed my approach.' Which content type is this?",
        "details": {
            "options": [
                "Attract — designed to reach new audiences",
                "Nurture — builds trust through vulnerability and story",
                "Convert — direct call to action",
                "None of the above",
            ],
            "correctAnswer": 1,
            "explanation": (
                "This is Nurture content — a personal story that builds trust and relatability. "
                "It's not Attract (no broad hook designed for shares) "
                "and not Convert (no CTA or offer). "
                "Vulnerability + lesson = the most powerful nurture content format."
            ),
        },
        "points": 15,
        "order": 5,
    },
    {
        "card_id": "k4",
        "card_type": "knowledge",
        "title": "The Hook — You Have 3 Seconds",
        "content": "On every platform, users decide in 3 seconds whether to keep scrolling or stop and read. Your first line — the hook — is the entire game.",
        "details": {
            "explanation": (
                "Hook formulas that stop the scroll:\n\n"
                "• Contrarian: 'Posting every day is killing your growth.'\n"
                "• Specific result: 'I got 1,000 followers in 30 days without posting reels.'\n"
                "• Direct question: 'Are you making this mistake with your LinkedIn profile?'\n"
                "• Bold claim: 'Most social media advice is wrong. Here's what actually works.'\n"
                "• Story opener: 'In 2022 I had 200 followers and zero clients. Today I turned away 3.'\n\n"
                "What makes a hook work:\n"
                "• Creates a knowledge gap (curiosity)\n"
                "• Speaks to a specific pain or desire\n"
                "• Promises a payoff worth reading for"
            ),
            "example": (
                "Weak hook: 'Here are some tips for growing on LinkedIn.'\n"
                "Strong hook: 'I grew from 0 to 10k LinkedIn followers in 90 days. I did 3 things differently.'\n\n"
                "Same content underneath. "
                "The strong hook gets 10x more clicks. "
                "The hook IS the marketing."
            ),
            "whyItMatters": (
                "Studies show 80% of people read headlines but only 20% read the rest. "
                "The same ratio applies to social media hooks. "
                "Your best content goes unread if the first line doesn't earn the second."
            ),
        },
        "points": 10,
        "order": 6,
    },
    {
        "card_id": "q2",
        "card_type": "quiz",
        "title": "Platform Selection Quiz",
        "content": "A B2B software consultant wants to generate leads from senior decision-makers (CTOs, VP Engineering) at mid-size tech companies. Which platform should they focus on?",
        "details": {
            "options": [
                "TikTok — largest audience reach",
                "Instagram — visual storytelling",
                "LinkedIn — professional B2B network",
                "Twitter/X — tech community conversations",
            ],
            "correctAnswer": 2,
            "explanation": (
                "LinkedIn is where B2B decision-makers live professionally. "
                "CTOs and VPs actively use it for thought leadership and vendor research. "
                "LinkedIn's targeting and professional context make it the #1 B2B platform — "
                "generating 80% of B2B social media leads (HubSpot). "
                "Twitter/X has tech presence but lower purchase intent."
            ),
        },
        "points": 15,
        "order": 7,
    },
    {
        "card_id": "d1",
        "card_type": "discussion",
        "title": "A Creator Who Changed How You Think",
        "content": "Name one creator or brand on social media whose content strategy you genuinely respect. What specifically do they do that works — format, consistency, niche, tone? What would you steal (ethically)?",
        "details": {
            "discussionGoal": (
                "The fastest way to build a great strategy is to reverse-engineer one that works. "
                "Studying creators you admire with analytical eyes — "
                "not just consuming their content — is how strategists develop taste and frameworks."
            ),
            "followUp": (
                "Now find a creator in YOUR niche with 10x your following. "
                "Analyze their last 10 posts: what type (attract/nurture/convert), "
                "what format, what hook patterns. "
                "What's the one thing they do consistently that you could adopt immediately?"
            ),
        },
        "points": 15,
        "order": 8,
    },
    {
        "card_id": "a2",
        "card_type": "action",
        "title": "Write Your 30-Day Content Calendar",
        "content": "Using the 40/40/20 framework, plan 12 posts for the next 30 days (3 per week). For each post write: the type (Attract/Nurture/Convert), the hook (first line only), and the core message in one sentence.",
        "details": {
            "timeLimit": "35 minutes",
            "expectedOutput": (
                "A table or list of 12 posts:\n"
                "• Post #, Type, Hook (first line), Core message (1 sentence)\n\n"
                "Distribution: 5 Attract, 5 Nurture, 2 Convert.\n"
                "All 12 hooks must be different formulas — no repeating the same pattern."
            ),
            "instructorTip": (
                "Don't write the full post — just the hook and the idea. "
                "Full writing comes later. "
                "Planning and writing are two different modes — keep them separate. "
                "Batch your planning (this exercise) and batch your writing (another session). "
                "This is how professional content creators stay consistent without burning out."
            ),
        },
        "points": 25,
        "order": 9,
    },
    {
        "card_id": "p1",
        "card_type": "power",
        "title": "Hook Duel ⚡",
        "content": "Play this card to trigger a hook writing battle: both you and a fellow learner write 3 hooks for the same topic. The group votes on the strongest one. Winner gets bonus points.",
        "details": {
            "usageRule": (
                "Post 'Hook Duel: [topic]' in the discussion. "
                "The first learner to respond writes 3 hooks for the same topic. "
                "You write 3 hooks. "
                "The group votes: which single hook would make them stop scrolling? "
                "Most votes wins 15 bonus points."
            ),
            "learningEffect": (
                "Writing hooks under competitive pressure with immediate feedback "
                "is the fastest way to develop this skill. "
                "Seeing which hook the group responds to — and why — "
                "gives you data no tutorial can provide."
            ),
        },
        "points": 0,
        "order": 10,
    },
]


class Command(BaseCommand):
    help = "Seed 1 new course: Social Media Strategy"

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

        ar_file = Path(__file__).parent / "seed_courses_batch12_ar.json"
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
