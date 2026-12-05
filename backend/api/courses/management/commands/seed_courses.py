"""Seed 5 diverse courses across different fields."""

import json
from django.core.management.base import BaseCommand
from django.utils import timezone
from api.courses.models import Course, Card, CourseCategory
from api.users.models import User

CATEGORIES = [
    {
        "name": "Technology",
        "slug": "technology",
        "icon": "code",
        "order": 1,
        "subs": [
            {
                "name": "Web Development",
                "slug": "web-development",
                "icon": "globe",
                "order": 1,
            },
            {
                "name": "Data Science",
                "slug": "data-science",
                "icon": "bar_chart",
                "order": 2,
            },
        ],
    },
    {
        "name": "Business",
        "slug": "business",
        "icon": "trending_up",
        "order": 2,
        "subs": [
            {
                "name": "Entrepreneurship",
                "slug": "entrepreneurship",
                "icon": "rocket_launch",
                "order": 1,
            },
            {
                "name": "Marketing",
                "slug": "digital-marketing",
                "icon": "campaign",
                "order": 2,
            },
        ],
    },
    {
        "name": "Soft Skills",
        "slug": "soft-skills",
        "icon": "psychology",
        "order": 3,
        "subs": [
            {
                "name": "Communication",
                "slug": "communication",
                "icon": "chat",
                "order": 1,
            },
            {"name": "Leadership", "slug": "leadership", "icon": "groups", "order": 2},
        ],
    },
    {
        "name": "Design",
        "slug": "design",
        "icon": "palette",
        "order": 4,
        "subs": [
            {
                "name": "UI/UX Design",
                "slug": "ui-ux-design",
                "icon": "design_services",
                "order": 1,
            },
        ],
    },
    {
        "name": "Personal Development",
        "slug": "personal-development",
        "icon": "self_improvement",
        "order": 5,
        "subs": [
            {
                "name": "Productivity",
                "slug": "productivity",
                "icon": "timer",
                "order": 1,
            },
        ],
    },
]
COURSES = [
    {
        "title": "Python for Absolute Beginners",
        "slug": "python-for-absolute-beginners",
        "subtitle": "From Zero to Writing Real Programs",
        "description": "Learn Python from scratch through hands-on coding challenges. No prior experience needed. By the end, you'll build a real project and understand core programming concepts that apply to any language.",
        "category_slug": "web-development",
        "difficulty": "beginner",
        "duration_hours": 8,
        "age_group": "16+",
        "pricing_type": "free",
        "price": 0,
        "is_featured": True,
        "learning_outcomes": [
            "Write Python scripts to automate everyday tasks",
            "Understand variables, loops, functions, and data structures",
            "Read and debug error messages confidently",
            "Build a complete CLI project from scratch",
            "Think like a programmer and break problems into steps",
        ],
        "cards": [
            {
                "card_id": "k1",
                "card_type": "knowledge",
                "title": "What Is Programming?",
                "content": "Programming is giving precise instructions to a computer. Think of it as writing a recipe — every step must be clear, in order, and complete.",
                "details": {
                    "explanation": "Computers are fast but literal. They do exactly what you say, nothing more. A missing step or typo can break everything. That's why precision matters.",
                    "example": "Recipe: 'Boil water, add pasta, wait 10 min, drain.' A computer follows this exactly. Forget 'drain' and it keeps boiling forever.",
                    "whyItMatters": "Understanding this mindset — precise, sequential instructions — is the foundation of all programming, regardless of language.",
                },
                "points": 15,
                "order": 1,
                "is_preview": True,
            },
            {
                "card_id": "k2",
                "card_type": "knowledge",
                "title": "Variables: Boxes for Data",
                "content": "A variable is a named container that holds a value. You can change what's inside anytime. name = 'Ahmed' stores the text 'Ahmed' in a box called name.",
                "details": {
                    "explanation": "Variables let you store, reuse, and update information. Without them, you'd have to hardcode every value — making programs rigid and useless.",
                    "example": "price = 100\ndiscount = 20\nfinal = price - discount  # final is 80",
                    "whyItMatters": "Every program you'll ever write uses variables. They're the atoms of programming.",
                },
                "points": 15,
                "order": 2,
            },
            {
                "card_id": "k3",
                "card_type": "knowledge",
                "title": "Data Types: Not All Data Is Equal",
                "content": "Python has different types: strings (text), integers (whole numbers), floats (decimals), booleans (True/False). Each behaves differently.",
                "details": {
                    "explanation": "'5' + '3' = '53' (string concatenation) but 5 + 3 = 8 (math). Knowing the type tells you what operations are valid.",
                    "example": "age = 25        # int\nname = 'Sara'   # str\npi = 3.14       # float\nis_student = True  # bool",
                    "whyItMatters": "Type errors are the #1 beginner bug. Understanding types saves hours of debugging.",
                },
                "points": 15,
                "order": 3,
                "is_preview": True,
            },
            {
                "card_id": "k4",
                "card_type": "knowledge",
                "title": "If/Else: Making Decisions",
                "content": "Programs need to make choices. if/else lets your code take different paths based on conditions. if age >= 18: print('Adult') else: print('Minor')",
                "details": {
                    "explanation": "Conditional logic is what makes programs smart. Without it, every run would do the exact same thing regardless of input.",
                    "example": "temperature = 35\nif temperature > 30:\n    print('It is hot!')\nelif temperature > 20:\n    print('Nice weather')\nelse:\n    print('It is cold')",
                    "whyItMatters": "Every app uses conditionals — login checks, form validation, game logic, recommendation engines. It's everywhere.",
                },
                "points": 20,
                "order": 4,
            },
            {
                "card_id": "k5",
                "card_type": "knowledge",
                "title": "Loops: Repeat Without Repeating",
                "content": "Loops run code multiple times. for loops iterate over sequences. while loops repeat until a condition is false. Never write the same line 100 times.",
                "details": {
                    "explanation": "for name in ['Ahmed','Sara','Omar']: print(name) — this prints each name. The loop handles repetition so you don't have to.",
                    "example": "# Print 1 to 5\nfor i in range(1, 6):\n    print(i)\n\n# While loop\ncount = 0\nwhile count < 3:\n    print(count)\n    count += 1",
                    "whyItMatters": "Loops are what make computers powerful. Processing 1 million rows? A loop does it in seconds.",
                },
                "points": 20,
                "order": 5,
            },
            {
                "card_id": "k6",
                "card_type": "knowledge",
                "title": "Functions: Reusable Code Blocks",
                "content": "A function is a named block of code that performs a task. Define once, call anywhere. def greet(name): return f'Hello, {name}!'",
                "details": {
                    "explanation": "Functions prevent code duplication, make programs readable, and allow testing. They're the building blocks of organized code.",
                    "example": "def calculate_tax(price, rate=0.14):\n    return price * rate\n\ntax = calculate_tax(100)  # 14.0\ntax2 = calculate_tax(200, 0.1)  # 20.0",
                    "whyItMatters": "Professional code is 90% functions. Without them, projects become unmanageable spaghetti.",
                },
                "points": 20,
                "order": 6,
            },
            {
                "card_id": "k7",
                "card_type": "knowledge",
                "title": "Lists: Ordered Collections",
                "content": "A list stores multiple values in order. Access by index (starts at 0). Add, remove, sort, and slice. fruits = ['apple', 'banana', 'mango']",
                "details": {
                    "explanation": "Lists are Python's most versatile data structure. They grow dynamically and can hold any type of data, even other lists.",
                    "example": "scores = [95, 87, 92, 78]\nscores.append(88)      # Add to end\ntop = scores[0]        # First item: 95\nlast = scores[-1]      # Last item: 88\navg = sum(scores) / len(scores)",
                    "whyItMatters": "Shopping carts, user lists, search results, chat messages — lists power most features in real applications.",
                },
                "points": 15,
                "order": 7,
            },
            {
                "card_id": "k8",
                "card_type": "knowledge",
                "title": "Dictionaries: Key-Value Pairs",
                "content": "A dictionary maps keys to values. Like a real dictionary: word → definition. user = {'name': 'Ahmed', 'age': 25, 'city': 'Cairo'}",
                "details": {
                    "explanation": "Dictionaries provide instant lookup by key. No searching through a list — just ask for what you want by name.",
                    "example": "product = {\n    'name': 'Laptop',\n    'price': 15000,\n    'in_stock': True\n}\nprint(product['price'])  # 15000\nproduct['price'] = 14000  # Update",
                    "whyItMatters": "APIs, databases, config files, JSON — dictionaries are the universal data format of modern programming.",
                },
                "points": 15,
                "order": 8,
            },
            {
                "card_id": "q1",
                "card_type": "quiz",
                "title": "Variable Assignment",
                "content": "What does x = 10; x = x + 5; print(x) output?",
                "details": {
                    "options": ["10", "15", "x + 5", "Error"],
                    "correctAnswer": 1,
                    "explanation": "x starts as 10. Then x = x + 5 makes it 15. Variables can be reassigned.",
                },
                "points": 10,
                "order": 9,
            },
            {
                "card_id": "q2",
                "card_type": "quiz",
                "title": "String vs Integer",
                "content": "What is the result of '3' + '7' in Python?",
                "details": {
                    "options": ["10", "37", "'37'", "Error"],
                    "correctAnswer": 2,
                    "explanation": "'3' and '7' are strings. The + operator concatenates strings, giving '37'. For math, use int('3') + int('7') = 10.",
                },
                "points": 10,
                "order": 10,
            },
            {
                "card_id": "q3",
                "card_type": "quiz",
                "title": "Loop Output",
                "content": "What does this print?\nfor i in range(3): print(i)",
                "details": {
                    "options": ["1 2 3", "0 1 2", "0 1 2 3", "1 2"],
                    "correctAnswer": 1,
                    "explanation": "range(3) generates 0, 1, 2. Python ranges start at 0 and stop BEFORE the end number.",
                },
                "points": 10,
                "order": 11,
            },
            {
                "card_id": "q4",
                "card_type": "quiz",
                "title": "List Indexing",
                "content": "Given fruits = ['apple','banana','cherry'], what is fruits[1]?",
                "details": {
                    "options": ["apple", "banana", "cherry", "Error"],
                    "correctAnswer": 1,
                    "explanation": "Python indexing starts at 0. So index 0='apple', index 1='banana', index 2='cherry'.",
                },
                "points": 10,
                "order": 12,
            },
            {
                "card_id": "q5",
                "card_type": "quiz",
                "title": "Function Return",
                "content": "def double(x): return x * 2\nWhat is double(7)?",
                "details": {
                    "options": ["7", "14", "72", "None"],
                    "correctAnswer": 1,
                    "explanation": "The function multiplies x by 2. double(7) returns 7 * 2 = 14.",
                },
                "points": 10,
                "order": 13,
            },
            {
                "card_id": "q6",
                "card_type": "quiz",
                "title": "Dictionary Access",
                "content": "d = {'a': 1, 'b': 2}. What is d['b']?",
                "details": {
                    "options": ["1", "2", "'b'", "Error"],
                    "correctAnswer": 1,
                    "explanation": "d['b'] looks up the key 'b' and returns its value: 2.",
                },
                "points": 10,
                "order": 14,
            },
            {
                "card_id": "a1",
                "card_type": "action",
                "title": "Hello World Sprint",
                "content": "Open a Python editor and write a program that prints 'Hello, World!' then asks for your name and greets you personally.",
                "details": {
                    "timeLimit": "3 minutes",
                    "expectedOutput": "A script that prints a greeting then uses input() to personalize it",
                    "instructorTip": "This builds confidence. Everyone remembers their first program.",
                },
                "points": 15,
                "order": 15,
            },
            {
                "card_id": "a2",
                "card_type": "action",
                "title": "Calculator Challenge",
                "content": "Build a simple calculator that takes two numbers and an operation (+, -, *, /) from the user and prints the result.",
                "details": {
                    "timeLimit": "7 minutes",
                    "expectedOutput": "A working calculator using input(), if/elif, and basic math",
                    "instructorTip": "Push them to handle division by zero. Error handling is a real skill.",
                },
                "points": 20,
                "order": 16,
            },
            {
                "card_id": "a3",
                "card_type": "action",
                "title": "List Manager",
                "content": "Create a to-do list program: add items, remove items, and display the list. Use a while loop to keep it running until the user types 'quit'.",
                "details": {
                    "timeLimit": "10 minutes",
                    "expectedOutput": "An interactive CLI to-do app using lists and loops",
                    "instructorTip": "This combines lists, loops, conditionals, and input — a perfect synthesis exercise.",
                },
                "points": 25,
                "order": 17,
            },
            {
                "card_id": "d1",
                "card_type": "discussion",
                "title": "Why Python First?",
                "content": "Python is often recommended as a first language. Do you agree? What are the pros and cons vs starting with JavaScript or C?",
                "details": {
                    "discussionGoal": "Understand language tradeoffs and that concepts matter more than syntax",
                    "followUp": "What would you build with Python that you couldn't easily build with other languages?",
                },
                "points": 10,
                "order": 18,
            },
            {
                "card_id": "d2",
                "card_type": "discussion",
                "title": "Error Messages Are Friends",
                "content": "Share a time an error message confused you. How did you eventually figure it out? What strategies work for debugging?",
                "details": {
                    "discussionGoal": "Normalize errors and build debugging confidence",
                    "followUp": "What is one debugging strategy you'll commit to using from now on?",
                },
                "points": 10,
                "order": 19,
            },
            {
                "card_id": "p1",
                "card_type": "power",
                "title": "Code Review Swap",
                "content": "Exchange your calculator code with another learner. Find one improvement in their code and suggest it.",
                "details": {
                    "usageRule": "Both players must have completed the Calculator Challenge. Both earn points if feedback is constructive.",
                    "learningEffect": "Reading others' code builds pattern recognition faster than just writing your own.",
                },
                "points": 10,
                "order": 20,
            },
        ],
    },
    {
        "title": "Emotional Intelligence at Work",
        "slug": "emotional-intelligence-at-work",
        "subtitle": "Read Rooms, Build Trust, Lead Better",
        "description": "Master the soft skills that separate good professionals from great ones. Learn to recognize emotions, manage reactions, navigate conflicts, and build genuine connections that accelerate your career.",
        "category_slug": "communication",
        "difficulty": "intermediate",
        "duration_hours": 4,
        "age_group": "20+",
        "pricing_type": "free",
        "price": 0,
        "is_featured": True,
        "learning_outcomes": [
            "Identify and name emotions accurately in yourself and others",
            "Manage emotional reactions in high-pressure situations",
            "Give and receive feedback without triggering defensiveness",
            "Navigate workplace conflicts with empathy and clarity",
            "Build trust-based relationships that accelerate collaboration",
        ],
        "cards": [
            {
                "card_id": "k1",
                "card_type": "knowledge",
                "title": "The EQ Advantage",
                "content": "IQ gets you hired. EQ gets you promoted. Emotional Intelligence is the ability to recognize, understand, and manage emotions — yours and others'.",
                "details": {
                    "explanation": "Research by Daniel Goleman shows EQ accounts for 67% of the abilities needed for superior performance in leaders. Technical skills matter, but people skills multiply them.",
                    "example": "Two equally skilled developers. One reads the room, adapts communication style, and resolves conflicts early. The other is brilliant but abrasive. Who gets the team lead role?",
                    "whyItMatters": "90% of top performers score high in EQ. It's the most reliable predictor of workplace success beyond basic competence.",
                },
                "points": 15,
                "order": 1,
                "is_preview": True,
            },
            {
                "card_id": "k2",
                "card_type": "knowledge",
                "title": "The 4 Pillars of EQ",
                "content": "Self-Awareness (know your emotions), Self-Management (control your reactions), Social Awareness (read others), Relationship Management (influence positively).",
                "details": {
                    "explanation": "These four build on each other. You can't manage what you don't notice. You can't read others if you can't read yourself. And you can't influence people you don't understand.",
                    "example": "You notice you're angry (self-awareness). You pause instead of snapping (self-management). You see your colleague is stressed too (social awareness). You suggest a break and revisit later (relationship management).",
                    "whyItMatters": "Each pillar is trainable. EQ isn't fixed — it's a skill set you build with practice.",
                },
                "points": 15,
                "order": 2,
            },
            {
                "card_id": "k3",
                "card_type": "knowledge",
                "title": "Emotional Hijack: The Amygdala Takeover",
                "content": "When emotions spike, your amygdala (fight-or-flight brain) overrides your prefrontal cortex (rational brain). You react before you think. The 6-second pause breaks this cycle.",
                "details": {
                    "explanation": "It takes about 6 seconds for the chemical surge from an emotional trigger to pass through your brain. If you can pause for 6 seconds, your rational brain re-engages.",
                    "example": "Your boss criticizes your work publicly. Amygdala screams: 'Defend yourself!' Six seconds later: 'Let me understand their concern and respond thoughtfully.'",
                    "whyItMatters": "One uncontrolled reaction can destroy months of trust. The pause is the most powerful EQ tool you'll ever learn.",
                },
                "points": 20,
                "order": 3,
            },
            {
                "card_id": "k4",
                "card_type": "knowledge",
                "title": "Active Listening: Hear What's Not Said",
                "content": "Most people listen to respond, not to understand. Active listening means full attention, reflecting back, and asking deeper questions before forming your reply.",
                "details": {
                    "explanation": "Active listening has 3 levels: words (what they say), tone (how they say it), and body language (what they don't say). The real message is often in levels 2 and 3.",
                    "example": "'I'm fine with the deadline.' (words) said with a sigh and crossed arms = 'I'm overwhelmed but don't want to seem incapable.' The active listener catches this.",
                    "whyItMatters": "People who feel heard trust you faster, share more honestly, and collaborate better. It's the highest-ROI social skill.",
                },
                "points": 20,
                "order": 4,
                "is_preview": True,
            },
            {
                "card_id": "k5",
                "card_type": "knowledge",
                "title": "Feedback Without Flinch",
                "content": "The SBI model: Situation (when/where), Behavior (what you observed), Impact (how it affected things). No labels, no judgment, just facts and effects.",
                "details": {
                    "explanation": "'You're lazy' triggers defense. 'In yesterday's meeting (S), when you arrived 15 minutes late (B), the client felt deprioritized and we lost momentum (I)' opens conversation.",
                    "example": "Positive SBI: 'In the client call (S), when you acknowledged their concern before presenting the solution (B), they visibly relaxed and approved the proposal faster (I).'",
                    "whyItMatters": "Most people avoid feedback because they've only experienced bad feedback. SBI makes it safe, specific, and actionable.",
                },
                "points": 20,
                "order": 5,
            },
            {
                "card_id": "k6",
                "card_type": "knowledge",
                "title": "Conflict Is Not War",
                "content": "Conflict means two perspectives haven't found alignment yet. It's not personal, it's structural. Reframing conflict from 'me vs. you' to 'us vs. the problem' changes everything.",
                "details": {
                    "explanation": "The Thomas-Kilmann model shows 5 conflict styles: compete, avoid, accommodate, compromise, collaborate. Collaboration wins long-term but requires the most EQ.",
                    "example": "Instead of 'You always miss deadlines,' try 'We keep hitting timeline issues. What's blocking us and how can we fix the system?'",
                    "whyItMatters": "Teams that handle conflict well innovate 25% faster. Avoiding conflict doesn't prevent it — it just delays and amplifies it.",
                },
                "points": 15,
                "order": 6,
            },
            {
                "card_id": "q1",
                "card_type": "quiz",
                "title": "EQ Pillar Order",
                "content": "Which EQ pillar must come FIRST before the others can develop?",
                "details": {
                    "options": [
                        "Relationship Management",
                        "Social Awareness",
                        "Self-Management",
                        "Self-Awareness",
                    ],
                    "correctAnswer": 3,
                    "explanation": "Self-awareness is the foundation. You must notice your own emotions before you can manage them or read others'.",
                },
                "points": 10,
                "order": 7,
            },
            {
                "card_id": "q2",
                "card_type": "quiz",
                "title": "The 6-Second Rule",
                "content": "Why does a 6-second pause help during emotional reactions?",
                "details": {
                    "options": [
                        "It makes you look calm",
                        "It lets the stress hormone surge pass through your brain",
                        "It gives you time to think of a comeback",
                        "It annoys the other person into backing down",
                    ],
                    "correctAnswer": 1,
                    "explanation": "The chemical surge from an amygdala hijack takes ~6 seconds to dissipate, allowing your rational prefrontal cortex to re-engage.",
                },
                "points": 10,
                "order": 8,
            },
            {
                "card_id": "q3",
                "card_type": "quiz",
                "title": "Active Listening Levels",
                "content": "Active listening operates on 3 levels. Words, tone, and:",
                "details": {
                    "options": ["Volume", "Body language", "Grammar", "Vocabulary"],
                    "correctAnswer": 1,
                    "explanation": "Body language (level 3) often carries the real message. Crossed arms, eye contact, posture — these reveal what words hide.",
                },
                "points": 10,
                "order": 9,
            },
            {
                "card_id": "q4",
                "card_type": "quiz",
                "title": "SBI Feedback Model",
                "content": "In the SBI model, what does 'I' stand for?",
                "details": {
                    "options": ["Intention", "Improvement", "Impact", "Instruction"],
                    "correctAnswer": 2,
                    "explanation": "Impact — describing the effect of the behavior. This connects the feedback to real consequences without being judgmental.",
                },
                "points": 10,
                "order": 10,
            },
            {
                "card_id": "q5",
                "card_type": "quiz",
                "title": "Conflict Reframe",
                "content": "The most productive way to approach workplace conflict is:",
                "details": {
                    "options": [
                        "Avoid it to keep peace",
                        "Win the argument decisively",
                        "Reframe as 'us vs. the problem'",
                        "Escalate to management",
                    ],
                    "correctAnswer": 2,
                    "explanation": "'Us vs. the problem' removes ego and creates collaboration. Both parties work toward a shared solution instead of fighting each other.",
                },
                "points": 10,
                "order": 11,
            },
            {
                "card_id": "a1",
                "card_type": "action",
                "title": "Emotion Journal Sprint",
                "content": "For the next 3 hours, set a timer every 60 minutes. When it rings, write: What emotion am I feeling right now? What triggered it? Rate its intensity 1-10.",
                "details": {
                    "timeLimit": "3 hours (async)",
                    "expectedOutput": "3 emotion log entries with trigger analysis",
                    "instructorTip": "This builds self-awareness muscle. Most people can't name their emotion accurately — that's the gap.",
                },
                "points": 20,
                "order": 12,
            },
            {
                "card_id": "a2",
                "card_type": "action",
                "title": "SBI Feedback Draft",
                "content": "Think of someone who did something well recently. Write an SBI feedback message for them. Then write one for a behavior that needs improvement.",
                "details": {
                    "timeLimit": "5 minutes",
                    "expectedOutput": "Two SBI-formatted feedback messages — one positive, one constructive",
                    "instructorTip": "The positive one is practice. The constructive one reveals if they truly separate behavior from identity.",
                },
                "points": 20,
                "order": 13,
            },
            {
                "card_id": "a3",
                "card_type": "action",
                "title": "Conflict Rewrite",
                "content": "Think of a recent disagreement. Rewrite what you said using 'us vs. the problem' framing. How would the conversation have gone differently?",
                "details": {
                    "timeLimit": "5 minutes",
                    "expectedOutput": "A before/after comparison showing the shift from adversarial to collaborative framing",
                    "instructorTip": "The 'aha' moment comes when they realize how small wording changes shift entire conversations.",
                },
                "points": 20,
                "order": 14,
            },
            {
                "card_id": "d1",
                "card_type": "discussion",
                "title": "Fake It Till You Make It?",
                "content": "Is it authentic to manage your emotions at work, or is it just acting? Where's the line between emotional regulation and emotional suppression?",
                "details": {
                    "discussionGoal": "Distinguish between healthy regulation (choosing response) and suppression (denying feelings)",
                    "followUp": "What's one situation where you wish you had regulated better? What about one where you over-suppressed?",
                },
                "points": 10,
                "order": 15,
            },
            {
                "card_id": "d2",
                "card_type": "discussion",
                "title": "Cultural EQ",
                "content": "Emotional expression varies across cultures. What's considered 'professional' in one culture may seem cold in another. How do you navigate this?",
                "details": {
                    "discussionGoal": "Build awareness that EQ is culturally contextual, not universal",
                    "followUp": "Have you ever misjudged someone's emotions because of cultural differences?",
                },
                "points": 10,
                "order": 16,
            },
            {
                "card_id": "p1",
                "card_type": "power",
                "title": "Empathy Mirror",
                "content": "The next time someone shares a problem, resist giving advice. Instead, reflect their emotion back: 'It sounds like you're feeling...' See what happens.",
                "details": {
                    "usageRule": "Must be used in a real conversation within 24 hours. Report back on what happened.",
                    "learningEffect": "Empathy before advice builds deeper trust and often helps the person solve their own problem.",
                },
                "points": 15,
                "order": 17,
            },
        ],
    },
]
COURSES2 = [
    {
        "title": "Startup Validation — Test Before You Build",
        "slug": "startup-validation-test-before-build",
        "subtitle": "Save Months by Validating Your Idea in Days",
        "description": "Stop building products nobody wants. Learn the lean startup method to validate business ideas fast and cheap. Test assumptions, talk to customers, and find product-market fit before writing a single line of code.",
        "category_slug": "entrepreneurship",
        "difficulty": "intermediate",
        "duration_hours": 5,
        "age_group": "20+",
        "pricing_type": "free",
        "price": 0,
        "is_featured": True,
        "learning_outcomes": [
            "Identify and rank your riskiest assumptions",
            "Design and run validation experiments in under a week",
            "Conduct effective customer discovery interviews",
            "Build a landing page MVP to test demand",
            "Make data-driven go/no-go decisions",
        ],
        "cards": [
            {
                "card_id": "k1",
                "card_type": "knowledge",
                "title": "The #1 Startup Killer",
                "content": "42% of startups fail because there's no market need. Not bad code, not bad design — no one wanted it. Validation prevents building beautiful things nobody buys.",
                "details": {
                    "explanation": "CB Insights analyzed 101 failed startups. The top reason wasn't running out of money or bad teams — it was building something the market didn't need. Validation flips this: prove demand first, build second.",
                    "example": "Dropbox didn't build the product first. Drew Houston made a 3-minute demo video. 75,000 people signed up for the waitlist overnight. That's validation.",
                    "whyItMatters": "Every month you build without validation is a month of risk. Every conversation with a real customer reduces that risk.",
                },
                "points": 20,
                "order": 1,
                "is_preview": True,
            },
            {
                "card_id": "k2",
                "card_type": "knowledge",
                "title": "Assumptions Are Hypotheses",
                "content": "Every business idea is a stack of assumptions. 'People have this problem.' 'They'll pay to solve it.' 'They'll find us.' Each one can kill your startup if wrong.",
                "details": {
                    "explanation": "List every assumption: problem exists, solution works, people will pay, you can reach them, unit economics work. Then rank by risk: which ones, if wrong, destroy everything?",
                    "example": "Assumption stack for a meal-prep app: People are too busy to cook (problem). They'll pay $15/meal (pricing). They'll order weekly (retention). Instagram ads will reach them (distribution).",
                    "whyItMatters": "Testing assumptions in order of risk saves you from building on a broken foundation.",
                },
                "points": 15,
                "order": 2,
            },
            {
                "card_id": "k3",
                "card_type": "knowledge",
                "title": "Customer Discovery Interviews",
                "content": "Talk to 20 people in your target market. Don't pitch — listen. Ask about their problems, current solutions, and what frustrates them. The Mom Test: ask questions even your mom can't lie to you about.",
                "details": {
                    "explanation": "Bad question: 'Would you use an app that does X?' (Everyone says yes). Good question: 'Tell me about the last time you dealt with [problem]. What did you do? How much did it cost you?'",
                    "example": "Don't ask: 'Would you pay $10/month for this?' Ask: 'What are you currently spending to solve this problem?' Their wallet speaks truth.",
                    "whyItMatters": "5 good interviews reveal more than 500 survey responses. Conversations surface pain you'd never anticipate.",
                },
                "points": 20,
                "order": 3,
                "is_preview": True,
            },
            {
                "card_id": "k4",
                "card_type": "knowledge",
                "title": "The Landing Page Test",
                "content": "Before building anything, create a landing page describing your solution. Drive traffic to it. Measure signups. If nobody clicks 'Join Waitlist,' nobody will pay.",
                "details": {
                    "explanation": "A landing page MVP takes 2-4 hours with tools like Carrd or Framer. Run $50-100 in targeted ads. If your conversion rate is above 5%, there's real interest. Below 2%? Pivot.",
                    "example": "Buffer tested pricing before the product existed. Their landing page had pricing tiers. When people clicked 'buy,' they saw 'Not ready yet — enter email.' Thousands did.",
                    "whyItMatters": "$100 on ads + a landing page in one weekend tells you more than 6 months of building in isolation.",
                },
                "points": 20,
                "order": 4,
            },
            {
                "card_id": "k5",
                "card_type": "knowledge",
                "title": "Minimum Viable Product ≠ Minimum Effort",
                "content": "An MVP is the smallest version that tests your core hypothesis. It's not half-baked — it's laser-focused. Solve one problem well enough to get real feedback.",
                "details": {
                    "explanation": "MVP types: Concierge (do it manually), Wizard of Oz (fake the backend), Single-feature (one thing, done well), Landing page (test demand before building).",
                    "example": "Airbnb's MVP: the founders rented out air mattresses in their own apartment. No app, no payments system, no reviews. Just: will strangers pay to sleep at a stranger's home? Yes.",
                    "whyItMatters": "The goal isn't to launch — it's to learn. The faster you learn, the faster you find product-market fit or pivot.",
                },
                "points": 20,
                "order": 5,
            },
            {
                "card_id": "q1",
                "card_type": "quiz",
                "title": "Top Startup Killer",
                "content": "What is the #1 reason startups fail?",
                "details": {
                    "options": [
                        "Running out of money",
                        "Bad team",
                        "No market need",
                        "Too much competition",
                    ],
                    "correctAnswer": 2,
                    "explanation": "42% of startups fail because there's no market need. Money and team issues are symptoms — building something nobody wants is the root cause.",
                },
                "points": 10,
                "order": 6,
            },
            {
                "card_id": "q2",
                "card_type": "quiz",
                "title": "The Mom Test",
                "content": "According to The Mom Test, which question is best for customer discovery?",
                "details": {
                    "options": [
                        "Would you use this app?",
                        "Do you think this is a good idea?",
                        "Tell me about the last time you dealt with this problem",
                        "Would you pay $10/month for this?",
                    ],
                    "correctAnswer": 2,
                    "explanation": "Asking about past behavior reveals truth. Hypothetical questions ('would you...') get polite lies.",
                },
                "points": 10,
                "order": 7,
            },
            {
                "card_id": "q3",
                "card_type": "quiz",
                "title": "Landing Page Threshold",
                "content": "A landing page conversion rate above what percentage suggests real market interest?",
                "details": {
                    "options": ["1%", "3%", "5%", "10%"],
                    "correctAnswer": 2,
                    "explanation": "Above 5% conversion on a cold audience suggests genuine interest. Below 2% means the value proposition isn't resonating.",
                },
                "points": 10,
                "order": 8,
            },
            {
                "card_id": "q4",
                "card_type": "quiz",
                "title": "MVP Purpose",
                "content": "The primary goal of an MVP is to:",
                "details": {
                    "options": [
                        "Launch as fast as possible",
                        "Impress investors",
                        "Test your core hypothesis with real users",
                        "Build a feature-complete v1",
                    ],
                    "correctAnswer": 2,
                    "explanation": "An MVP exists to learn, not to launch. Every feature should serve one purpose: testing your riskiest assumption.",
                },
                "points": 10,
                "order": 9,
            },
            {
                "card_id": "a1",
                "card_type": "action",
                "title": "Assumption Stack",
                "content": "Take your business idea (or pick one). List every assumption it relies on. Rank them: which one, if wrong, kills everything? That's your first test.",
                "details": {
                    "timeLimit": "5 minutes",
                    "expectedOutput": "A ranked list of 5-7 assumptions with the riskiest at the top",
                    "instructorTip": "Most people list surface assumptions. Push for deeper ones: 'Will they actually switch from their current solution?'",
                },
                "points": 20,
                "order": 10,
            },
            {
                "card_id": "a2",
                "card_type": "action",
                "title": "Interview Script",
                "content": "Write 5 customer discovery questions for your idea using The Mom Test rules. No hypotheticals, no leading questions, only past behavior and real pain.",
                "details": {
                    "timeLimit": "5 minutes",
                    "expectedOutput": "5 open-ended, behavior-focused interview questions",
                    "instructorTip": "Red flag if questions start with 'Would you...' or 'Do you think...'",
                },
                "points": 20,
                "order": 11,
            },
            {
                "card_id": "a3",
                "card_type": "action",
                "title": "Landing Page Draft",
                "content": "Write the headline, subheadline, 3 bullet points, and CTA for a landing page that tests your idea. Focus on the customer's pain, not your features.",
                "details": {
                    "timeLimit": "7 minutes",
                    "expectedOutput": "Complete landing page copy focused on customer pain and desired outcome",
                    "instructorTip": "The headline should make someone say 'That's exactly my problem!' not 'That's a cool product.'",
                },
                "points": 20,
                "order": 12,
            },
            {
                "card_id": "d1",
                "card_type": "discussion",
                "title": "Build vs. Validate",
                "content": "Some founders say 'Just build it and ship.' Others say 'Validate everything first.' Where's the balance? When is building the best form of validation?",
                "details": {
                    "discussionGoal": "Find nuance between analysis paralysis and reckless building",
                    "followUp": "For your current idea, what can be validated without building? What requires a working prototype?",
                },
                "points": 10,
                "order": 13,
            },
            {
                "card_id": "d2",
                "card_type": "discussion",
                "title": "Pivot or Persist?",
                "content": "Your landing page got 1% conversion. Your interviews revealed a different problem than expected. Do you pivot, iterate, or kill the idea? How do you decide?",
                "details": {
                    "discussionGoal": "Develop frameworks for making go/no-go decisions with incomplete data",
                    "followUp": "What data would make you confident enough to commit fully?",
                },
                "points": 10,
                "order": 14,
            },
            {
                "card_id": "p1",
                "card_type": "power",
                "title": "Real Interview Challenge",
                "content": "Actually talk to 3 potential customers this week using your interview script. Report back with insights. Triple points if you discover something that changes your idea.",
                "details": {
                    "usageRule": "Must conduct real interviews (not hypothetical). Report findings to the group. Bonus 30 points if insights lead to a pivot.",
                    "learningEffect": "Nothing replaces real conversations. Reading about validation is not validation.",
                },
                "points": 15,
                "order": 15,
            },
        ],
    },
    {
        "title": "UI/UX Design Fundamentals",
        "slug": "ui-ux-design-fundamentals",
        "subtitle": "Design Interfaces People Actually Love",
        "description": "Learn the core principles of user interface and user experience design. From visual hierarchy to user research, this course gives you the foundation to design digital products that are beautiful, usable, and effective.",
        "category_slug": "ui-ux-design",
        "difficulty": "beginner",
        "duration_hours": 6,
        "age_group": "18+",
        "pricing_type": "free",
        "price": 0,
        "is_featured": True,
        "learning_outcomes": [
            "Apply visual hierarchy principles to any interface",
            "Use color, typography, and spacing intentionally",
            "Conduct basic user research and usability testing",
            "Design mobile-first responsive layouts",
            "Create wireframes and prototypes for real projects",
        ],
        "cards": [
            {
                "card_id": "k1",
                "card_type": "knowledge",
                "title": "UX vs UI: What's the Difference?",
                "content": "UX (User Experience) is how it works. UI (User Interface) is how it looks. A beautiful button that nobody can find is bad UX. An ugly button in the right place is good UX.",
                "details": {
                    "explanation": "UX covers the entire journey: research, information architecture, flows, testing. UI covers visual design: colors, typography, spacing, components. Both matter, but UX comes first.",
                    "example": "Google's homepage is visually simple (minimal UI) but the UX is perfect: one input, instant results, zero confusion. Compare with a beautifully designed site where you can't find the search bar.",
                    "whyItMatters": "Companies that invest in UX see 9,900% ROI (Forrester). Every $1 invested returns $100. Design isn't decoration — it's business strategy.",
                },
                "points": 15,
                "order": 1,
                "is_preview": True,
            },
            {
                "card_id": "k2",
                "card_type": "knowledge",
                "title": "Visual Hierarchy: Guide the Eye",
                "content": "Users don't read — they scan. Visual hierarchy controls what they see first, second, and third. Size, color, contrast, and position determine the scanning order.",
                "details": {
                    "explanation": "The F-pattern: users scan left-to-right across the top, then down the left side. Place critical content along this path. Big = important. Contrast = attention. White space = breathing room.",
                    "example": "A landing page: huge headline (first), colorful CTA button (second), supporting text (third), footer links (last). The hierarchy does the selling before the user reads a word.",
                    "whyItMatters": "Without hierarchy, everything competes for attention and nothing wins. Good hierarchy makes interfaces feel effortless.",
                },
                "points": 20,
                "order": 2,
            },
            {
                "card_id": "k3",
                "card_type": "knowledge",
                "title": "Typography: The Invisible Art",
                "content": "95% of web design is typography. Choose 2 fonts max. Establish a clear scale: 14-16px body, 20-24px subheadings, 32-48px headings. Line height: 1.5-1.7 for readability.",
                "details": {
                    "explanation": "Font pairing: one serif + one sans-serif usually works. Or two weights of the same font family. Contrast creates hierarchy. Consistency creates harmony.",
                    "example": "Heading: Inter Bold 36px. Body: Inter Regular 16px / 1.6 line-height. That's it. Simple, readable, professional. No Comic Sans, no Papyrus, no 5 different fonts.",
                    "whyItMatters": "Users read text more than they look at images. Bad typography = bad experience, even if they can't articulate why.",
                },
                "points": 15,
                "order": 3,
            },
            {
                "card_id": "k4",
                "card_type": "knowledge",
                "title": "Color: Psychology Meets Strategy",
                "content": "Color isn't decoration — it communicates. Blue = trust (banks, tech). Green = growth (health, finance). Red = urgency (sales, errors). Use 1 primary + 1 accent + neutrals.",
                "details": {
                    "explanation": "The 60-30-10 rule: 60% neutral (background), 30% secondary (cards, sections), 10% accent (CTAs, highlights). This creates balance without overwhelming.",
                    "example": "Stripe: white background (60%), light gray sections (30%), purple CTAs and accents (10%). Clean, trustworthy, focused.",
                    "whyItMatters": "Color affects conversion rates by up to 24%. The right CTA color isn't magic — it's contrast against the surrounding palette.",
                },
                "points": 15,
                "order": 4,
                "is_preview": True,
            },
            {
                "card_id": "k5",
                "card_type": "knowledge",
                "title": "Spacing: The Secret Weapon",
                "content": "Whitespace isn't empty — it's active. It groups related items, separates sections, and gives content room to breathe. More spacing = more premium feel.",
                "details": {
                    "explanation": "Use an 8px grid system: all spacing is multiples of 8 (8, 16, 24, 32, 48, 64). This creates visual rhythm. Related items: 8-16px apart. Sections: 48-64px apart.",
                    "example": "Apple.com uses massive whitespace. Each product gets an entire screen. The spacing says: 'This is important. Take your time.' Compare with a cluttered electronics site.",
                    "whyItMatters": "Cramped designs feel cheap. Spacious designs feel premium. It costs nothing to add padding, but it changes perception dramatically.",
                },
                "points": 20,
                "order": 5,
            },
            {
                "card_id": "k6",
                "card_type": "knowledge",
                "title": "Mobile First: Small Screen, Big Priority",
                "content": "Design for mobile first, then expand to desktop. Mobile forces you to prioritize ruthlessly — only the essential survives a 375px screen.",
                "details": {
                    "explanation": "67% of web traffic is mobile. If your design doesn't work on a phone, it doesn't work for most users. Mobile-first also produces cleaner desktop designs because you already eliminated the noise.",
                    "example": "On mobile: one column, thumb-friendly buttons (44px min), no hover effects. On desktop: expand to grid, add secondary info, use hover states.",
                    "whyItMatters": "Desktop-first designs crammed onto mobile are painful. Mobile-first designs expanded to desktop are elegant.",
                },
                "points": 15,
                "order": 6,
            },
            {
                "card_id": "q1",
                "card_type": "quiz",
                "title": "UX vs UI",
                "content": "A beautiful button that users can't find is an example of:",
                "details": {
                    "options": [
                        "Good UX, bad UI",
                        "Bad UX, good UI",
                        "Bad UX, bad UI",
                        "Good UX, good UI",
                    ],
                    "correctAnswer": 1,
                    "explanation": "The button looks great (good UI) but placement/discoverability is poor (bad UX). UX is about functionality and findability, not appearance.",
                },
                "points": 10,
                "order": 7,
            },
            {
                "card_id": "q2",
                "card_type": "quiz",
                "title": "F-Pattern Scanning",
                "content": "Users typically scan web pages in what pattern?",
                "details": {
                    "options": ["Z-pattern", "F-pattern", "Circle pattern", "Random"],
                    "correctAnswer": 1,
                    "explanation": "Eye-tracking studies show users scan in an F-pattern: horizontally across the top, then vertically down the left side.",
                },
                "points": 10,
                "order": 8,
            },
            {
                "card_id": "q3",
                "card_type": "quiz",
                "title": "Color Rule",
                "content": "The 60-30-10 color rule means:",
                "details": {
                    "options": [
                        "60% red, 30% blue, 10% green",
                        "60% text, 30% images, 10% buttons",
                        "60% neutral, 30% secondary, 10% accent",
                        "60% dark, 30% medium, 10% light",
                    ],
                    "correctAnswer": 2,
                    "explanation": "60% neutral background, 30% secondary color for depth, 10% accent for CTAs and highlights. This creates visual balance.",
                },
                "points": 10,
                "order": 9,
            },
            {
                "card_id": "q4",
                "card_type": "quiz",
                "title": "Mobile Touch Target",
                "content": "The minimum recommended touch target size for mobile is:",
                "details": {
                    "options": ["24px", "32px", "44px", "60px"],
                    "correctAnswer": 2,
                    "explanation": "Apple's HIG recommends 44px minimum. Smaller targets cause frustration and mis-taps, especially for larger fingers.",
                },
                "points": 10,
                "order": 10,
            },
            {
                "card_id": "a1",
                "card_type": "action",
                "title": "Hierarchy Audit",
                "content": "Open any popular website. Screenshot it and mark the visual hierarchy: what do you see 1st, 2nd, 3rd? Does it match the site's business goals?",
                "details": {
                    "timeLimit": "5 minutes",
                    "expectedOutput": "Annotated screenshot showing scanning order and hierarchy analysis",
                    "instructorTip": "Great sites: hierarchy matches goals. Bad sites: the logo is the biggest thing and the CTA is buried.",
                },
                "points": 15,
                "order": 11,
            },
            {
                "card_id": "a2",
                "card_type": "action",
                "title": "Mobile Wireframe",
                "content": "Sketch a mobile wireframe (paper or digital) for a food delivery app's home screen. Include: search, categories, featured restaurants, and a cart icon. Prioritize ruthlessly.",
                "details": {
                    "timeLimit": "10 minutes",
                    "expectedOutput": "A clean mobile wireframe showing clear hierarchy and thumb-friendly layout",
                    "instructorTip": "Push for 44px+ touch targets and a clear primary action. If everything is important, nothing is.",
                },
                "points": 20,
                "order": 12,
            },
            {
                "card_id": "a3",
                "card_type": "action",
                "title": "Color Palette Challenge",
                "content": "Create a color palette for a fintech app: 1 primary, 1 accent, 3 neutrals. Justify each choice with the emotion/trust it conveys.",
                "details": {
                    "timeLimit": "5 minutes",
                    "expectedOutput": "5-color palette with psychology justification for each choice",
                    "instructorTip": "Blue + green is overdone in fintech. Challenge them to be intentional, not just follow trends.",
                },
                "points": 15,
                "order": 13,
            },
            {
                "card_id": "d1",
                "card_type": "discussion",
                "title": "Design Trends: Help or Trap?",
                "content": "Glassmorphism, neumorphism, bento grids — design trends come and go. Should you follow them or stick to proven patterns? When do trends help vs. hurt usability?",
                "details": {
                    "discussionGoal": "Develop judgment about when trends serve users vs. when they serve designers' portfolios",
                    "followUp": "Name a trend that improved UX and one that hurt it.",
                },
                "points": 10,
                "order": 14,
            },
            {
                "card_id": "p1",
                "card_type": "power",
                "title": "5-Second Test",
                "content": "Show your wireframe to someone for 5 seconds, then hide it. Ask: 'What is this app for? Where would you tap first?' Their answer reveals your hierarchy's truth.",
                "details": {
                    "usageRule": "Must test with a real person (not a designer). Report their exact words. Bonus points if their answer matches your intent.",
                    "learningEffect": "Users don't analyze — they react. The 5-second test measures first impressions, which determine if users stay or leave.",
                },
                "points": 15,
                "order": 15,
            },
        ],
    },
    {
        "title": "Time Management & Deep Work",
        "slug": "time-management-deep-work",
        "subtitle": "Get More Done in Less Time",
        "description": "Stop being busy and start being productive. Learn proven systems to manage your time, eliminate distractions, and do deep focused work that actually moves the needle on your goals.",
        "category_slug": "productivity",
        "difficulty": "beginner",
        "duration_hours": 3,
        "age_group": "16+",
        "pricing_type": "free",
        "price": 0,
        "is_featured": True,
        "learning_outcomes": [
            "Distinguish between busy work and meaningful work",
            "Apply the Eisenhower Matrix to prioritize ruthlessly",
            "Set up deep work blocks that triple your output",
            "Build sustainable daily routines that protect your energy",
            "Eliminate the top 5 productivity killers",
        ],
        "cards": [
            {
                "card_id": "k1",
                "card_type": "knowledge",
                "title": "Busy ≠ Productive",
                "content": "Working 12 hours means nothing if 10 were spent in meetings, emails, and context-switching. Productivity is output per unit of focused time, not total hours logged.",
                "details": {
                    "explanation": "Cal Newport's research shows the average knowledge worker gets only 2.5 hours of truly focused work per day. The rest is shallow work: email, Slack, meetings, admin. Protecting deep work time is the highest-leverage change you can make.",
                    "example": "Developer A: 10 hours at desk, constantly interrupted, ships 1 feature. Developer B: 4 focused hours, phone off, ships 3 features. B is 3x more productive in 40% of the time.",
                    "whyItMatters": "If you can get 4 hours of genuine deep work daily, you'll outperform 95% of people working twice as long.",
                },
                "points": 20,
                "order": 1,
                "is_preview": True,
            },
            {
                "card_id": "k2",
                "card_type": "knowledge",
                "title": "The Eisenhower Matrix",
                "content": "Four quadrants: Urgent+Important (do now), Important+Not Urgent (schedule), Urgent+Not Important (delegate), Neither (eliminate). Most people live in quadrant 1 and 3, ignoring quadrant 2 where real growth happens.",
                "details": {
                    "explanation": "Quadrant 2 is strategic: learning, planning, relationship-building, exercise, deep work. It's never screaming for attention, so it gets pushed aside. But Q2 work prevents Q1 crises.",
                    "example": "Q1: Server is down (do now). Q2: Set up monitoring to prevent future outages (schedule). Q3: Reply to non-critical emails (delegate). Q4: Scroll social media (eliminate).",
                    "whyItMatters": "Spending more time in Q2 gradually shrinks Q1. Prevention beats firefighting. Strategy beats reaction.",
                },
                "points": 20,
                "order": 2,
                "is_preview": True,
            },
            {
                "card_id": "k3",
                "card_type": "knowledge",
                "title": "Deep Work: The Superpower",
                "content": "Deep Work = cognitively demanding tasks performed without distraction. It's where breakthroughs happen. Cal Newport: 'The ability to do deep work is becoming increasingly rare and increasingly valuable.'",
                "details": {
                    "explanation": "Deep work requires 15-25 minutes to enter flow state. A single interruption resets that timer. That's why 4 one-hour blocks with breaks beat 4 hours with constant interruptions.",
                    "example": "Write code in a 2-hour block with phone in another room, Slack closed, no meetings = ship a feature. Same 2 hours with notifications on = fix a bug and answer 15 messages.",
                    "whyItMatters": "In a world of constant distraction, the ability to focus deeply is a competitive advantage worth more than any tool or framework.",
                },
                "points": 20,
                "order": 3,
            },
            {
                "card_id": "k4",
                "card_type": "knowledge",
                "title": "Time Blocking: Your Calendar Is Your Strategy",
                "content": "If it's not on your calendar, it doesn't exist. Block specific times for deep work, email, meetings, and breaks. Treat deep work blocks like meetings with your most important client — you.",
                "details": {
                    "explanation": "Time blocking forces prioritization. You can't fit 12 hours of tasks into 8 — so you choose the top 3. Batching similar tasks (all emails at 11am and 4pm) reduces context-switching.",
                    "example": "8-10am: Deep work (code/write). 10-10:30: Break. 10:30-11: Email batch. 11-12: Meetings. 12-1: Lunch. 1-3pm: Deep work. 3-3:30: Email. 3:30-5: Collaborative work.",
                    "whyItMatters": "Without time blocking, your day is controlled by whoever messages you first. With it, you control your priorities.",
                },
                "points": 15,
                "order": 4,
            },
            {
                "card_id": "k5",
                "card_type": "knowledge",
                "title": "Energy Management > Time Management",
                "content": "You have the same 24 hours as everyone. What varies is energy. Schedule your hardest work during peak energy (usually morning), routine tasks during dips (usually afternoon).",
                "details": {
                    "explanation": "Chronobiology shows most people have peak cognitive performance 2-4 hours after waking. Use this for deep work. Post-lunch dip (1-3pm) is for admin, emails, easy tasks. Second wind (3-5pm) for creative or collaborative work.",
                    "example": "Morning person: Deep work 7-11am, meetings 11-12, lunch, admin 1-3pm, creative work 3-5pm. Night owl: Admin 9-11am, meetings 11-1pm, deep work 2-6pm, creative 8-11pm.",
                    "whyItMatters": "Doing deep work during your energy dip is like driving with the handbrake on. Matching task difficulty to energy level multiplies output with zero extra effort.",
                },
                "points": 15,
                "order": 5,
            },
            {
                "card_id": "q1",
                "card_type": "quiz",
                "title": "Focus Hours",
                "content": "Research shows the average knowledge worker gets how many truly focused hours per day?",
                "details": {
                    "options": ["1 hour", "2.5 hours", "5 hours", "7 hours"],
                    "correctAnswer": 1,
                    "explanation": "Studies show only about 2.5 hours of genuine deep work per day. The rest is shallow: email, meetings, admin, and context-switching.",
                },
                "points": 10,
                "order": 6,
            },
            {
                "card_id": "q2",
                "card_type": "quiz",
                "title": "Eisenhower Q2",
                "content": "Which Eisenhower quadrant is most neglected but most valuable?",
                "details": {
                    "options": [
                        "Q1: Urgent + Important",
                        "Q2: Important + Not Urgent",
                        "Q3: Urgent + Not Important",
                        "Q4: Neither",
                    ],
                    "correctAnswer": 1,
                    "explanation": "Q2 (Important, Not Urgent) includes planning, learning, and prevention. It never screams for attention, so it gets ignored — but it prevents crises and drives growth.",
                },
                "points": 10,
                "order": 7,
            },
            {
                "card_id": "q3",
                "card_type": "quiz",
                "title": "Flow State Entry",
                "content": "How long does it typically take to enter a deep flow state?",
                "details": {
                    "options": [
                        "2-3 minutes",
                        "15-25 minutes",
                        "45-60 minutes",
                        "Over 2 hours",
                    ],
                    "correctAnswer": 1,
                    "explanation": "It takes 15-25 minutes to enter flow. A single notification resets this timer. That's why uninterrupted blocks are essential.",
                },
                "points": 10,
                "order": 8,
            },
            {
                "card_id": "q4",
                "card_type": "quiz",
                "title": "Peak Performance",
                "content": "For most people, peak cognitive performance occurs:",
                "details": {
                    "options": [
                        "Right after waking",
                        "2-4 hours after waking",
                        "After lunch",
                        "Late at night",
                    ],
                    "correctAnswer": 1,
                    "explanation": "Cortisol (alertness hormone) peaks 2-4 hours after waking for most chronotypes. This is your deep work window.",
                },
                "points": 10,
                "order": 9,
            },
            {
                "card_id": "a1",
                "card_type": "action",
                "title": "Time Audit",
                "content": "Track how you spend the next 3 hours in 30-minute blocks. Be brutally honest. How much was deep work? How much was reactive?",
                "details": {
                    "timeLimit": "3 hours (async)",
                    "expectedOutput": "A time log with categories: deep work, shallow work, distraction, break",
                    "instructorTip": "Most people are shocked. The gap between perceived and actual deep work is usually 60%+.",
                },
                "points": 20,
                "order": 10,
            },
            {
                "card_id": "a2",
                "card_type": "action",
                "title": "Eisenhower Sort",
                "content": "List your top 10 to-dos for this week. Place each in the Eisenhower Matrix. How many are actually Q2? Move at least 2 Q3/Q4 items to delegate or eliminate.",
                "details": {
                    "timeLimit": "5 minutes",
                    "expectedOutput": "10 tasks categorized into 4 quadrants with actions for Q3/Q4",
                    "instructorTip": "If everything is Q1 (urgent+important), they haven't been investing in Q2. Point this out.",
                },
                "points": 20,
                "order": 11,
            },
            {
                "card_id": "a3",
                "card_type": "action",
                "title": "Tomorrow's Time Block",
                "content": "Design tomorrow's schedule using time blocking. Include: 2+ hours of deep work, email batches (max 2), and a real lunch break. Commit to following it.",
                "details": {
                    "timeLimit": "5 minutes",
                    "expectedOutput": "A complete time-blocked schedule for tomorrow",
                    "instructorTip": "Challenge them to actually follow it and report back. Planning is easy; execution reveals habits.",
                },
                "points": 20,
                "order": 12,
            },
            {
                "card_id": "d1",
                "card_type": "discussion",
                "title": "Always-On Culture",
                "content": "Many workplaces expect instant replies to messages. How do you protect deep work time without seeming unresponsive or difficult?",
                "details": {
                    "discussionGoal": "Develop strategies for setting boundaries in always-on environments",
                    "followUp": "Have you ever tried going offline for a few hours? What happened?",
                },
                "points": 10,
                "order": 13,
            },
            {
                "card_id": "d2",
                "card_type": "discussion",
                "title": "Hustle Culture vs. Rest",
                "content": "Is working more hours always better? When does rest become a productivity tool rather than laziness? Share your experience with overwork and recovery.",
                "details": {
                    "discussionGoal": "Reframe rest as strategic, not indulgent",
                    "followUp": "What is one rest practice you could add to your weekly routine?",
                },
                "points": 10,
                "order": 14,
            },
            {
                "card_id": "p1",
                "card_type": "power",
                "title": "Phone Jail",
                "content": "Put your phone in another room for your next 2-hour deep work block. No exceptions. Report what happened to your focus and output.",
                "details": {
                    "usageRule": "Must actually do it and report results. Earn bonus points if output measurably increased.",
                    "learningEffect": "The mere presence of a phone — even face down — reduces cognitive capacity by 10% (University of Texas study).",
                },
                "points": 15,
                "order": 15,
            },
        ],
    },
]


