from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.utils import timezone
from api.courses.models import CourseCategory, Course, Card

User = get_user_model()
COURSE = {
    "title": "Content Marketing Strategy",
    "slug": "content-marketing-strategy",
    "subtitle": "Build Content That Grows Traffic While You Sleep",
    "description": "Content marketing is the only channel that compounds. A blog post or video created today can drive traffic for years. This course teaches keyword research, content pillars, SEO writing, distribution strategy, and how to measure ROI on content investments.",
    "category_slug": "digital-marketing",
    "difficulty": "beginner",
    "pricing_type": "one_time",
    "price": "44.00",
    "duration_hours": 6,
    "age_group": "18+",
    "language": "en",
    "learning_outcomes": [
        "Build a content strategy around 3 core pillars",
        "Do keyword research that finds low-competition, high-value topics",
        "Write SEO articles that rank on page 1",
        "Distribute content across channels for maximum reach",
        "Measure content ROI with the right metrics",
    ],
    "status": "published",
    "is_featured": False,
}
CARDS = [
    {
        "card_id": "k1",
        "card_type": "knowledge",
        "title": "Why Content Compounds",
        "content": "Ads stop working when you stop paying. Content keeps working for years. A well-ranked article is a 24/7 salesperson that never takes a day off.",
        "details": {
            "explanation": "Paid ads: cost per click rises over time. Stop paying, traffic stops immediately. No compounding.\n\nContent: cost is upfront (writing/production). Traffic grows as it ranks. One article can drive 10,000 visits/month for years with no additional spend.\n\nThe compound effect: each piece of content adds to your domain authority. Authority makes future content rank faster. Traffic compounds.",
            "example": "HubSpot published 'What is Inbound Marketing?' in 2012. It still ranks on page 1 today. Estimated: 50,000+ monthly visits. Total cost: one article written once. 12 years of free traffic.",
            "whyItMatters": "Companies with blogs generate 67% more monthly leads than those without. The question is not whether to invest in content — it is when to start. The best time was 2 years ago. The second best time is today.",
        },
        "points": 10,
        "order": 1,
        "is_preview": True,
    },
    {
        "card_id": "k2",
        "card_type": "knowledge",
        "title": "Keyword Research — Find What Your Audience Is Searching",
        "content": "Good content answers real questions. Keyword research tells you exactly what questions people are asking, how often, and how hard it is to rank for them.",
        "details": {
            "explanation": "Key metrics:\nSearch Volume: how many people search this per month\nKeyword Difficulty (KD): how hard to rank (0-100)\nSearch Intent: what does the searcher actually want?\n\nIntent types:\nInformational: 'how to...' 'what is...' — blog posts\nCommercial: 'best X', 'X vs Y' — comparison articles\nTransactional: 'buy X', 'X pricing' — landing pages\n\nFree tools: Google Search Console, Ubersuggest, AnswerThePublic\nPaid: Ahrefs, SEMrush\n\nIdeal target: low KD (<30) + decent volume (500+/month) + matches your expertise",
            "example": "'Digital marketing' — Volume: 100K, KD: 85. Impossible for new site.\n'Digital marketing for dentists' — Volume: 800, KD: 12. Winnable.\n\nNiche down to win. A page-1 ranking for a low-volume keyword drives more traffic than page-5 for a high-volume one.",
            "whyItMatters": "Content without keyword research is gambling. You might write something people love but nobody searches for. Research ensures effort converts to organic traffic.",
        },
        "points": 10,
        "order": 2,
    },
    {
        "card_id": "k3",
        "card_type": "knowledge",
        "title": "Content Pillars — Own a Topic, Not a Keyword",
        "content": "Instead of writing disconnected articles, build content pillars: a comprehensive hub on a core topic, with supporting cluster content that links back to it.",
        "details": {
            "explanation": "Pillar page: a long, comprehensive guide on a broad topic (2,000-5,000 words). Targets a competitive keyword.\n\nCluster content: 10-20 shorter articles on specific subtopics. Each links to the pillar.\n\nWhy it works: Google sees a network of related content. Pillar page gets authority from clusters. Clusters rank for long-tail terms.\n\nExample structure:\nPillar: 'Complete Guide to Email Marketing'\nClusters: 'Email subject line best practices' / 'How to segment an email list' / 'Email marketing metrics explained' / 'Best email marketing tools'",
            "example": "HubSpot's content strategy is entirely pillar-based. Every major marketing topic has a comprehensive hub page. Hundreds of cluster articles link to each hub. Result: HubSpot ranks for thousands of marketing keywords with this architecture.",
            "whyItMatters": "Topical authority wins in modern SEO. Publishing 100 random articles beats scattered coverage. Owning one topic deeply beats shallow coverage of ten.",
        },
        "points": 10,
        "order": 3,
    },
    {
        "card_id": "a1",
        "card_type": "action",
        "title": "Build Your Content Pillar Map",
        "content": "Choose one topic relevant to your business. Define 1 pillar page topic and 8 cluster article ideas. For each cluster, find a real keyword (use Ubersuggest free tier) with volume and difficulty.",
        "details": {
            "timeLimit": "25 minutes",
            "expectedOutput": "Pillar topic + target keyword + estimated search volume.\n8 cluster ideas with: title, target keyword, search volume, difficulty.\nLabel each cluster by intent type: informational, commercial, or transactional.",
            "instructorTip": "Use Ubersuggest.com (free) or type your topic into Google and look at 'People also ask' and 'Related searches' for cluster ideas. Those suggestions are real searches — Google is showing you the keyword research.",
        },
        "points": 20,
        "order": 4,
    },
    {
        "card_id": "q1",
        "card_type": "quiz",
        "title": "Keyword Intent Quiz",
        "content": "A user searches 'best project management tools for freelancers'. What is the search intent?",
        "details": {
            "options": [
                "Informational — they want to learn about project management",
                "Navigational — they want to find a specific website",
                "Commercial — they are researching options before making a decision",
                "Transactional — they are ready to buy right now",
            ],
            "correctAnswer": 2,
            "explanation": "Commercial intent: the word 'best' signals comparison research. The user is evaluating options, not ready to buy yet. The right content type: a comparison article listing top tools with pros/cons. Not a purchase page (transactional) and not a definition article (informational).",
        },
        "points": 15,
        "order": 5,
    },
    {
        "card_id": "k4",
        "card_type": "knowledge",
        "title": "SEO Writing — Structure That Ranks",
        "content": "Google rewards content that satisfies search intent completely. Structure your articles to match how Google reads them and how humans skim them.",
        "details": {
            "explanation": "SEO article structure:\n1. Title tag: include keyword, under 60 characters\n2. Meta description: 150-160 chars, include keyword, compelling to click\n3. H1: matches title tag closely\n4. Introduction: hook + what they will learn + answer the question briefly (featured snippet bait)\n5. H2s: main sections, each targeting a related keyword\n6. H3s: sub-sections\n7. Images: descriptive alt text with keyword\n8. Internal links: link to 2-3 related articles\n9. Conclusion: summarize + CTA\n\nIdeal length: match the top 3 ranking articles for your keyword.",
            "example": "Featured snippet strategy: answer the target question in 40-60 words in the first 200 words of your article. Format as a definition or numbered list. Google often pulls this into position zero — above all other results.",
            "whyItMatters": "Ranking position 1 gets 27.6% of clicks. Position 2 gets 15.8%. Position 10 gets 2.5%. Structure is not vanity — it is the difference between traffic and invisibility.",
        },
        "points": 10,
        "order": 6,
    },
    {
        "card_id": "q2",
        "card_type": "quiz",
        "title": "Content Pillar Quiz",
        "content": "What is the PRIMARY SEO purpose of building content pillars and clusters?",
        "details": {
            "options": [
                "To write more content faster",
                "To build topical authority — signaling to Google that you comprehensively cover a topic",
                "To reduce keyword cannibalization",
                "To improve page load speed",
            ],
            "correctAnswer": 1,
            "explanation": "Topical authority is the goal: Google rewards sites that cover a topic comprehensively over those that have one good article. The pillar-cluster model signals expertise and depth. The internal linking structure also passes authority between related pages.",
        },
        "points": 15,
        "order": 7,
    },
    {
        "card_id": "d1",
        "card_type": "discussion",
        "title": "Content That Changed Your Mind",
        "content": "Name a piece of content — article, video, podcast, newsletter — that genuinely changed how you think about something in your field. Why was it effective? What can you take from it for your own content?",
        "details": {
            "discussionGoal": "The best content education comes from reverse-engineering content that moved you. Articulating why it worked builds intuition for creating content that moves others.",
            "followUp": "What is the content you are most proud of creating — or most want to create? What is stopping you from publishing it this week?",
        },
        "points": 15,
        "order": 8,
    },
    {
        "card_id": "a2",
        "card_type": "action",
        "title": "Write a Featured Snippet-Optimized Introduction",
        "content": "Choose one of your cluster article ideas. Write the first 250 words of the article: a hook, a 50-word direct answer to the target question (featured snippet format), and an outline of what the full article will cover.",
        "details": {
            "timeLimit": "25 minutes",
            "expectedOutput": "250-word article opening.\nThe 50-word answer clearly labeled 'Featured Snippet Section'.\nAn H2 outline showing the full article structure (5-7 sections).\nTarget keyword mentioned naturally in the first sentence.",
            "instructorTip": "The 50-word answer must directly answer the question someone would ask. Start with the answer — not 'In this article, we will cover...' Google rewards directness. Readers reward it too.",
        },
        "points": 25,
        "order": 9,
    },
    {
        "card_id": "p1",
        "card_type": "power",
        "title": "Content Audit Challenge",
        "content": "Play this card to audit a real website's content strategy: pick any company's blog and analyze 5 articles. Rate each on: keyword targeting, SEO structure, content depth, and call to action. Post your findings.",
        "details": {
            "usageRule": "Choose any company blog (competitor or brand you admire). Analyze 5 articles. For each: does it target a keyword? Does it have proper H1/H2 structure? Is the intent match correct? What grade do you give it (A/B/C/D)?",
            "learningEffect": "Auditing others content is 10x faster than learning from tutorials. You see real decisions, real results, and real mistakes — in minutes.",
        },
        "points": 0,
        "order": 10,
    },
]


class Command(BaseCommand):
    help = "Seed: Content Marketing Strategy"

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

        ar_file = Path(__file__).parent / "seed_c36_ar.json"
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
