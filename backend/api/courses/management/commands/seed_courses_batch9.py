"""
Management command: seed_courses_batch9
Adds 1 new course:
  1. Brand Identity Design  (Design > UI/UX Design)

Usage:
    python manage.py seed_courses_batch9
    python manage.py seed_courses_batch9 --dry-run
"""

from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.utils import timezone
from api.courses.models import CourseCategory, Course, Card

User = get_user_model()

COURSE = {
    "title": "Brand Identity Design",
    "slug": "brand-identity-design",
    "subtitle": "Build a Brand That Looks Professional and Feels Unforgettable",
    "description": (
        "A brand is not a logo — it's a feeling. "
        "This course teaches you the principles behind building a cohesive visual identity: "
        "logo design thinking, color psychology, typography pairing, and how to create "
        "a brand guide that keeps every touchpoint consistent. "
        "Whether you're designing for a client or yourself, you'll think and work like a brand designer."
    ),
    "category_slug": "ui-ux-design",
    "difficulty": "beginner",
    "pricing_type": "one_time",
    "price": "54.00",
    "duration_hours": 7,
    "age_group": "18+",
    "language": "en",
    "learning_outcomes": [
        "Understand the difference between a logo and a brand identity",
        "Apply color psychology to trigger specific emotional responses",
        "Pair fonts that create personality and hierarchy",
        "Build a simple but complete brand style guide",
        "Design a logo concept using a structured process",
    ],
    "status": "published",
    "is_featured": False,
}