class Command(BaseCommand):
    help = "Seed 5 diverse courses across Tech, Business, Soft Skills, Design, Personal Development"

    def add_arguments(self, parser):
        parser.add_argument(
            "--clear", action="store_true", help="Clear all seeded data first"
        )

    def handle(self, *args, **options):
        from api.courses.publish_guard import allow_ungated_publish

        with allow_ungated_publish():  # staff-only seed: curated courses are created as published
            return self._handle_seed(*args, **options)

    def _handle_seed(self, *args, **options):
        if options["clear"]:
            self.stdout.write("Clearing seeded courses...")
            for c_list in [COURSES, COURSES2]:
                for c in c_list:
                    Course.objects.filter(slug=c["slug"]).delete()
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

        # Create categories
        cat_map = {}
        for cat_data in CATEGORIES:
            parent, _ = CourseCategory.objects.get_or_create(
                slug=cat_data["slug"],
                defaults={
                    "name": cat_data["name"],
                    "icon": cat_data.get("icon", ""),
                    "order": cat_data["order"],
                },
            )
            cat_map[cat_data["slug"]] = parent
            for sub in cat_data.get("subs", []):
                child, _ = CourseCategory.objects.get_or_create(
                    slug=sub["slug"],
                    defaults={
                        "name": sub["name"],
                        "parent": parent,
                        "icon": sub.get("icon", ""),
                        "order": sub["order"],
                    },
                )
                cat_map[sub["slug"]] = child
        self.stdout.write(f"  Categories: {len(cat_map)} created/found")

        # Create courses
        all_courses = COURSES + COURSES2
        for course_data in all_courses:
            cat = cat_map.get(course_data["category_slug"])
            if not cat:
                self.stdout.write(
                    self.style.WARNING(
                        f'  Category {course_data["category_slug"]} not found, skipping'
                    )
                )
                continue

            cards_data = course_data.pop("cards")
            slug = course_data.pop("slug")
            cat_slug = course_data.pop("category_slug")

            course, created = Course.objects.get_or_create(
                slug=slug,
                defaults={
                    **course_data,
                    "category": cat,
                    "instructor": instructor,
                    "status": "published",
                    "published_at": timezone.now(),
                },
            )

            if created or not course.cards.exists():
                cards = []
                for c in cards_data:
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
                course.calculate_totals()
                self.stdout.write(
                    f"  ✅ {course.title}: {len(cards)} cards, {course.total_points} pts"
                )
            else:
                self.stdout.write(
                    f"  ⏭  {course.title}: already exists ({course.cards.count()} cards)"
                )

        total = Course.objects.filter(status="published").count()
        self.stdout.write(
            self.style.SUCCESS(f"\nDone! {total} total published courses")
        )
