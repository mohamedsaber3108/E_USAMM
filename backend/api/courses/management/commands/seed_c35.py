from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.utils import timezone
from api.courses.models import CourseCategory, Course, Card

User = get_user_model()
COURSE = {
    "title": "Figma for UI Designers",
    "slug": "figma-for-ui-designers",
    "subtitle": "Design Real Products with the Industry Standard Tool",
    "description": "Figma is used by designers at Google, Airbnb, Uber, and every modern tech company. This course teaches the full Figma workflow: frames, auto-layout, components, variants, prototyping, and developer handoff — so you can design real, production-ready interfaces.",
    "category_slug": "ui-ux-design",
    "difficulty": "beginner",
    "pricing_type": "one_time",
    "price": "49.00",
    "duration_hours": 8,
    "age_group": "16+",
    "language": "en",
    "learning_outcomes": [
        "Navigate Figma's interface and core tools with confidence",
        "Build reusable components and a design system",
        "Use Auto Layout to create responsive designs",
        "Prototype interactions and flows without code",
        "Hand off designs to developers with specs and assets",
    ],
    "status": "published",
    "is_featured": False,
}
CARDS = [
    {
        "card_id": "k1",
        "card_type": "knowledge",
        "title": "Why Figma Won the Design Tool War",
        "content": "Figma replaced Sketch, Adobe XD, and InVision by doing something none of them could: run entirely in the browser with real-time collaboration.",
        "details": {
            "explanation": "Before Figma: designer works in Sketch → exports → developer downloads file → they are already out of sync.\n\nWith Figma: designer, developer, and PM are all in the same file simultaneously. No exports. No version conflicts. No email chains of design files.\n\nFigma advantages:\n- Browser-based: works on any OS\n- Real-time multiplayer: like Google Docs for design\n- Free tier: full functionality for 3 projects\n- Developer mode: specs, CSS, assets — built in\n- Components: design systems at scale",
            "example": "Figma's 2022 acquisition by Adobe for $20B was blocked by regulators. The reason: Figma had already won. Its market share in professional UI design was dominant enough that regulators considered the acquisition anti-competitive.",
            "whyItMatters": "Figma is the required tool for UI/UX jobs at essentially every tech company. Learning it is not optional if you want to work in product design.",
        },
        "points": 10,
        "order": 1,
        "is_preview": True,
    },
    {
        "card_id": "k2",
        "card_type": "knowledge",
        "title": "Frames, Layers, and the Figma Mental Model",
        "content": "Figma organizes everything into frames and layers. Understanding this hierarchy is the foundation of building structured, maintainable designs.",
        "details": {
            "explanation": "Frame: a container for your design. Represents a screen, component, or section. Always start with a frame.\n\nLayers panel (left sidebar): everything in your design is a layer — frames, shapes, text, images, components. Organize with groups and proper naming.\n\nNaming convention:\n- Screens: 01-Home, 02-Login, 03-Dashboard\n- Components: Button/Primary, Button/Secondary\n- Layers: use descriptive names, not 'Rectangle 7'\n\nShortcuts to learn first:\nF = frame\nR = rectangle\nT = text\nV = move\nK = scale\nCtrl/Cmd + D = duplicate",
            "example": "A mobile app frame:\nFrame: iPhone 14 (390×844)\n  Header layer\n    Logo\n    Nav icons\n  Hero section\n    Background image\n    Headline text\n    CTA button\n  Card list\n    Card 1\n    Card 2\n\nNamed layers = navigable design = maintainable file.",
            "whyItMatters": "Unnamed, unorganized Figma files are impossible to hand off to developers and painful to update. Naming discipline from day one saves hours every week.",
        },
        "points": 10,
        "order": 2,
    },
    {
        "card_id": "k3",
        "card_type": "knowledge",
        "title": "Auto Layout — Responsive Design Without Code",
        "content": "Auto Layout makes your frames respond to content — like CSS flexbox, but visual. It's the most important Figma feature for building real, production-ready designs.",
        "details": {
            "explanation": "Auto Layout converts a frame into a flex container:\n- Direction: horizontal or vertical\n- Spacing: gap between items\n- Padding: space around content\n- Fill/Fixed: items grow or stay fixed width\n\nWhy it matters:\n- Buttons resize as text changes\n- Lists grow as items are added\n- Components adapt across screen sizes\n- Designs match how CSS actually works\n\nShortcut: Shift + A on a selected frame or group.",
            "example": "Without Auto Layout: button has fixed width. Change the text to 'Add to Cart' and text overflows.\n\nWith Auto Layout: button wraps around its text. Change text to anything — button adjusts. Padding stays consistent. This is how real buttons work in code.",
            "whyItMatters": "Designs built without Auto Layout break when text changes, translations are added, or screen sizes vary. Auto Layout designs behave like real interfaces.",
        },
        "points": 10,
        "order": 3,
    },
    {
        "card_id": "a1",
        "card_type": "action",
        "title": "Design a Mobile Login Screen",
        "content": "In Figma (free at figma.com), create a mobile login screen using Auto Layout. Must include: logo, headline, email input, password input, login button, and forgot password link. All built with Auto Layout.",
        "details": {
            "timeLimit": "30 minutes",
            "expectedOutput": "A shareable Figma link (File → Share → Anyone with link can view).\nAll elements in named layers.\nLogin button built with Auto Layout (resizes with text).\nInputs built with proper padding.",
            "instructorTip": "Start with the frame (F key, select iPhone 14 from presets).\nBuild the button first — it's the simplest Auto Layout component.\nFrame → Shift+A → set padding 12px vertical, 24px horizontal.\nThen build the form fields, then stack them all in a parent Auto Layout frame.",
        },
        "points": 20,
        "order": 4,
    },
    {
        "card_id": "q1",
        "card_type": "quiz",
        "title": "Auto Layout Quiz",
        "content": "You have a button component with Auto Layout. You change the label from 'Save' to 'Save and Continue'. What happens to the button?",
        "details": {
            "options": [
                "The text overflows outside the button boundary",
                "The button width adjusts automatically to fit the new text",
                "The font size shrinks to fit",
                "Nothing — Auto Layout only affects vertical layouts",
            ],
            "correctAnswer": 1,
            "explanation": "Auto Layout makes the button resize to fit its content. This is the core benefit — the button behaves like a real CSS button, growing and shrinking with its label. Without Auto Layout, the text would overflow or you'd need to manually resize the button.",
        },
        "points": 15,
        "order": 5,
    },
    {
        "card_id": "k4",
        "card_type": "knowledge",
        "title": "Components and Variants — Design Systems at Scale",
        "content": "A component is a reusable design element. A variant is a version of a component (default, hover, disabled). Together they form a design system that keeps every screen consistent.",
        "details": {
            "explanation": "Component: create a master component (Ctrl/Cmd + Alt + K). Every instance is linked — change the master, all instances update.\n\nVariants: one component with multiple states.\nButton component variants:\n- Type: Primary / Secondary / Destructive\n- Size: Small / Medium / Large\n- State: Default / Hover / Disabled / Loading\n\nWhen to create a component:\nIf you use something more than twice, it should be a component.\n\nDesign system = organized library of components used across all screens.",
            "example": "Without components: 50 screens. Button style changes. Must update 50 screens manually.\n\nWith components: one Button master component. Update once. All 50 screens update instantly.\n\nThis is how Figma design systems power products like Airbnb's DLS and Google's Material Design.",
            "whyItMatters": "Consistency is trust. Inconsistent UIs feel broken. Components enforce consistency at zero ongoing cost.",
        },
        "points": 10,
        "order": 6,
    },
    {
        "card_id": "q2",
        "card_type": "quiz",
        "title": "Components Quiz",
        "content": "You have a button component used on 40 different screens. You need to change the border radius on all buttons. What is the fastest way?",
        "details": {
            "options": [
                "Select each button individually and update",
                "Use Edit → Find and Replace",
                "Edit the master component — all instances update automatically",
                "Export all screens and update in CSS",
            ],
            "correctAnswer": 2,
            "explanation": "Editing the master component propagates the change to all instances instantly — across all 40 screens simultaneously. This is the core power of components: single source of truth. Change once, update everywhere.",
        },
        "points": 15,
        "order": 7,
    },
    {
        "card_id": "d1",
        "card_type": "discussion",
        "title": "Your Figma Disaster",
        "content": "Share a Figma file that went wrong — disorganized layers, missing components, no Auto Layout, inconsistent spacing. What happened when you had to update it? What would you do differently today?",
        "details": {
            "discussionGoal": "Every designer has a horror file. Sharing bad practices normalizes learning from mistakes and cements why components, naming, and Auto Layout matter.",
            "followUp": "Post a link to your best Figma work (or the login screen from the action card). Give and receive one specific piece of feedback on the structure — not just the aesthetics.",
        },
        "points": 15,
        "order": 8,
    },
    {
        "card_id": "a2",
        "card_type": "action",
        "title": "Build a Mini Design System",
        "content": "Create a Figma page called 'Design System'. Build: a color palette (4 colors with hex codes), a typography scale (H1/H2/Body/Caption as text styles), and 3 components (Button, Input field, Card). Use Auto Layout on all three.",
        "details": {
            "timeLimit": "40 minutes",
            "expectedOutput": "Figma link with a Design System page.\n4 color styles defined.\n4 text styles defined.\n3 Auto Layout components.\nAll layers named.\nBonus: add hover variants to the button.",
            "instructorTip": "Define colors as Figma styles first (click the fill color → Style icon → +). Then reference them in your components. This way, if you change the primary color, every component updates.\n\nSame for text: define styles, don't just set font sizes manually.",
        },
        "points": 25,
        "order": 9,
    },
    {
        "card_id": "p1",
        "card_type": "power",
        "title": "Design System Swap",
        "content": "Play this card: share your design system Figma link. Another learner must redesign one screen using ONLY your components. You review: were your components flexible enough? What gaps did they expose?",
        "details": {
            "usageRule": "Share your design system. Another learner builds one screen using only your components. Post the result. You review: what was missing? What needed improvising? This reveals design system gaps you cannot see by yourself.",
            "learningEffect": "A design system is only good if others can use it without asking questions. Testing it with a real user reveals documentation gaps, flexibility limits, and missing states that solo review never catches.",
        },
        "points": 0,
        "order": 10,
    },
]


class Command(BaseCommand):
    help = "Seed: Figma for UI Designers"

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

        ar_file = Path(__file__).parent / "seed_c35_ar.json"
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