CARDS = [
    {
        "card_id": "k1",
        "card_type": "knowledge",
        "title": "Logo vs Brand Identity — The Crucial Difference",
        "content": "A logo is one piece of a brand. A brand identity is the full system: logo, colors, typography, imagery, voice, and the feeling all of it creates together.",
        "details": {
            "explanation": (
                "Brand identity = the visual and emotional language of a company.\n\n"
                "It includes:\n"
                "• Logo (the mark)\n"
                "• Color palette (primary, secondary, neutral)\n"
                "• Typography (headline font, body font)\n"
                "• Imagery style (photo style, illustration style)\n"
                "• Tone of voice (how the brand speaks)\n"
                "• Spacing and layout rules\n\n"
                "When all of these are consistent, a brand becomes recognizable instantly — "
                "even without showing the logo."
            ),
            "example": (
                "Cover the Apple logo on any Apple ad. "
                "You still know it's Apple — the clean white space, "
                "the product photography, the minimal typography. "
                "That's brand identity doing its job.\n\n"
                "Compare to a small business with a beautiful logo "
                "but Comic Sans on their invoice, a cluttered website, "
                "and a neon green email newsletter. The logo can't save that."
            ),
            "whyItMatters": (
                "Consistent brand presentation increases revenue by 23% (Lucidpress). "
                "People buy from brands they recognize and trust. "
                "A coherent identity builds both — a great logo alone builds neither."
            ),
        },
        "points": 10,
        "order": 1,
        "is_preview": True,
    },
    {
        "card_id": "k2",
        "card_type": "knowledge",
        "title": "Color Psychology in Branding",
        "content": "Color is the fastest emotional trigger in design. Before a customer reads a single word, color has already told them how to feel about your brand.",
        "details": {
            "explanation": (
                "Color associations (Western context):\n"
                "• Red: energy, urgency, passion — Coca-Cola, Netflix, YouTube\n"
                "• Blue: trust, calm, professionalism — Facebook, PayPal, IBM\n"
                "• Green: growth, health, nature — Whole Foods, Spotify, John Deere\n"
                "• Yellow: optimism, warmth, caution — McDonald's, IKEA, Snapchat\n"
                "• Black: luxury, sophistication, power — Chanel, Apple, Nike\n"
                "• Purple: creativity, royalty, wisdom — Cadbury, Hallmark, Twitch\n\n"
                "Rule: choose colors that match what you want customers to FEEL, "
                "not what you personally like."
            ),
            "example": (
                "Why does every hospital use blue and green? "
                "Blue = calm and trust (reduces anxiety). "
                "Green = healing and nature.\n\n"
                "Why does every fast food chain use red and yellow? "
                "Red triggers hunger and urgency. "
                "Yellow triggers happiness and impulse. "
                "This is not a coincidence — it's decades of research."
            ),
            "whyItMatters": (
                "93% of purchasing decisions are influenced by visual appearance. "
                "Color alone accounts for 85% of the reason people buy a product. "
                "Wrong color = right product, wrong feeling = lost sale."
            ),
        },
        "points": 10,
        "order": 2,
    },
    {
        "card_id": "k3",
        "card_type": "knowledge",
        "title": "Typography — Fonts Have Personality",
        "content": "Every font makes a statement before a word is read. Serif fonts feel traditional. Sans-serifs feel modern. Scripts feel personal. Choosing wrong undermines your entire message.",
        "details": {
            "explanation": (
                "Font categories and their personalities:\n\n"
                "Serif (Times New Roman, Georgia, Playfair Display):\n"
                "→ Traditional, trustworthy, editorial. Banks, law firms, luxury brands.\n\n"
                "Sans-serif (Helvetica, Inter, Poppins):\n"
                "→ Modern, clean, tech-forward. Startups, apps, SaaS.\n\n"
                "Script (Pacifico, Dancing Script):\n"
                "→ Personal, creative, handcrafted. Bakeries, wedding brands, lifestyle.\n\n"
                "Display/Decorative:\n"
                "→ Strong personality, limited use. Headlines only — never body text.\n\n"
                "The golden rule: use 2 fonts max. One for headlines, one for body."
            ),
            "example": (
                "Good pairing: Playfair Display (headline) + Inter (body)\n"
                "→ Elegant headline authority + clean readable body\n\n"
                "Bad pairing: Comic Sans + Papyrus\n"
                "→ Both are display fonts, both are overused, both clash\n\n"
                "Rule of thumb: pair a serif with a sans-serif. "
                "Contrast in style, harmony in weight."
            ),
            "whyItMatters": (
                "Font choice affects perceived trustworthiness, professionalism, "
                "and even purchase intent. "
                "A study found that changing a font on a website increased "
                "donation rates by 18% — same words, different typeface."
            ),
        },
        "points": 10,
        "order": 3,
    },
    {
        "card_id": "a1",
        "card_type": "action",
        "title": "Build a 3-Color Brand Palette",
        "content": "Pick a real or imagined brand. Define its 3-color palette: one primary, one secondary, one neutral. For each color, write the emotion it's meant to trigger and why it fits the brand.",
        "details": {
            "timeLimit": "20 minutes",
            "expectedOutput": (
                "Brand name + one-sentence description.\n"
                "3 colors with hex codes (use coolors.co to explore).\n"
                "For each: the emotion it triggers and why it fits this brand.\n"
                "Bonus: name one competitor and explain how your palette differentiates from theirs."
            ),
            "instructorTip": (
                "Use coolors.co to generate and lock colors. "
                "Start with your primary color (the brand's dominant emotion). "
                "Then find a secondary that complements (not clashes). "
                "Your neutral should be a near-white or near-black — "
                "it's for backgrounds and text, not attention."
            ),
        },
        "points": 20,
        "order": 4,
    },
    {
        "card_id": "q1",
        "card_type": "quiz",
        "title": "Color Psychology Quiz",
        "content": "You're designing a brand for a cybersecurity company. Their key message is 'We keep your data safe and your business trusted.' Which color palette is most strategically appropriate?",
        "details": {
            "options": [
                "Red and orange — to show urgency and energy",
                "Yellow and green — to feel friendly and approachable",
                "Deep blue and dark grey — to convey trust and professionalism",
                "Purple and pink — to stand out and be creative",
            ],
            "correctAnswer": 2,
            "explanation": (
                "Blue = trust and security (why IBM, PayPal, and most banks are blue). "
                "Dark grey = sophistication and seriousness. "
                "Together they communicate exactly what a cybersecurity brand needs: "
                "calm authority and reliability. "
                "Red would create anxiety. Yellow feels too casual. Purple is off-brand."
            ),
        },
        "points": 15,
        "order": 5,
    },
    {
        "card_id": "k4",
        "card_type": "knowledge",
        "title": "The Brand Style Guide",
        "content": "A brand style guide is the rulebook for your identity. It ensures that a designer in Cairo, a developer in Berlin, and a marketer in London all produce work that looks like it came from the same brand.",
        "details": {
            "explanation": (
                "A minimal brand style guide includes:\n\n"
                "1. Logo usage: variations (full, icon, white, black), minimum size, clear space, don'ts\n"
                "2. Color palette: hex, RGB, CMYK values for each color + usage rules\n"
                "3. Typography: font names, sizes, weights for H1/H2/body/caption\n"
                "4. Imagery style: photo direction, illustration style, what to avoid\n"
                "5. Voice & tone: 3 adjectives that describe how the brand speaks\n\n"
                "Format: PDF or Figma file. Share with everyone who creates brand content."
            ),
            "example": (
                "Airbnb's brand guide is public. It defines:\n"
                "• Celadon (their signature color) with exact hex\n"
                "• Circular font for all communication\n"
                "• Photography style: real people, real homes, warm light\n"
                "• Voice: warm, personal, community-first\n\n"
                "Every designer at Airbnb — and every agency they hire — follows the same guide. "
                "That's why Airbnb looks like Airbnb everywhere."
            ),
            "whyItMatters": (
                "Without a style guide, every designer makes different decisions. "
                "The brand fragments. Trust erodes. "
                "Companies with strong style guides are valued 20% higher "
                "than those without consistent branding (Forbes)."
            ),
        },
        "points": 10,
        "order": 6,
    },
    {
        "card_id": "q2",
        "card_type": "quiz",
        "title": "Typography Pairing Quiz",
        "content": "You're designing a brand for a modern fintech startup. Which font pairing best fits the brand personality?",
        "details": {
            "options": [
                "Comic Sans (headline) + Times New Roman (body)",
                "Playfair Display (headline) + Playfair Display (body)",
                "Inter (headline) + Inter (body) in different weights",
                "Dancing Script (headline) + Courier New (body)",
            ],
            "correctAnswer": 2,
            "explanation": (
                "Using one clean sans-serif (Inter) in different weights is a modern, "
                "professional approach — perfect for fintech. "
                "Bold Inter for headlines, Regular Inter for body creates hierarchy without clashing. "
                "Option A is a design crime. Option B lacks contrast. Option D is mismatched in personality."
            ),
        },
        "points": 15,
        "order": 7,
    },
    {
        "card_id": "d1",
        "card_type": "discussion",
        "title": "A Brand That Nailed It",
        "content": "Name a brand whose visual identity you genuinely admire. What specific design decisions make it work — color, typography, logo, imagery? What emotion does it trigger in you and why?",
        "details": {
            "discussionGoal": (
                "Brand analysis is how designers develop taste. "
                "Articulating WHY something works — not just that it looks good — "
                "is the skill that separates designers from people who just copy trends."
            ),
            "followUp": (
                "Now the harder question: name a brand with a weak identity. "
                "What specifically is broken? What is the single most impactful change "
                "you'd make if you were redesigning it?"
            ),
        },
        "points": 15,
        "order": 8,
    },
    {
        "card_id": "a2",
        "card_type": "action",
        "title": "Create a Mini Brand Style Guide",
        "content": "Using your 3-color palette from the earlier action card, build a one-page brand style guide for the same brand. Include: logo concept sketch, color palette with hex codes, font pairing, and 3 voice adjectives.",
        "details": {
            "timeLimit": "35 minutes",
            "expectedOutput": (
                "A one-page document (Figma, Canva, or even a well-structured Word doc) with:\n"
                "• Logo: a rough concept sketch or description (name + icon idea)\n"
                "• Colors: 3 swatches with hex codes and usage notes\n"
                "• Fonts: headline font + body font with example text\n"
                "• Voice: 3 adjectives (e.g., 'bold, approachable, expert')\n"
                "• One 'don't' rule (e.g., 'Never use the logo on a busy background')"
            ),
            "instructorTip": (
                "You don't need to be a logo designer for this exercise. "
                "Describe the logo concept in words or sketch it roughly. "
                "The point is the system — how all the elements work together. "
                "Use Google Fonts to pick real fonts. "
                "Canva has a free brand kit feature that structures this perfectly."
            ),
        },
        "points": 25,
        "order": 9,
    },
    {
        "card_id": "p1",
        "card_type": "power",
        "title": "Brand Roast 🔥",
        "content": "Play this card to trigger the most fun exercise in the course: post your brand style guide and invite the group to give it a brutal, honest critique. Harsh but constructive — no sugarcoating.",
        "details": {
            "usageRule": (
                "Post your mini style guide from the action card. "
                "Write: 'Roast me.' "
                "Each responder must give: one genuine compliment, one genuine problem, "
                "and one specific fix. No vague feedback allowed."
            ),
            "learningEffect": (
                "Design gets better through honest critique, not polite encouragement. "
                "The design industry calls this a 'crit' — it's how every design school "
                "trains professionals. Learning to give and receive direct feedback "
                "is as valuable as the design skill itself."
            ),
        },
        "points": 0,
        "order": 10,
    },
]


class Command(BaseCommand):
    help = "Seed 1 new course: Brand Identity Design"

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

        ar_file = Path(__file__).parent / "seed_courses_batch9_ar.json"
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
