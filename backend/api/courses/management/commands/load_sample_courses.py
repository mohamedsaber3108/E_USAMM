"""
Management command to load sample course data matching the frontend template.
Usage: python manage.py load_sample_courses [--clear]
"""

import json
from django.core.management.base import BaseCommand
from django.utils import timezone
from api.courses.models import Course, Card, CourseCategory
from api.users.models import User

COURSE_INFO = {
    "title": "Find Your Why — Skills, Niche & Value Proposition",
    "slug": "find-your-why-skills-niche-value-proposition",
    "subtitle": "Skills, Niche & Value Proposition",
    "description": "This course helps freelancers identify their core skills and define a unique niche. Students will articulate their value proposition and understand their ideal client profile.",
    "difficulty": "intermediate",
    "duration_hours": 5,
    "age_group": "18-30",
    "language": "en",
    "pricing_type": "free",
    "price": 0,
    "status": "published",
    "is_featured": True,
    "learning_outcomes": [
        "Identify and categorize your transferable skills",
        "Define a profitable and sustainable niche",
        "Craft a compelling value proposition statement",
        "Build an ideal client profile (ICP)",
        "Position yourself uniquely in a crowded market",
    ],
}

CARDS = [
    # Knowledge Cards
    {
        "card_id": "k1",
        "card_type": "knowledge",
        "title": "The Skill Stack Framework",
        "content": "Your unique value comes from combining 2-3 skills, not mastering one. The intersection is where magic happens.",
        "details": {
            "explanation": "Think of skills as building blocks. A copywriter who understands SEO and psychology creates 10x more value than just a 'writer'. Your skill stack = your unfair advantage.",
            "example": "Design + Psychology + UX = Conversion-focused designer commanding $150+/hr vs $30/hr for 'graphic designer'",
            "whyItMatters": "Clients pay premium for rare combinations. Single skills are commodities; skill stacks are monopolies.",
        },
        "points": 15,
        "order": 1,
        "is_preview": True,
    },
    {
        "card_id": "k2",
        "card_type": "knowledge",
        "title": "Hard vs Soft Skills Matrix",
        "content": "Hard skills get you hired. Soft skills get you promoted and referred. You need both in your arsenal.",
        "details": {
            "explanation": "Hard skills: Specific, teachable (coding, design, writing). Soft skills: Transferable, behavior-based (communication, problem-solving, leadership). The sweet spot? Technical expertise wrapped in exceptional soft skills.",
            "example": "A developer who codes well = replaceable. A developer who codes well + explains complex concepts simply + meets deadlines = irreplaceable.",
            "whyItMatters": "80% of freelancers compete on hard skills. The top 20% win on soft skills. Be in the 20%.",
        },
        "points": 15,
        "order": 2,
    },
    {
        "card_id": "k3",
        "card_type": "knowledge",
        "title": "The T-Shaped Professional",
        "content": "Go deep in one area (the vertical bar) and broad in related areas (the horizontal bar). This is the modern professional's secret weapon.",
        "details": {
            "explanation": "Depth = expertise and credibility. Breadth = versatility and understanding. The T-shape lets you lead specialized projects while collaborating across disciplines.",
            "example": "A T-shaped content marketer: Deep in long-form content, broad in SEO, email marketing, social media, and analytics.",
            "whyItMatters": "Generalists get stuck at low rates. Pure specialists get pigeonholed. T-shaped pros get the best projects and rates.",
        },
        "points": 15,
        "order": 3,
    },
    {
        "card_id": "k4",
        "card_type": "knowledge",
        "title": "The Niche Sweet Spot Formula",
        "content": "Perfect Niche = (Your Skills + Your Passion + Market Demand) - Oversaturated Markets",
        "details": {
            "explanation": "Skills alone aren't enough. Passion keeps you going when it's hard. Demand means people will pay. Avoiding saturation means you can actually compete.",
            "example": "Love fitness + skilled at video editing + demand for vertical content = TikTok/Reels editor for fitness coaches. Specific, passionate, profitable.",
            "whyItMatters": "A niche without all four elements will either bore you, starve you, or exhaust you. The formula prevents all three.",
        },
        "points": 20,
        "order": 4,
        "is_preview": True,
    },
    {
        "card_id": "k5",
        "card_type": "knowledge",
        "title": "The Riches in Niches Principle",
        "content": "The narrower your focus, the higher your rates and the easier your marketing. Specificity is profitability.",
        "details": {
            "explanation": "When you serve everyone, you serve no one well. When you serve a specific audience with a specific solution, you become the obvious choice—and obvious choices command premium prices.",
            "example": "'Web designer' = $2,000 websites. 'E-commerce designer for sustainable fashion brands' = $15,000 websites. Same skills, different positioning.",
            "whyItMatters": "Narrow niches have less competition, more referrals, and clients who self-qualify. You work less and earn more.",
        },
        "points": 20,
        "order": 5,
    },
    {
        "card_id": "k6",
        "card_type": "knowledge",
        "title": "The Problem-Solution Bridge",
        "content": "Clients don't buy services. They buy solutions to problems that keep them up at night. Your job: be the bridge.",
        "details": {
            "explanation": "Stop selling 'what you do' and start selling 'what problems you solve'. The problem is the client's pain. The solution is their desired outcome. You're the bridge between the two.",
            "example": "Don't sell 'logo design'. Sell 'a brand identity that makes your premium pricing feel justified to customers.'",
            "whyItMatters": "Problem-focused freelancers close 3x more clients because they speak the language of outcomes, not deliverables.",
        },
        "points": 15,
        "order": 6,
    },
    {
        "card_id": "k7",
        "card_type": "knowledge",
        "title": "The Value Proposition Canvas",
        "content": "Your VP has 3 parts: WHO you help, WHAT problem you solve, and WHY you're different. Miss one, and you're forgettable.",
        "details": {
            "explanation": "WHO = Your ideal client (specific!). WHAT = Their burning problem and your solution. WHY = Your unique mechanism, approach, or advantage. All three must be crystal clear.",
            "example": "I help [SaaS startups] [convert free users to paid] through [behavior-triggered email sequences based on product usage data].",
            "whyItMatters": "A complete VP filters out bad-fit clients, attracts ideal ones, and gives you a script for every sales conversation.",
        },
        "points": 20,
        "order": 7,
    },
    {
        "card_id": "k8",
        "card_type": "knowledge",
        "title": "The Ideal Client Profile (ICP)",
        "content": "Your ICP isn't just demographics. It's psychographics: their fears, desires, objections, and buying triggers.",
        "details": {
            "explanation": "Demographics tell you WHO to target. Psychographics tell you HOW to reach them. Know their language, their watering holes, their decision-making process.",
            "example": "ICP: 'Marketing director at B2B SaaS, 50-200 employees, frustrated with agency overhead, values speed over perfection, makes decisions in under 2 weeks.'",
            "whyItMatters": "A detailed ICP means your marketing writes itself. You know exactly what to say, where to say it, and who will respond.",
        },
        "points": 15,
        "order": 8,
    },
    {
        "card_id": "k9",
        "card_type": "knowledge",
        "title": "The Anti-Client Filter",
        "content": "Knowing who you DON'T want is as important as knowing who you do. Red flags are profit protectors.",
        "details": {
            "explanation": "Bad clients cost more than they pay: scope creep, endless revisions, late payments, energy drain. Define your red flags upfront and trust them.",
            "example": "Anti-client: 'Wants 5 rounds of revisions included', 'Asks for discount before seeing proposal', 'Can't articulate their goals', 'Has fired 3 freelancers this year.'",
            "whyItMatters": "One bad client can destroy a month's profit and motivation. Filtering saves money, time, and sanity.",
        },
        "points": 15,
        "order": 9,
    },
    {
        "card_id": "k10",
        "card_type": "knowledge",
        "title": "The Positioning Statement Formula",
        "content": "Unlike [competitors], I [unique approach] for [specific audience] so they can [desired outcome].",
        "details": {
            "explanation": "This formula forces differentiation. You can't hide behind vague claims. It positions you against alternatives while highlighting your unique value.",
            "example": "Unlike traditional branding agencies, I deliver complete brand identities in 5 days for funded startups so they can launch faster without sacrificing quality.",
            "whyItMatters": "Clear positioning = clear decisions. Clients immediately know if you're right for them. The right ones lean in, the wrong ones leave.",
        },
        "points": 20,
        "order": 10,
    },
    # Quiz Cards
    {
        "card_id": "q1",
        "card_type": "quiz",
        "title": "Skill Stack Quiz",
        "content": "What makes a skill stack more valuable than individual skills?",
        "details": {
            "options": [
                "Having more skills listed on your resume",
                "The unique intersection creates rare, high-value combinations",
                "Clients prefer generalists over specialists",
                "It takes less time to develop",
            ],
            "correctAnswer": 1,
            "explanation": "Skill stacks create value through rare combinations. The intersection of 2-3 complementary skills creates a unique offering that's harder to replicate and commands premium rates.",
        },
        "points": 10,
        "order": 11,
    },
    {
        "card_id": "q2",
        "card_type": "quiz",
        "title": "T-Shape True/False",
        "content": "True or False: A T-shaped professional should have equal depth in all areas.",
        "details": {
            "options": ["True", "False"],
            "correctAnswer": 1,
            "explanation": "False! T-shaped means DEEP in one area (the vertical) and BROAD in others (the horizontal). Equal depth in everything makes you a generalist, not a T-shaped expert.",
        },
        "points": 10,
        "order": 12,
    },
    {
        "card_id": "q3",
        "card_type": "quiz",
        "title": "Niche Formula",
        "content": "Which element is NOT part of the Niche Sweet Spot Formula?",
        "details": {
            "options": [
                "Your Skills",
                "Your Passion",
                "Market Demand",
                "Lowest Price Point",
            ],
            "correctAnswer": 3,
            "explanation": "Price isn't in the formula. The Sweet Spot = Skills + Passion + Demand - Saturation. Competing on price is actually a sign you HAVEN'T found your niche.",
        },
        "points": 10,
        "order": 13,
    },
    {
        "card_id": "q4",
        "card_type": "quiz",
        "title": "Value Proposition Components",
        "content": "A complete Value Proposition must include:",
        "details": {
            "options": [
                "WHO, WHAT, and HOW MUCH",
                "WHO, WHAT, and WHY different",
                "WHAT, WHERE, and WHEN",
                "WHO, HOW, and HOW LONG",
            ],
            "correctAnswer": 1,
            "explanation": "WHO you help, WHAT problem you solve, and WHY you're different. Price (how much) comes later. First, establish value and differentiation.",
        },
        "points": 10,
        "order": 14,
    },
    {
        "card_id": "q5",
        "card_type": "quiz",
        "title": "ICP Psychology",
        "content": "What's MORE important in an Ideal Client Profile?",
        "details": {
            "options": [
                "Demographics (age, location, company size)",
                "Psychographics (fears, desires, triggers)",
                "Both are equally important",
                "Neither matters if you have good skills",
            ],
            "correctAnswer": 1,
            "explanation": "Psychographics drive decisions. Demographics tell you WHO they are; psychographics tell you HOW to reach them and WHAT to say. Behavior beats biography.",
        },
        "points": 10,
        "order": 15,
    },
    {
        "card_id": "q6",
        "card_type": "quiz",
        "title": "Problem-Solution Focus",
        "content": "When pitching to clients, you should lead with:",
        "details": {
            "options": [
                "Your years of experience",
                "Your portfolio and past work",
                "The problem you solve and outcome you deliver",
                "Your pricing and packages",
            ],
            "correctAnswer": 2,
            "explanation": "Lead with their problem and desired outcome. Experience and portfolio support your claims, but the hook is always about THEM, not you.",
        },
        "points": 10,
        "order": 16,
    },
    {
        "card_id": "q7",
        "card_type": "quiz",
        "title": "Niche Width",
        "content": "As your niche gets narrower, your rates typically:",
        "details": {
            "options": [
                "Decrease because fewer clients",
                "Stay the same",
                "Increase because of specialization",
                "Become irrelevant",
            ],
            "correctAnswer": 2,
            "explanation": "Narrow niches = specialist rates. Less competition + deeper expertise + more relevant results = premium pricing power.",
        },
        "points": 10,
        "order": 17,
    },
    {
        "card_id": "q8",
        "card_type": "quiz",
        "title": "Anti-Client Benefit",
        "content": "Why should you define your 'anti-client'?",
        "details": {
            "options": [
                "To be more exclusive and premium",
                "To protect profit, time, and mental energy",
                "To have fewer projects",
                "To charge higher prices only",
            ],
            "correctAnswer": 1,
            "explanation": "Anti-clients drain resources without proportional returns. Identifying red flags protects your profitability, schedule, and wellbeing.",
        },
        "points": 10,
        "order": 18,
    },
    {
        "card_id": "q9",
        "card_type": "quiz",
        "title": "Soft Skills Value",
        "content": "Why do soft skills matter MORE than hard skills for long-term success?",
        "details": {
            "options": [
                "They're easier to learn",
                "They're what clients remember and refer you for",
                "They replace the need for technical skills",
                "They help you work faster",
            ],
            "correctAnswer": 1,
            "explanation": "Clients remember how you made them feel. Technical skills are expected; soft skills are what create referrals, repeat business, and premium positioning.",
        },
        "points": 10,
        "order": 19,
    },
    {
        "card_id": "q10",
        "card_type": "quiz",
        "title": "Positioning Power",
        "content": "The main purpose of a positioning statement is to:",
        "details": {
            "options": [
                "Impress clients with big words",
                "Instantly communicate your unique value and filter fit",
                "List all your services",
                "Justify high prices",
            ],
            "correctAnswer": 1,
            "explanation": "Positioning instantly communicates WHO you serve, WHAT you do differently, and WHY it matters. It's a filter that attracts the right clients and repels the wrong ones.",
        },
        "points": 10,
        "order": 20,
    },
    {
        "card_id": "q11",
        "card_type": "quiz",
        "title": "Skill Discovery",
        "content": "The best way to discover hidden skills is to:",
        "details": {
            "options": [
                "Take more online courses",
                "Ask others what you do effortlessly that they struggle with",
                "Copy successful freelancers",
                "Focus only on technical certifications",
            ],
            "correctAnswer": 1,
            "explanation": "Hidden skills are often invisible to you because they feel easy. Others see what you do effortlessly that they find difficult—that's where your gold is.",
        },
        "points": 10,
        "order": 21,
    },
    {
        "card_id": "q12",
        "card_type": "quiz",
        "title": "Market Validation",
        "content": "Before committing to a niche, you should:",
        "details": {
            "options": [
                "Build a full website and portfolio",
                "Validate demand by finding paying clients first",
                "Get a certification in that field",
                "Wait until you feel 100% ready",
            ],
            "correctAnswer": 1,
            "explanation": "Validate with real clients before investing heavily. Can you find 3-5 people willing to pay? If yes, you have a viable niche. If no, pivot fast.",
        },
        "points": 10,
        "order": 22,
    },
    {
        "card_id": "q13",
        "card_type": "quiz",
        "title": "Differentiation Method",
        "content": "The fastest way to differentiate from competitors is:",
        "details": {
            "options": [
                "Lower your prices",
                "Add more services",
                "Specialize in a specific outcome for a specific audience",
                "Get more testimonials",
            ],
            "correctAnswer": 2,
            "explanation": "Specificity beats everything. A specific outcome for a specific audience makes you incomparable instead of just better.",
        },
        "points": 10,
        "order": 23,
    },
    {
        "card_id": "q14",
        "card_type": "quiz",
        "title": "Client Language",
        "content": "To attract ideal clients, your messaging should:",
        "details": {
            "options": [
                "Use industry jargon to sound professional",
                "Mirror the exact words and phrases your clients use",
                "Focus on your methodology and process",
                "Be as creative and unique as possible",
            ],
            "correctAnswer": 1,
            "explanation": "Speak their language, not yours. When clients see their own words reflected back, they feel understood. Understanding = trust = sale.",
        },
        "points": 10,
        "order": 24,
    },
    {
        "card_id": "q15",
        "card_type": "quiz",
        "title": "Niche Evolution",
        "content": "Your niche should:",
        "details": {
            "options": [
                "Never change once established",
                "Change completely every few months",
                "Evolve naturally as you learn what works",
                "Be as broad as possible for flexibility",
            ],
            "correctAnswer": 2,
            "explanation": "Niches evolve. Start focused, learn from real clients, and refine. The best niches are discovered through iteration, not just planning.",
        },
        "points": 10,
        "order": 25,
    },
    # Action Cards
    {
        "card_id": "a1",
        "card_type": "action",
        "title": "Skill Inventory Sprint",
        "content": "List 20 skills in 3 minutes—no filtering, no judging. Include weird ones. Go!",
        "details": {
            "timeLimit": "3 minutes",
            "expectedOutput": "A raw list of 20+ skills including hidden gems you forgot you had",
            "instructorTip": "Play fast music. Encourage 'stupid' answers. The weird skills often become unique differentiators.",
        },
        "points": 15,
        "order": 26,
    },
    {
        "card_id": "a2",
        "card_type": "action",
        "title": "Skill Stack Prototype",
        "content": "Combine any 3 skills from your list into one 'Frankenstein Service'. Make it weird. Make it specific.",
        "details": {
            "timeLimit": "5 minutes",
            "expectedOutput": "One unique service combining 3 skills with a clear target audience",
            "instructorTip": "Encourage strange combinations. 'Content writer + data analysis + humor' = better than generic 'content writer'.",
        },
        "points": 20,
        "order": 27,
    },
    {
        "card_id": "a3",
        "card_type": "action",
        "title": "Nightmare Client Portrait",
        "content": "Describe your worst possible client in vivid detail: their behaviors, their phrases, their red flags.",
        "details": {
            "timeLimit": "4 minutes",
            "expectedOutput": "A detailed anti-client profile with 5-7 specific red flags",
            "instructorTip": "This exercise often reveals past trauma and prevents future mistakes. Let people vent.",
        },
        "points": 15,
        "order": 28,
    },
    {
        "card_id": "a4",
        "card_type": "action",
        "title": "Dream Client Day-in-the-Life",
        "content": "Write a paragraph describing your ideal client's typical frustrating workday before they find you.",
        "details": {
            "timeLimit": "5 minutes",
            "expectedOutput": "A vivid narrative of your ICP's daily struggles and pain points",
            "instructorTip": "The more specific and emotional, the better. This becomes marketing copy later.",
        },
        "points": 15,
        "order": 29,
    },
    {
        "card_id": "a5",
        "card_type": "action",
        "title": "Value Proposition Mad Libs",
        "content": "Fill in: 'I help [WHO] achieve [WHAT] through [HOW], so they can [ULTIMATE BENEFIT].'",
        "details": {
            "timeLimit": "4 minutes",
            "expectedOutput": "A complete, specific value proposition statement",
            "instructorTip": "Reject vague answers. Push for specifics. 'Businesses' → 'SaaS startups at Series A'",
        },
        "points": 20,
        "order": 30,
    },
    {
        "card_id": "a6",
        "card_type": "action",
        "title": "Niche Market Research",
        "content": "Find 3 competitors in your potential niche. Write one thing each does well and one gap you could fill.",
        "details": {
            "timeLimit": "7 minutes",
            "expectedOutput": "Analysis of 3 competitors with identified opportunities",
            "instructorTip": "Encourage finding gaps, not copying. Where are competitors weak? What do reviews complain about?",
        },
        "points": 20,
        "order": 31,
    },
    {
        "card_id": "a7",
        "card_type": "action",
        "title": "Positioning Statement Draft",
        "content": "Complete: 'Unlike [competitors], I [unique approach] for [specific audience] so they can [outcome].'",
        "details": {
            "timeLimit": "5 minutes",
            "expectedOutput": "A differentiated positioning statement ready for testing",
            "instructorTip": "The 'unlike' forces differentiation. Don't let them skip it or stay generic.",
        },
        "points": 20,
        "order": 32,
    },
    {
        "card_id": "a8",
        "card_type": "action",
        "title": "Client Interview Questions",
        "content": "Write 5 questions you'd ask a potential ideal client to validate your niche assumptions.",
        "details": {
            "timeLimit": "4 minutes",
            "expectedOutput": "5 open-ended questions for niche validation interviews",
            "instructorTip": "Good questions: 'What's your biggest frustration with...?' 'What would success look like?'",
        },
        "points": 15,
        "order": 33,
    },
    {
        "card_id": "a9",
        "card_type": "action",
        "title": "One-Line Pitch Practice",
        "content": "Craft a one-sentence answer to 'What do you do?' that sparks curiosity, not confusion.",
        "details": {
            "timeLimit": "3 minutes",
            "expectedOutput": "A memorable, specific one-liner that invites follow-up questions",
            "instructorTip": "Test: Would this make someone say 'Tell me more'? If not, it's too generic.",
        },
        "points": 15,
        "order": 34,
    },
    {
        "card_id": "a10",
        "card_type": "action",
        "title": "Rate Reality Check",
        "content": "Research: Find 3 freelancers in your niche and their approximate rates. Where do you want to position?",
        "details": {
            "timeLimit": "6 minutes",
            "expectedOutput": "Rate research with your target positioning and justification",
            "instructorTip": "Push them to aim higher than comfort. Niche specialists should be in the top 25% of rates.",
        },
        "points": 15,
        "order": 35,
    },
    # Discussion Cards
    {
        "card_id": "d1",
        "card_type": "discussion",
        "title": "Impostor Syndrome in Niching",
        "content": "Share a skill you have but feel unqualified to claim as expertise. Why do you feel that way?",
        "details": {
            "discussionGoal": "Surface hidden skills held back by impostor syndrome and reframe them",
            "followUp": "What evidence do you have that you actually ARE qualified? What would others say?",
        },
        "points": 10,
        "order": 36,
    },
    {
        "card_id": "d2",
        "card_type": "discussion",
        "title": "Passion vs Profit Trade-off",
        "content": "Is it better to freelance in something you love or something that pays well? Defend your position.",
        "details": {
            "discussionGoal": "Explore the tension between passion and market demand",
            "followUp": "Can you find examples of people who found both? What made it work?",
        },
        "points": 10,
        "order": 37,
    },
    {
        "card_id": "d3",
        "card_type": "discussion",
        "title": "Niche Fear Factor",
        "content": "What scares you most about niching down? Be honest about the fear.",
        "details": {
            "discussionGoal": "Surface and address common fears about specialization",
            "followUp": "What's the worst-case scenario? How likely is it? What would you do if it happened?",
        },
        "points": 10,
        "order": 38,
    },
    {
        "card_id": "d4",
        "card_type": "discussion",
        "title": "Client Red Flag Stories",
        "content": "Share a time you ignored a red flag and regretted it. What did you learn?",
        "details": {
            "discussionGoal": "Learn from each other's mistakes and reinforce red flag awareness",
            "followUp": "How would you handle the same situation differently today?",
        },
        "points": 10,
        "order": 39,
    },
    {
        "card_id": "d5",
        "card_type": "discussion",
        "title": "Differentiation Challenge",
        "content": "In a crowded market, is true differentiation possible, or is it all marketing? Debate.",
        "details": {
            "discussionGoal": "Understand that differentiation is both real and perceived",
            "followUp": "What's one thing that would genuinely make you different, not just seem different?",
        },
        "points": 10,
        "order": 40,
    },
    {
        "card_id": "d6",
        "card_type": "discussion",
        "title": "Value Pricing Philosophy",
        "content": "Should freelancers charge based on time spent or value delivered? Why?",
        "details": {
            "discussionGoal": "Shift mindset from hourly thinking to value-based pricing",
            "followUp": "What would need to change in your business to charge based on value?",
        },
        "points": 10,
        "order": 41,
    },
    {
        "card_id": "d7",
        "card_type": "discussion",
        "title": "Saying No",
        "content": "Share a time you said no to a client or opportunity. Was it the right call?",
        "details": {
            "discussionGoal": "Normalize and celebrate strategic 'no's",
            "followUp": "What criteria do you use to decide what to say no to?",
        },
        "points": 10,
        "order": 42,
    },
    {
        "card_id": "d8",
        "card_type": "discussion",
        "title": "Niche Evolution",
        "content": "Have you ever pivoted your niche? What triggered it and what did you learn?",
        "details": {
            "discussionGoal": "Understand that niches evolve and pivots are normal",
            "followUp": "What signs would tell you it's time to evolve your current niche?",
        },
        "points": 10,
        "order": 43,
    },
    # Power Cards
    {
        "card_id": "p1",
        "card_type": "power",
        "title": "Skip",
        "content": "Skip the current challenge and pass to the next player. Sometimes strategic retreat wins wars.",
        "details": {
            "usageRule": "Can be used once per game. Must be played before attempting the challenge.",
            "learningEffect": "Knowing when NOT to engage is a crucial freelance skill. Not every opportunity is your opportunity.",
        },
        "points": 0,
        "order": 44,
    },
    {
        "card_id": "p2",
        "card_type": "power",
        "title": "Reverse",
        "content": "Reverse the question: The instructor must answer the challenge while you evaluate!",
        "details": {
            "usageRule": "Can be used once. The player becomes the evaluator. If instructor's answer is good, both get points.",
            "learningEffect": "Teaching others tests your own understanding. Evaluating critically is a valuable skill.",
        },
        "points": 5,
        "order": 45,
    },
    {
        "card_id": "p3",
        "card_type": "power",
        "title": "Wild Card",
        "content": "Create your own challenge related to the course topic. If approved, you get bonus points!",
        "details": {
            "usageRule": "Submit a custom challenge. Instructor approves or modifies. If used, creator gets +15 bonus points.",
            "learningEffect": "Creating challenges requires deep understanding. This proves mastery, not just memorization.",
        },
        "points": 15,
        "order": 46,
    },
    {
        "card_id": "p4",
        "card_type": "power",
        "title": "Double Points",
        "content": "Double the points on your next correct answer. High risk, high reward!",
        "details": {
            "usageRule": "Must be declared BEFORE drawing the next card. Only applies to Quiz or Action cards.",
            "learningEffect": "Confidence in your knowledge should be rewarded. Calculated risks are part of business.",
        },
        "points": 0,
        "order": 47,
    },
    {
        "card_id": "p5",
        "card_type": "power",
        "title": "Steal Insight",
        "content": "Choose another player to share their best insight from the course so far. Both of you learn, both get points!",
        "details": {
            "usageRule": "Select any player. They share a key learning. If valuable, both players receive +10 points.",
            "learningEffect": "Learning from peers is underrated. The best freelancers build networks and share knowledge.",
        },
        "points": 10,
        "order": 48,
    },
]


