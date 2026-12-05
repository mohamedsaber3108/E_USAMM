"""
Management command to seed Course 2: Get Clients Fast
Usage: python manage.py seed_course_2 [--clear]
"""

from django.core.management.base import BaseCommand
from django.utils import timezone
from api.courses.models import Course, Card, CourseCategory
from api.users.models import User

COURSE_INFO = {
    "title": "Get Clients Fast — Outreach, Proposals & Closing",
    "slug": "get-clients-fast-outreach-proposals-closing",
    "subtitle": "Outreach, Proposals & Closing",
    "description": "Stop waiting for clients to find you. This course teaches proven outreach strategies, proposal frameworks that win, and closing techniques that convert prospects into paying clients — fast.",
    "difficulty": "intermediate",
    "duration_hours": 6,
    "age_group": "18-35",
    "language": "en",
    "pricing_type": "free",
    "price": 0,
    "status": "published",
    "is_featured": True,
    "learning_outcomes": [
        "Build a repeatable client acquisition system",
        "Write cold outreach messages that get replies",
        "Create proposals that close at 50%+ rate",
        "Handle objections and negotiate confidently",
        "Build a referral engine for passive leads",
    ],
}

CARDS = [
    # ── Knowledge Cards (k1-k10) ──
    {
        "card_id": "k1",
        "card_type": "knowledge",
        "title": "The Outreach Mindset Shift",
        "content": "You're not begging for work. You're offering to solve an expensive problem. That one reframe changes everything.",
        "details": {
            "explanation": "Most freelancers approach outreach from a place of need: 'Please hire me.' Top earners approach from a place of value: 'I noticed a problem costing you money — here's how I'd fix it.' Same action, completely different energy and results.",
            "example": "Instead of 'I'm a web designer looking for clients', try 'I noticed your checkout page has 3 friction points that are likely costing you $X/month in abandoned carts.'",
            "whyItMatters": "Clients respond to people who understand their problems, not people who need their money. Value-first outreach gets 5-10x higher response rates.",
        },
        "points": 15,
        "order": 1,
        "is_preview": True,
    },
    {
        "card_id": "k2",
        "card_type": "knowledge",
        "title": "The 3 Client Channels",
        "content": "All clients come from 3 channels: Outbound (you find them), Inbound (they find you), and Referral (others send them). You need all three.",
        "details": {
            "explanation": "Outbound is fastest but most effort. Inbound is scalable but slow to build. Referrals are highest quality but unpredictable. A healthy freelance business has all three running simultaneously.",
            "example": "Month 1-3: 80% outbound, 20% referral. Month 4-6: 50% outbound, 30% inbound, 20% referral. Month 12+: 30% outbound, 40% inbound, 30% referral.",
            "whyItMatters": "Relying on one channel is fragile. Diversification means you never have feast-or-famine cycles.",
        },
        "points": 15,
        "order": 2,
    },
    {
        "card_id": "k3",
        "card_type": "knowledge",
        "title": "The Dream 100 Strategy",
        "content": "List 100 dream clients. Engage with 10 per week. Land 1-2 per month. That's a six-figure freelance business.",
        "details": {
            "explanation": "The Dream 100 comes from Chet Holmes. Instead of spraying messages everywhere, identify your 100 ideal clients and systematically build relationships. Engage with their content, provide value, THEN pitch.",
            "example": "Week 1: Comment thoughtfully on 10 prospects' LinkedIn posts. Week 2: Share their content with your take. Week 3: Send a personalized DM referencing your engagement. Week 4: Pitch.",
            "whyItMatters": "Warm outreach converts 10x better than cold. The Dream 100 turns cold prospects into warm leads before you ever pitch.",
        },
        "points": 20,
        "order": 3,
    },
    {
        "card_id": "k4",
        "card_type": "knowledge",
        "title": "The Perfect Cold Message Formula",
        "content": "Compliment → Observation → Value → CTA. Four lines. No fluff. No 'I hope this finds you well.'",
        "details": {
            "explanation": "Line 1: Genuine, specific compliment (proves you did research). Line 2: Observation about their business (shows expertise). Line 3: Value statement (what you could do for them). Line 4: Low-friction CTA (not 'hop on a call' — too aggressive).",
            "example": "'Loved your recent product launch video — the storytelling was sharp. I noticed your landing page doesn't match that energy though; the copy undersells the product. I put together 3 quick headline alternatives that might boost conversions. Want me to send them over?'",
            "whyItMatters": "Short, specific, value-driven messages get 3-5x more responses than long generic pitches. Respect their time and prove your skill in the message itself.",
        },
        "points": 20,
        "order": 4,
        "is_preview": True,
    },
    {
        "card_id": "k5",
        "card_type": "knowledge",
        "title": "The Loom Audit Technique",
        "content": "Record a 3-minute screen share analyzing a prospect's website/content. Send it free. This one technique has a 40%+ response rate.",
        "details": {
            "explanation": "A Loom video is personal, shows effort, and demonstrates your expertise in action. You're not telling them you're good — you're SHOWING them. It's irresistible because it's free consulting they didn't ask for.",
            "example": "Record yourself reviewing their website: 'Here are 3 things I'd change on your homepage to increase conversions...' Keep it under 3 minutes, be constructive not critical, and end with a soft CTA.",
            "whyItMatters": "Video creates trust faster than any text. It shows your face, your expertise, and your communication style — all things clients evaluate before hiring.",
        },
        "points": 20,
        "order": 5,
    },
    {
        "card_id": "k6",
        "card_type": "knowledge",
        "title": "Proposal Anatomy: The Winning Structure",
        "content": "A winning proposal has 5 sections: Problem Summary, Proposed Solution, Process & Timeline, Investment, and Next Steps. Nothing else.",
        "details": {
            "explanation": "Problem Summary proves you listened. Proposed Solution shows your thinking. Process & Timeline sets expectations. Investment frames price as an investment. Next Steps removes friction. Skip the 10-page company history — nobody reads it.",
            "example": "1-page proposal: 'You told me [problem]. Here's what I'd do [solution]. Here's how [3-step process over 4 weeks]. Investment: $X. Next step: Reply 'go' and I'll send the contract.'",
            "whyItMatters": "Long proposals get skimmed. Short, focused proposals get read and signed. The best proposal is the one that makes saying yes easy.",
        },
        "points": 15,
        "order": 6,
    },
    {
        "card_id": "k7",
        "card_type": "knowledge",
        "title": "The Anchoring Price Strategy",
        "content": "Always present 3 options: Basic, Standard, Premium. The middle one should be what you actually want them to buy.",
        "details": {
            "explanation": "Anchoring bias: the premium option makes the standard look reasonable. The basic option makes them feel like they're missing out. Most clients pick the middle — which is exactly where you want them.",
            "example": "Basic ($2K): Landing page only. Standard ($5K): Landing page + email sequence + A/B testing. Premium ($10K): Full funnel build + 3 months optimization. 80% pick Standard.",
            "whyItMatters": "Single-price proposals get 'too expensive' or 'let me think about it.' Three-tier proposals get 'I'll take the middle one.' You close faster and at higher rates.",
        },
        "points": 20,
        "order": 7,
    },
    {
        "card_id": "k8",
        "card_type": "knowledge",
        "title": "Objection Handling Framework: LAER",
        "content": "Listen → Acknowledge → Explore → Respond. Never argue. Never get defensive. Objections are buying signals in disguise.",
        "details": {
            "explanation": "Listen fully (don't interrupt). Acknowledge their concern ('That makes sense'). Explore deeper ('What specifically concerns you about…?'). Respond with evidence or reframe. Objections mean they're considering you — indifferent prospects just ghost.",
            "example": "Client: 'It's too expensive.' You: 'I hear you — budget matters. What were you expecting to invest? [Explore] ... For context, my last client saw a 3x return in the first month. Would a phased approach work better for your budget?'",
            "whyItMatters": "Most freelancers panic at objections and discount immediately. LAER turns objections into deeper conversations that often lead to BIGGER deals.",
        },
        "points": 15,
        "order": 8,
    },
    {
        "card_id": "k9",
        "card_type": "knowledge",
        "title": "The Follow-Up Fortune",
        "content": "80% of deals close between the 5th and 12th follow-up. Most freelancers stop after 1. Be persistent, not annoying.",
        "details": {
            "explanation": "Follow-up isn't pestering — it's professionalism. Space them out (3 days, 1 week, 2 weeks, 1 month). Each follow-up should add new value: a relevant article, a case study, a new idea. Never just say 'checking in.'",
            "example": "Follow-up 1 (3 days): 'Quick thought — I saw [competitor] just launched [X]. Here's how you could differentiate...' Follow-up 2 (1 week): Share a relevant case study. Follow-up 3 (2 weeks): 'Last one from me — just finished a similar project, here are the results...'",
            "whyItMatters": "People are busy, not uninterested. Consistent, value-added follow-up separates professionals from amateurs. It's where the real money is.",
        },
        "points": 15,
        "order": 9,
    },
    {
        "card_id": "k10",
        "card_type": "knowledge",
        "title": "The Referral Engine",
        "content": "Don't wait for referrals — engineer them. Ask at the peak of client happiness, make it easy, and reward it.",
        "details": {
            "explanation": "The best time to ask: right after delivering great results. The best way to ask: be specific ('Do you know any other [specific role] who struggles with [specific problem]?'). Make referring easy: give them a message they can forward.",
            "example": "'I just wrapped up your project and I'm thrilled with the results. I'm looking to work with 2 more [type of business] this quarter. Do you know anyone who might need [specific service]? Happy to offer them a free audit as a courtesy to you.'",
            "whyItMatters": "Referred clients close 4x faster, pay higher rates, and are easier to work with. A referral engine is the ultimate competitive advantage.",
        },
        "points": 20,
        "order": 10,
    },
    # ── Quiz Cards (q1-q10) ──
    {
        "card_id": "q1",
        "card_type": "quiz",
        "title": "Outreach Mindset",
        "content": "The most effective outreach approach positions you as:",
        "details": {
            "options": [
                "Someone who needs work",
                "A problem-solver offering value",
                "The cheapest option available",
                "An expert listing credentials",
            ],
            "correctAnswer": 1,
            "explanation": "Value-first outreach positions you as someone who solves expensive problems, not someone who needs a job. This reframe dramatically increases response rates.",
        },
        "points": 10,
        "order": 11,
    },
    {
        "card_id": "q2",
        "card_type": "quiz",
        "title": "Client Channel Mix",
        "content": "For a new freelancer (months 1-3), the primary client channel should be:",
        "details": {
            "options": [
                "Inbound content marketing",
                "Outbound outreach",
                "Referrals only",
                "Job boards exclusively",
            ],
            "correctAnswer": 1,
            "explanation": "Outbound is fastest when starting. Inbound takes months to build momentum. Start with 80% outbound, then gradually shift as inbound and referrals kick in.",
        },
        "points": 10,
        "order": 12,
    },
    {
        "card_id": "q3",
        "card_type": "quiz",
        "title": "Dream 100 Timing",
        "content": "In the Dream 100 strategy, when should you pitch a prospect?",
        "details": {
            "options": [
                "Immediately in the first message",
                "After 2-3 weeks of engagement and value",
                "Only when they reach out first",
                "After exactly 100 interactions",
            ],
            "correctAnswer": 1,
            "explanation": "Warm up prospects with genuine engagement first (comment, share, provide value), then pitch. This turns cold outreach into warm conversations.",
        },
        "points": 10,
        "order": 13,
    },
    {
        "card_id": "q4",
        "card_type": "quiz",
        "title": "Cold Message Length",
        "content": "The ideal cold outreach message should be:",
        "details": {
            "options": [
                "A detailed 500-word pitch with portfolio links",
                "4-5 lines: compliment, observation, value, CTA",
                "A one-liner with a calendar link",
                "A formal business letter format",
            ],
            "correctAnswer": 1,
            "explanation": "Short, specific, and value-driven. Compliment → Observation → Value → Low-friction CTA. Respect their time and prove your skill in the message itself.",
        },
        "points": 10,
        "order": 14,
    },
    {
        "card_id": "q5",
        "card_type": "quiz",
        "title": "Loom Audit Success",
        "content": "Why does the Loom audit technique have such high response rates?",
        "details": {
            "options": [
                "Because video is trendy",
                "Because it demonstrates expertise through action, not claims",
                "Because it's longer than text",
                "Because prospects feel obligated to respond",
            ],
            "correctAnswer": 1,
            "explanation": "You're SHOWING your expertise, not telling. Video builds trust fast — prospects see your face, hear your thinking, and experience your communication style.",
        },
        "points": 10,
        "order": 15,
    },
    {
        "card_id": "q6",
        "card_type": "quiz",
        "title": "Proposal Best Practice",
        "content": "What should a winning proposal NOT include?",
        "details": {
            "options": [
                "Problem summary",
                "A 10-page company history",
                "Investment/pricing",
                "Clear next steps",
            ],
            "correctAnswer": 1,
            "explanation": "Nobody reads long company histories. A winning proposal is focused: Problem → Solution → Process → Investment → Next Steps. Make saying yes easy.",
        },
        "points": 10,
        "order": 16,
    },
    {
        "card_id": "q7",
        "card_type": "quiz",
        "title": "Pricing Psychology",
        "content": "In a 3-tier pricing strategy, most clients typically choose:",
        "details": {
            "options": [
                "The cheapest option",
                "The middle option",
                "The most expensive option",
                "They ask for a custom option",
            ],
            "correctAnswer": 1,
            "explanation": "Anchoring bias makes the middle option feel like the best value. The premium makes it look reasonable, the basic makes it feel incomplete. Design your middle tier as your ideal engagement.",
        },
        "points": 10,
        "order": 17,
    },
    {
        "card_id": "q8",
        "card_type": "quiz",
        "title": "Objection Reality",
        "content": "When a client raises an objection, it usually means:",
        "details": {
            "options": [
                "They're not interested",
                "They're considering you but need more information",
                "You should lower your price immediately",
                "The deal is lost",
            ],
            "correctAnswer": 1,
            "explanation": "Objections are buying signals. Indifferent prospects ghost you. If someone takes time to object, they're engaged. Use LAER to turn objections into deeper conversations.",
        },
        "points": 10,
        "order": 18,
    },
    {
        "card_id": "q9",
        "card_type": "quiz",
        "title": "Follow-Up Stats",
        "content": "What percentage of deals close after the 5th follow-up or later?",
        "details": {
            "options": ["20%", "40%", "60%", "80%"],
            "correctAnswer": 3,
            "explanation": "80% of deals close between the 5th and 12th touchpoint. Most freelancers give up after 1-2. Persistent, value-added follow-up is where the real money is.",
        },
        "points": 10,
        "order": 19,
    },
    {
        "card_id": "q10",
        "card_type": "quiz",
        "title": "Referral Timing",
        "content": "The best time to ask for a referral is:",
        "details": {
            "options": [
                "At the start of a project",
                "When sending the invoice",
                "Right after delivering great results",
                "6 months after project completion",
            ],
            "correctAnswer": 2,
            "explanation": "Ask at peak happiness — right after delivering great results. The client is excited, impressed, and most likely to think of someone who needs the same help.",
        },
        "points": 10,
        "order": 20,
    },
    # ── Action Cards (a1-a8) ──
    {
        "card_id": "a1",
        "card_type": "action",
        "title": "Dream 25 List",
        "content": "List 25 companies or people you'd LOVE to work with. Be specific: name, what they do, and why they need you.",
        "details": {
            "timeLimit": "7 minutes",
            "expectedOutput": "A list of 25 dream clients with company name, contact person, and the problem you'd solve for each",
            "instructorTip": "Start with 25 instead of 100. Quality over quantity. They should be able to find these people on LinkedIn within 5 minutes.",
        },
        "points": 20,
        "order": 21,
    },
    {
        "card_id": "a2",
        "card_type": "action",
        "title": "Cold Message Draft",
        "content": "Pick one prospect from your Dream 25. Write a 4-line cold message using the Compliment → Observation → Value → CTA formula.",
        "details": {
            "timeLimit": "5 minutes",
            "expectedOutput": "A ready-to-send cold outreach message under 100 words",
            "instructorTip": "Check for specificity. 'Great company' = fail. 'Loved your approach to X in your recent blog post' = pass.",
        },
        "points": 20,
        "order": 22,
    },
    {
        "card_id": "a3",
        "card_type": "action",
        "title": "3-Minute Loom Audit",
        "content": "Pick any prospect's website. Record a 3-minute Loom video with 3 specific improvement suggestions.",
        "details": {
            "timeLimit": "5 minutes (including recording)",
            "expectedOutput": "A Loom link with a clear, constructive 3-minute audit",
            "instructorTip": "Be constructive, not critical. Start with something they do well. End with a clear next step.",
        },
        "points": 25,
        "order": 23,
    },
    {
        "card_id": "a4",
        "card_type": "action",
        "title": "One-Page Proposal",
        "content": "Write a 1-page proposal for a fictional $5K project using the 5-section structure: Problem, Solution, Process, Investment, Next Steps.",
        "details": {
            "timeLimit": "8 minutes",
            "expectedOutput": "A complete, professional 1-page proposal ready for customization",
            "instructorTip": "Time-box each section to under 2 minutes. If they can't summarize in one page, they don't understand the project well enough.",
        },
        "points": 20,
        "order": 24,
    },
    {
        "card_id": "a5",
        "card_type": "action",
        "title": "3-Tier Pricing Builder",
        "content": "Design a 3-tier pricing table for your main service. Define what's in Basic, Standard, and Premium.",
        "details": {
            "timeLimit": "6 minutes",
            "expectedOutput": "A clear 3-tier pricing structure with differentiated value at each level",
            "instructorTip": "The middle tier should be the real offer. Basic should feel incomplete. Premium should feel luxurious but achievable.",
        },
        "points": 20,
        "order": 25,
    },
    {
        "card_id": "a6",
        "card_type": "action",
        "title": "Objection Roleplay",
        "content": "Write responses to these 3 common objections: 'Too expensive', 'I need to think about it', 'Can you do it cheaper?'",
        "details": {
            "timeLimit": "6 minutes",
            "expectedOutput": "3 LAER-framework responses that explore and reframe without discounting",
            "instructorTip": "Watch for immediate discounting — that's the #1 mistake. Push them to explore the objection first.",
        },
        "points": 15,
        "order": 26,
    },
    {
        "card_id": "a7",
        "card_type": "action",
        "title": "Follow-Up Sequence",
        "content": "Write a 5-email follow-up sequence for a prospect who hasn't responded. Each email must add new value.",
        "details": {
            "timeLimit": "8 minutes",
            "expectedOutput": "5 follow-up messages spaced over 4 weeks, each with unique value",
            "instructorTip": "Ban 'just checking in' and 'circling back'. Every follow-up must offer something new: insight, case study, idea.",
        },
        "points": 20,
        "order": 27,
    },
    {
        "card_id": "a8",
        "card_type": "action",
        "title": "Referral Script",
        "content": "Write the exact message you'd send to a happy client asking for referrals. Make it easy for them to say yes and forward.",
        "details": {
            "timeLimit": "4 minutes",
            "expectedOutput": "A copy-paste referral request message with a forwardable intro template",
            "instructorTip": "Include a message they can forward. Reduce friction to zero. The easier you make it, the more referrals you get.",
        },
        "points": 15,
        "order": 28,
    },
    # ── Discussion Cards (d1-d5) ──
    {
        "card_id": "d1",
        "card_type": "discussion",
        "title": "Outreach Anxiety",
        "content": "What's your biggest fear about reaching out to strangers? Where does that fear actually come from?",
        "details": {
            "discussionGoal": "Normalize outreach anxiety and reframe it as excitement about helping",
            "followUp": "What's the actual worst case? They ignore you. What's the best case? A $10K client. Is the risk worth it?",
        },
        "points": 10,
        "order": 29,
    },
    {
        "card_id": "d2",
        "card_type": "discussion",
        "title": "Pricing Confidence",
        "content": "Have you ever undercharged and regretted it? What happened and what did you learn?",
        "details": {
            "discussionGoal": "Build awareness of undercharging patterns and their real cost",
            "followUp": "What would you charge if you knew they'd say yes? Why aren't you charging that now?",
        },
        "points": 10,
        "order": 30,
    },
    {
        "card_id": "d3",
        "card_type": "discussion",
        "title": "The Ghosting Problem",
        "content": "How do you handle being ghosted after sending a proposal? Does it affect your confidence?",
        "details": {
            "discussionGoal": "Develop emotional resilience and systematic follow-up habits",
            "followUp": "What if ghosting isn't rejection — it's just bad timing? How would that change your follow-up approach?",
        },
        "points": 10,
        "order": 31,
    },
    {
        "card_id": "d4",
        "card_type": "discussion",
        "title": "Selling vs Serving",
        "content": "Do you see sales as 'selling' or 'serving'? How does your answer affect your results?",
        "details": {
            "discussionGoal": "Reframe sales as service — helping people solve problems they already have",
            "followUp": "If your best friend had the exact problem you solve, would you hesitate to offer help? Why is it different with strangers?",
        },
        "points": 10,
        "order": 32,
    },
    {
        "card_id": "d5",
        "card_type": "discussion",
        "title": "Saying Yes to Everything",
        "content": "Have you ever taken a project you knew was wrong for you? What happened?",
        "details": {
            "discussionGoal": "Learn that strategic 'no' leads to better 'yes' opportunities",
            "followUp": "What criteria would help you decide faster next time? What's your 'hell yes or no' filter?",
        },
        "points": 10,
        "order": 33,
    },
    # ── Power Cards (p1-p5) ──
    {
        "card_id": "p1",
        "card_type": "power",
        "title": "Phone a Friend",
        "content": "Ask any other player for help on your current challenge. If you both agree on the answer, you both get full points!",
        "details": {
            "usageRule": "Can be used once per game. Both players must contribute to the answer.",
            "learningEffect": "Collaboration is a superpower in freelancing. The best freelancers build networks, not silos.",
        },
        "points": 5,
        "order": 34,
    },
    {
        "card_id": "p2",
        "card_type": "power",
        "title": "Real-World Proof",
        "content": "Share a real outreach message, proposal, or client win from your actual freelance experience. Bonus points for vulnerability!",
        "details": {
            "usageRule": "Must be a real example from your own work. Group votes on whether it's valuable. If approved: +20 bonus points.",
            "learningEffect": "Real examples teach more than theory. Sharing your work builds accountability and trust.",
        },
        "points": 20,
        "order": 35,
    },
    {
        "card_id": "p3",
        "card_type": "power",
        "title": "Hot Seat",
        "content": "Put yourself on the hot seat: present your service to the group in 60 seconds. They play the client and ask tough questions.",
        "details": {
            "usageRule": "60 seconds max pitch, then 2 minutes of Q&A from the group. Survive = +25 points.",
            "learningEffect": "Practice makes permanent. The more you pitch under pressure, the more natural it becomes with real clients.",
        },
        "points": 25,
        "order": 36,
    },
    {
        "card_id": "p4",
        "card_type": "power",
        "title": "Double Down",
        "content": "Double the points on your next card — but if you get a quiz wrong, you lose double too!",
        "details": {
            "usageRule": "Must declare before drawing next card. Applies to any card type. Risk/reward is real.",
            "learningEffect": "Calculated risk-taking is essential in freelancing. Know when to bet big on yourself.",
        },
        "points": 0,
        "order": 37,
    },
    {
        "card_id": "p5",
        "card_type": "power",
        "title": "Swap Challenge",
        "content": "Swap your current challenge with any other player. They take yours, you take theirs!",
        "details": {
            "usageRule": "Can be used once. Must be played before answering. The other player cannot refuse.",
            "learningEffect": "Adaptability is key. In freelancing, you often have to pivot quickly and handle unexpected situations.",
        },
        "points": 5,
        "order": 38,
    },
]


