from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.utils import timezone
from api.courses.models import CourseCategory, Course, Card

User = get_user_model()
COURSE = {
    "title": "CV & LinkedIn Mastery",
    "slug": "cv-linkedin-mastery",
    "subtitle": "Land More Interviews in Less Time",
    "description": "Your CV and LinkedIn profile are your first impression. Most people write them wrong — listing duties instead of achievements, ignoring keywords, and missing the human element that gets a callback. This course rewrites both from the ground up.",
    "category_slug": "niche",
    "difficulty": "beginner",
    "pricing_type": "one_time",
    "price": "34.00",
    "duration_hours": 4,
    "age_group": "18+",
    "language": "en",
    "learning_outcomes": [
        "Write achievement-based bullet points using the CAR formula",
        "Optimize your CV for Applicant Tracking Systems (ATS)",
        "Build a LinkedIn profile that ranks in recruiter searches",
        "Write a summary that makes someone want to read further",
        "Get referrals and warm introductions through LinkedIn",
    ],
    "status": "published",
    "is_featured": False,
}
CARDS = [
    {
        "card_id": "k1",
        "card_type": "knowledge",
        "title": "Duties vs Achievements — The Biggest CV Mistake",
        "content": "Most CVs list job duties. Hiring managers want achievements. Duties tell them what you were supposed to do. Achievements prove what you actually did.",
        "details": {
            "explanation": "The CAR formula for achievement bullets:\nContext: the situation\nAction: what you specifically did\nResult: the measurable outcome\n\nDuty: 'Responsible for managing social media accounts.'\nAchievement: 'Grew Instagram following from 2,000 to 28,000 in 9 months by implementing a daily Reels strategy, increasing lead generation by 40%.'\n\nSame job. The achievement version shows impact, scale, and method.",
            "example": "Before: 'Led development of new features.'\nAfter: 'Led a team of 4 engineers to ship a real-time notification system 2 weeks ahead of schedule, reducing customer support tickets by 35%.'\n\nEvery bullet should answer: so what? How many? By how much? Compared to what?",
            "whyItMatters": "Recruiters spend an average of 7 seconds on a CV before deciding to read or discard. Achievement bullets make those 7 seconds count.",
        },
        "points": 10,
        "order": 1,
        "is_preview": True,
    },
    {
        "card_id": "k2",
        "card_type": "knowledge",
        "title": "ATS — Writing for the Algorithm First",
        "content": "75% of CVs are rejected by Applicant Tracking Systems before a human sees them. Knowing how ATS works is not cheating — it's essential.",
        "details": {
            "explanation": "How ATS works:\n1. Scans your CV for keywords from the job description\n2. Scores your CV on keyword match\n3. Only high-scoring CVs reach a human\n\nATS rules:\n- Use standard section headings: Work Experience, Education, Skills\n- Avoid tables, columns, headers/footers — ATS can't parse them\n- Include exact keywords from the job description\n- Use the job title they use (if you were 'Growth Engineer', use their title 'Product Manager' if that's what they're hiring)\n- Save as .docx or .pdf (check which they prefer)",
            "example": "Job requires: 'Experience with Agile methodologies and Jira.'\nYour CV says: 'Used Scrum in fast-paced environments with project tracking tools.'\nATS score: 0 for Agile and Jira — even though you have the experience.\n\nFix: 'Managed sprints using Agile/Scrum methodology with Jira for backlog management.'\nATS score: match on Agile, Scrum, and Jira.",
            "whyItMatters": "You can be the most qualified candidate and never get an interview because an algorithm filtered you out. ATS optimization is the minimum viable step before applying anywhere.",
        },
        "points": 10,
        "order": 2,
    },
    {
        "card_id": "k3",
        "card_type": "knowledge",
        "title": "LinkedIn Profile — Rank in Recruiter Searches",
        "content": "LinkedIn's search algorithm ranks profiles like Google ranks websites. The right keywords in the right places put you in front of recruiters who are actively searching for your skills.",
        "details": {
            "explanation": "LinkedIn SEO — what to optimize:\n\n1. Headline (most important): not just your job title. Include keywords + value.\n   Bad: 'Software Engineer at Company X'\n   Good: 'Full-Stack Developer | React · NestJS · PostgreSQL | Building scalable web products'\n\n2. About section: write in first person. First 3 lines are visible without clicking 'more' — make them count.\n\n3. Experience: use CAR bullets. Same as CV.\n\n4. Skills section: add all relevant skills. Endorsements boost ranking.\n\n5. URL: customize to linkedin.com/in/yourname — removes random numbers.",
            "example": "A recruiter searches: 'React developer Cairo.'\nLinkedIn returns profiles where 'React' appears in: headline + current title + skills + about + experience.\nA profile with 'React' in only the skills section ranks lower than one with 'React' in headline + experience + skills.",
            "whyItMatters": "500 million people are on LinkedIn. 40 million jobs are posted per year. Recruiters search every day. Your profile is either showing up or it isn't — there's no middle ground.",
        },
        "points": 10,
        "order": 3,
    },
    {
        "card_id": "a1",
        "card_type": "action",
        "title": "Rewrite 3 CV Bullets",
        "content": "Take 3 bullet points from your current CV (or write new ones if you don't have one). Rewrite each using the CAR formula. Every bullet must include at least one number.",
        "details": {
            "timeLimit": "20 minutes",
            "expectedOutput": "3 before/after pairs.\nEach 'after' bullet: Context (1 phrase) + Action (what you did) + Result (number).\nLabel each: C / A / R",
            "instructorTip": "Can't find numbers? Estimate and note it: 'Reduced onboarding time by approximately 40%.'\nTypes of numbers to include: time saved, revenue generated, cost reduced, team size, user count, percentage improvement, ranking achieved.\n\nIf you truly have no numbers, describe scale: 'across 3 countries', 'for a team of 50', 'handling $2M in transactions'.",
        },
        "points": 20,
        "order": 4,
    },
    {
        "card_id": "q1",
        "card_type": "quiz",
        "title": "ATS Optimization Quiz",
        "content": "Which CV format is MOST likely to be correctly parsed by an Applicant Tracking System?",
        "details": {
            "options": [
                "A visually designed CV with two columns and icons",
                "A simple single-column CV with standard section headings saved as .docx",
                "A CV embedded in a table for clean alignment",
                "A CV with your photo and a creative header design",
            ],
            "correctAnswer": 1,
            "explanation": "Single-column, standard headings, .docx format is ATS-safe. Two-column layouts confuse ATS parsing order. Tables are often read incorrectly. Photos and creative headers add HTML elements that break parsers. Simple and standard wins every time for ATS.",
        },
        "points": 15,
        "order": 5,
    },
    {
        "card_id": "k4",
        "card_type": "knowledge",
        "title": "The LinkedIn Summary — Your 2,000 Character Pitch",
        "content": "The About section is the only place on LinkedIn where you control the narrative completely. Most people waste it with 'I am a passionate professional.' Here's how to make it work.",
        "details": {
            "explanation": "About section structure (5 paragraphs, 300-500 words):\n\n1. Hook: A bold statement, surprising fact, or problem you solve. NOT 'Hi, I'm [name].'\n2. Story: 1-3 sentences on how you got here. Make it human.\n3. What you do: specific skills, technologies, domains.\n4. Results: 2-3 achievements with numbers.\n5. CTA: what you want — open to opportunities, speaking engagements, collaborations.",
            "example": "Bad About: 'I am a passionate software developer with 5 years of experience who loves building things and working in teams.'\n\nGood About: 'I build the backend systems that keep products running at 3am when nobody's watching. Over the last 5 years I've shipped APIs handling 2M+ requests/day, cut infrastructure costs by $40k/year at [Company], and trained 3 junior engineers who are now senior developers at top companies. Currently open to senior backend roles at product companies that care about reliability as much as features.'\n\nSame person. Different gravity.",
            "whyItMatters": "LinkedIn reports that profiles with complete About sections get 4x more profile views and 2x more InMail messages from recruiters.",
        },
        "points": 10,
        "order": 6,
    },
    {
        "card_id": "q2",
        "card_type": "quiz",
        "title": "Headline Quiz",
        "content": "Which LinkedIn headline is most effective for a data analyst seeking new opportunities?",
        "details": {
            "options": [
                "Data Analyst",
                "Data Analyst at XYZ Corp",
                "Data Analyst | SQL · Python · Tableau | Turning messy data into business decisions",
                "Passionate data professional looking for exciting opportunities",
            ],
            "correctAnswer": 2,
            "explanation": "Option C wins: job title (for search ranking) + skills (keywords recruiters search for) + value proposition (what you do for the business). Option A is too generic. Option B is just your current job. Option D is vague and adds no keywords.",
        },
        "points": 15,
        "order": 7,
    },
    {
        "card_id": "d1",
        "card_type": "discussion",
        "title": "Your CV/LinkedIn Honest Review",
        "content": "Share your current LinkedIn headline and one CV bullet point. The group gives honest feedback: does the headline have keywords? Does the bullet have a result? What is the single highest-impact change to make?",
        "details": {
            "discussionGoal": "Public CV review accelerates improvement 10x over self-review. You can't see your own blind spots. Others can. This discussion is a peer review session.",
            "followUp": "After getting feedback: make the changes within 24 hours and share the updated version. Speed of implementation after feedback is what separates learners who improve from those who just collect advice.",
        },
        "points": 15,
        "order": 8,
    },
    {
        "card_id": "a2",
        "card_type": "action",
        "title": "Write Your LinkedIn About Section",
        "content": "Write a complete LinkedIn About section using the 5-paragraph structure. Maximum 500 words. It must include: a hook (not your name), your story, specific skills, at least 2 numbered achievements, and a CTA.",
        "details": {
            "timeLimit": "30 minutes",
            "expectedOutput": "500 words max, 5 paragraphs labeled: Hook / Story / Skills / Results / CTA.\nAt least 2 numbers in the Results paragraph.\nThe hook must NOT start with 'I' or 'Hi'.",
            "instructorTip": "Read it aloud. Does it sound like a human or a corporate bio?\nTest: would your smartest friend send this to a recruiter on your behalf?\nIf you'd be embarrassed for a friend to read it, rewrite it.",
        },
        "points": 25,
        "order": 9,
    },
    {
        "card_id": "p1",
        "card_type": "power",
        "title": "The Warm Intro Challenge",
        "content": "Play this card for the highest-leverage career move: identify 3 people on LinkedIn who work at companies you want to work with. Write a personalized connection message for each. Share all 3 in the discussion.",
        "details": {
            "usageRule": "Post 3 LinkedIn connection messages (one per target). Each must be personalized — mention something specific about their work. No generic 'I'd like to add you to my network.' Others rate: would they accept this? Why or why not?",
            "learningEffect": "80% of jobs are filled through network connections before they're publicly posted. Cold outreach quality determines whether you access that hidden job market. Writing 3 messages publishes your skill and gets immediate feedback.",
        },
        "points": 0,
        "order": 10,
    },
]


class Command(BaseCommand):
    help = "Seed: CV & LinkedIn Mastery"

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

        ar_file = Path(__file__).parent / "seed_c30_ar.json"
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