class Command(BaseCommand):
    help = "Load sample course data (Find Your Why course with 48 cards)"

    def add_arguments(self, parser):
        parser.add_argument(
            "--clear", action="store_true", help="Remove existing sample data first"
        )

    def handle(self, *args, **options):
        from api.courses.publish_guard import allow_ungated_publish

        with allow_ungated_publish():  # staff-only seed: curated courses are created as published
            return self._handle_seed(*args, **options)

    def _handle_seed(self, *args, **options):
        if options["clear"]:
            self.stdout.write("Clearing existing sample data...")
            Course.objects.filter(slug=COURSE_INFO["slug"]).delete()
            CourseCategory.objects.filter(
                slug__in=["freelancing-career-path", "niche"]
            ).delete()
            self.stdout.write(self.style.SUCCESS("Cleared."))

        # Create instructor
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
        self.stdout.write(f"  Instructor: {instructor.email}")

        # Create categories
        parent_cat, _ = CourseCategory.objects.get_or_create(
            slug="freelancing-career-path",
            defaults={
                "name": "Freelancing Career Path",
                "icon": "briefcase",
                "order": 1,
            },
        )
        sub_cat, _ = CourseCategory.objects.get_or_create(
            slug="niche",
            defaults={
                "name": "Niche",
                "parent": parent_cat,
                "icon": "target",
                "order": 1,
            },
        )
        self.stdout.write(f"  Categories: {parent_cat} > {sub_cat.name}")

        # Create course
        course, created = Course.objects.get_or_create(
            slug=COURSE_INFO["slug"],
            defaults={
                **{k: v for k, v in COURSE_INFO.items() if k != "slug"},
                "category": sub_cat,
                "subcategory": "Niche",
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