class Command(BaseCommand):
    help = "Seed Course 2: Get Clients Fast (38 cards)"

    def add_arguments(self, parser):
        parser.add_argument(
            "--clear", action="store_true", help="Remove existing data first"
        )

    def handle(self, *args, **options):
        from api.courses.publish_guard import allow_ungated_publish

        with allow_ungated_publish():  # staff-only seed: curated courses are created as published
            return self._handle_seed(*args, **options)

    def _handle_seed(self, *args, **options):
        if options["clear"]:
            self.stdout.write("Clearing existing Course 2 data...")
            Course.objects.filter(slug=COURSE_INFO["slug"]).delete()
            self.stdout.write(self.style.SUCCESS("Cleared."))

        # Get or create instructor
        instructor, _ = User.objects.get_or_create(
            email="instructor@usam.com",
            defaults={
                "first_name": "USAM",
                "last_name": "Instructor",
                "is_staff": False,
            },
        )
        if not instructor.has_usable_password():
            instructor.set_password("instructor123")
            instructor.save()

        # Get or create category
        parent_cat, _ = CourseCategory.objects.get_or_create(
            slug="freelancing-career-path",
            defaults={
                "name": "Freelancing Career Path",
                "icon": "briefcase",
                "order": 1,
            },
        )
        sub_cat, _ = CourseCategory.objects.get_or_create(
            slug="client-acquisition",
            defaults={
                "name": "Client Acquisition",
                "parent": parent_cat,
                "icon": "users",
                "order": 2,
            },
        )
        self.stdout.write(f"  Categories: {parent_cat} > {sub_cat.name}")

        # Create course
        course, created = Course.objects.get_or_create(
            slug=COURSE_INFO["slug"],
            defaults={
                **{k: v for k, v in COURSE_INFO.items() if k != "slug"},
                "category": sub_cat,
                "subcategory": "Client Acquisition",
                "instructor": instructor,
                "published_at": timezone.now(),
            },
        )
        action_word = "Created" if created else "Found existing"
        self.stdout.write(f"  {action_word} course: {course.title}")

        # Create cards
        if created or not course.cards.exists():
            cards = []
            for c in CARDS:
                cards.append(
                    Card(
                        course=course,
                        card_id=c["card_id"],
                        card_type=c["card_type"],
                        title=c["title"],
                        content=c["content"],
                        details=c.get("details", {}),
                        points=c["points"],
                        order=c["order"],
                        is_preview=c.get("is_preview", False),
                    )
                )
            Card.objects.bulk_create(cards)
            self.stdout.write(f"  Created {len(cards)} cards")
            course.calculate_totals()
        else:
            self.stdout.write(f"  Cards already exist ({course.cards.count()})")

        self.stdout.write(
            self.style.SUCCESS(
                f"\nDone! Course: {course.total_cards} cards, {course.total_points} total points"
            )
        )
