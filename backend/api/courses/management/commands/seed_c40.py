from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.utils import timezone
from api.courses.models import CourseCategory, Course, Card

User = get_user_model()
COURSE = {
    "title": "Freelance Client Management",
    "slug": "freelance-client-management",
    "subtitle": "Get Paid on Time, Avoid Nightmare Clients, Build Long-Term Relationships",
    "description": "Finding clients is hard. Keeping great ones and losing bad ones is a skill. This course covers contracts, scope management, communication systems, late payment handling, and how to turn one-off clients into long-term retainers.",
    "category_slug": "niche",
    "difficulty": "intermediate",
    "pricing_type": "one_time",
    "price": "39.00",
    "duration_hours": 5,
    "age_group": "18+",
    "language": "en",
    "learning_outcomes": [
        "Qualify clients before taking the project",
        "Write a contract that protects you without a lawyer",
        "Manage scope creep without damaging the relationship",
        "Handle late payments professionally",
        "Turn project clients into retainer clients",
    ],
    "status": "published",
    "is_featured": False,
}
CARDS = [
    {
        "card_id": "k1",
        "card_type": "knowledge",
        "title": "Client Qualification — Fire Them Before You Hire Them",
        "content": "Not all clients are worth having. The time spent on a bad client costs more than the revenue they bring. Learn to identify and disqualify them early.",
        "details": {
            "explanation": "Red flags to watch for:\n- Asks to 'pick your brain' before paying\n- Has a tight budget but huge expectations\n- Needs it 'ASAP' with no defined deadline\n- Has already fired another freelancer on this project\n- Cannot explain what success looks like\n- Ghosts during the proposal process then reappears urgently\n\nQualification questions:\n1. What is the deadline and why?\n2. Who else have you worked with on this before?\n3. What does success look like for you in 90 days?\n4. What is the budget range?\n5. Who is the decision-maker?",
            "example": "A client who says 'we just need someone to clean up what the last developer did' has already created a nightmare. The last developer did not fail — the client failed to communicate. Spot the pattern. Decline the project.",
            "whyItMatters": "One difficult client can consume 40% of your time while representing 15% of your revenue. Disqualifying them frees capacity for 3 great clients.",
        },
        "points": 10,
        "order": 1,
        "is_preview": True,
    },
    {
        "card_id": "k2",
        "card_type": "knowledge",
        "title": "The Freelance Contract — 5 Clauses You Must Have",
        "content": "A contract is not about distrust — it is about clarity. Defined expectations prevent 90% of client disputes before they start.",
        "details": {
            "explanation": "5 essential contract clauses:\n\n1. Scope of work: exactly what is included AND what is not. List deliverables explicitly.\n\n2. Payment terms: amount, schedule (50% upfront, 50% on delivery), method, and late fee (1.5%/month after 14 days).\n\n3. Revision policy: how many rounds are included? What constitutes a revision vs. new work?\n\n4. Intellectual property: work belongs to client upon full payment. Not before.\n\n5. Termination clause: either party can terminate with X days notice. You keep work completed to date.",
            "example": "Without a contract: client receives the work, is unhappy with 'the direction', requests unlimited revisions, then disputes final payment.\n\nWith a contract: 'Two revision rounds included. Additional rounds billed at $X/hour. Work does not transfer until payment clears.'",
            "whyItMatters": "Bonsai, HelloSign, and Docusign all offer freelance contract templates. A contract costs 15 minutes. A legal dispute costs thousands and months.",
        },
        "points": 10,
        "order": 2,
    },
    {
        "card_id": "k3",
        "card_type": "knowledge",
        "title": "Scope Creep — The Silent Project Killer",
        "content": "Scope creep is when a project grows beyond what was agreed without additional payment. It is the most common reason freelancers underearned on projects that should have been profitable.",
        "details": {
            "explanation": "Scope creep forms:\n- 'Can you just add one small thing?'\n- 'While you are in there, can you also...'\n- 'I thought that included...'\n- 'We decided to change the direction'\n\nThe three responses:\n\n1. Small addition (under 30 min): do it, note it. 'Happy to add this. As a heads up, I am tracking this as out-of-scope for future reference.'\n\n2. Medium addition: 'This is outside our original scope. I can add it for $X — want me to send an addendum?'\n\n3. Direction change: 'This changes the scope significantly. Let us schedule a call to reassess timeline, scope, and budget before I proceed.'",
            "example": "A web designer agreed to a 5-page website. By project end: 11 pages, 3 logo revisions, and copywriting for every page. Total extra work: 40 hours. Extra charged: $0. Reason: no contract, no scope change process.",
            "whyItMatters": "Scope management is not rude — it is professional. Clients respect freelancers who hold scope. It signals that your time has value.",
        },
        "points": 10,
        "order": 3,
    },
    {
        "card_id": "a1",
        "card_type": "action",
        "title": "Write Your Scope of Work",
        "content": "Choose a real or imagined project. Write a complete scope of work document. Include: deliverables list, what is NOT included, revision policy, timeline, and payment milestones.",
        "details": {
            "timeLimit": "20 minutes",
            "expectedOutput": "A formatted scope document with all 5 sections.\nDeliverables: specific, numbered, unambiguous.\nExclusions: at least 3 things explicitly NOT included.\nRevisions: number of rounds and what happens if exceeded.\nTimeline: milestone dates.\nPayment: amounts and trigger events.",
            "instructorTip": "The exclusions section is as important as the deliverables. If you are building an app, explicitly exclude: server setup, third-party integrations not listed, bug fixes after handover, ongoing maintenance. Every exclusion prevents a future argument.",
        },
        "points": 20,
        "order": 4,
    },
    {
        "card_id": "q1",
        "card_type": "quiz",
        "title": "Scope Creep Quiz",
        "content": "A client asks you to add a feature not in the original scope. You estimate it will take 3 hours. What is the professional response?",
        "details": {
            "options": [
                "Add it for free to keep the client happy",
                "Refuse — it was not in the scope",
                "Acknowledge the request, note it is out of scope, and offer a price for the addition",
                "Finish the project first, then bill for the extra work at the end",
            ],
            "correctAnswer": 2,
            "explanation": "Acknowledge, scope, price. This is professional. The client is not wrong to ask — and you are not wrong to charge. Option A trains clients to keep asking. Option B is unnecessarily rigid. Option D leads to invoice disputes when the client did not expect extra charges.",
        },
        "points": 15,
        "order": 5,
    },
    {
        "card_id": "k4",
        "card_type": "knowledge",
        "title": "Getting Paid — Handling Late Payments Professionally",
        "content": "The most uncomfortable freelance skill. Done right, you get paid without damaging the relationship. Done wrong, you either lose money or lose the client.",
        "details": {
            "explanation": "Late payment escalation ladder:\n\nDay 1 after due: friendly reminder. 'Hi [name], just a note that invoice #X for $Y was due yesterday. Please let me know if you have any questions.'\n\nDay 7: firm reminder with late fee notice. 'Invoice #X is now 7 days overdue. Per our agreement, a late fee of 1.5% will apply from the due date.'\n\nDay 14: pause work. 'I have paused work on [project] pending payment of invoice #X. Let me know when it has been processed so we can resume.'\n\nDay 30: formal demand letter. Consider collections or small claims court.\n\nPrevention:\n- 50% upfront, always\n- Net 7 or Net 14, not Net 30\n- Auto-invoicing with payment reminders",
            "example": "The most powerful leverage: do not deliver final work until final payment clears. 'The final deliverables will be sent within 1 hour of payment confirmation.' Kind, professional, and ensures payment.",
            "whyItMatters": "The average freelancer is owed $6,000 in unpaid invoices at any given time. Systems prevent this — not hoping clients will pay.",
        },
        "points": 10,
        "order": 6,
    },
    {
        "card_id": "q2",
        "card_type": "quiz",
        "title": "Contract Quiz",
        "content": "According to best practices, when should intellectual property transfer to the client?",
        "details": {
            "options": [
                "When the work is delivered",
                "When the project starts",
                "When full payment is received",
                "When the client approves the work",
            ],
            "correctAnswer": 2,
            "explanation": "IP transfers upon full payment. This gives you leverage to collect final payment. Before payment: you own the work. After payment: they own the work. This is industry standard and protects you from clients who use the work without paying the final invoice.",
        },
        "points": 15,
        "order": 7,
    },
    {
        "card_id": "d1",
        "card_type": "discussion",
        "title": "Your Worst Client Story",
        "content": "Every freelancer has one. Share your most challenging client experience — scope creep, non-payment, moving goalposts, or just a personality mismatch. What warning signs did you ignore? What would you do differently today?",
        "details": {
            "discussionGoal": "Learning from others' difficult clients is safer and faster than learning from your own. Shared experiences build pattern recognition for client warning signs.",
            "followUp": "Describe your ideal client. Be specific: industry, company size, personality, communication style, budget, project type. The clearer you are about who you want to work with, the easier it is to recognize and attract them.",
        },
        "points": 15,
        "order": 8,
    },
    {
        "card_id": "a2",
        "card_type": "action",
        "title": "Design Your Client Onboarding System",
        "content": "Design a client onboarding process for a new project. From signed contract to first deliverable. Include every step, who is responsible, and what tool or document is used.",
        "details": {
            "timeLimit": "25 minutes",
            "expectedOutput": "A numbered checklist of 8-12 steps.\nFor each step: action, owner (you or client), tool/document used, timing.\nCovering: contract signing, payment, kickoff call, asset collection, communication channel setup, first check-in.",
            "instructorTip": "A smooth onboarding experience sets the tone for the entire project. Clients who feel guided in the first week trust you more and ask for fewer changes. The goal: client knows exactly what to expect, what to provide, and when to expect deliverables — before work begins.",
        },
        "points": 25,
        "order": 9,
    },
    {
        "card_id": "p1",
        "card_type": "power",
        "title": "Contract Audit",
        "content": "Play this card: share your current freelance contract (or a template). Others identify missing clauses, vague language, or gaps that could cause disputes. You identify the 3 highest-risk issues and commit to fixing them.",
        "details": {
            "usageRule": "Post your contract (redact client info). Others comment on: missing protections, unclear language, unenforceable clauses, and missing exclusions. You respond: which risks are most serious? What will you fix before your next project?",
            "learningEffect": "Contract gaps are invisible until they cost you. External review by other freelancers who have experienced disputes catches risks that self-review misses.",
        },
        "points": 0,
        "order": 10,
    },
]


class Command(BaseCommand):
    help = "Seed: Freelance Client Management"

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

        ar_file = Path(__file__).parent / "seed_c40_ar.json"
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
