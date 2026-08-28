"""
Data-fix: Clean corrupted Arabic content for two courses.

Courses affected:
  1. find-your-why-skills-niche-value-proposition (title_ar, description_ar, card k4)
  2. agile-scrum-for-teams (title_ar, card k2 title_ar, card k4 title_ar)

Root cause: LLM translation pipeline leaked prompt scaffolding into _ar fields.

Usage: python manage.py fix_corrupted_arabic_content_aug2026 [--dry-run]
"""

from django.core.management.base import BaseCommand
from api.courses.models import Course, Card


FIXES = {
    "find-your-why-skills-niche-value-proposition": {
        "course": {
            "title_ar": "اكتشف هدفك — المهارات والتخصص والقيمة المقترحة",
            "description_ar": (
                "يساعد هذا المقرر المستقلين على تحديد مهاراتهم الجوهرية "
                "وبناء تخصص فريد. سيتعلم الطلاب كيفية صياغة قيمة مقترحة مقنعة "
                "وفهم ملامح العميل المثالي."
            ),
        },
        "cards": {
            "k4": {
                "title_ar": "معادلة التخصص المثالي",
                "content_ar": (
                    "التخصص المثالي = (مهاراتك + شغفك + طلب السوق) - الأسواق المشبعة"
                ),
                "details_ar": {
                    "explanation": (
                        "المهارات وحدها لا تكفي. الشغف يبقيك مستمرًا في الأوقات الصعبة. "
                        "الطلب يعني أن الناس سيدفعون. وتجنب التشبع يعني قدرتك على المنافسة فعلًا."
                    ),
                    "example": (
                        "تحب اللياقة + ماهر في تحرير الفيديو + طلب متزايد على المحتوى العمودي "
                        "= محرر TikTok/Reels لمدربي اللياقة. تخصص محدد ومربح وممتع."
                    ),
                    "whyItMatters": (
                        "تخصص ينقصه أحد العناصر الأربعة سيصيبك بالملل أو الإفلاس أو الإرهاق. "
                        "المعادلة تحميك من الثلاثة."
                    ),
                },
            },
        },
    },
    "agile-scrum-for-teams": {
        "course": {
            "title_ar": "أساليب العمل الرشيقة وطريقة سكرام للفرق",
        },
        "cards": {
            "k2": {
                "title_ar": "أدوار سكرام — ثلاثة أشخاص ومساءلة واضحة",
                "content_ar": (
                    "يحتوي سكرام على ثلاثة أدوار فقط: مالك المنتج، ومدير سكرام، "
                    "وفريق التطوير. لا مسؤولين ولا لجان. كل دور يحمل مسؤولية مميزة."
                ),
            },
            "k4": {
                "title_ar": "الاجتماع الاستعادي — حيث تتحسّن الفرق فعليًا",
                "content_ar": (
                    "الاجتماع الاستعادي هو أكثر طقوس سكرام استهانة بقيمته. "
                    "الفرق التي تجري اجتماعات استعادية صادقة تتحسن بشكل مضاعف. "
                    "والفرق التي تتخطاها تكرر نفس الأخطاء إلى ما لا نهاية."
                ),
            },
        },
    },
}


class Command(BaseCommand):
    help = "Fix corrupted Arabic content for find-your-why and agile-scrum courses"

    def add_arguments(self, parser):
        parser.add_argument(
            "--dry-run", action="store_true", help="Show changes without applying"
        )

    def handle(self, *args, **options):
        dry_run = options["dry_run"]
        prefix = "[DRY RUN] " if dry_run else ""

        for slug, fix_data in FIXES.items():
            try:
                course = Course.objects.get(slug=slug)
            except Course.DoesNotExist:
                self.stderr.write(f"Course not found: {slug}")
                continue

            # Fix course fields
            course_fixes = fix_data.get("course", {})
            if course_fixes:
                for field, value in course_fixes.items():
                    old_value = getattr(course, field, "")
                    setattr(course, field, value)
                    self.stdout.write(f"{prefix}{slug}.{field}:")
                    self.stdout.write(f"  OLD: {(old_value or '')[:80]}...")
                    self.stdout.write(f"  NEW: {value[:80]}...")
                if not dry_run:
                    course.save(update_fields=list(course_fixes.keys()))

            # Fix card fields
            card_fixes = fix_data.get("cards", {})
            for card_id, card_data in card_fixes.items():
                try:
                    card = Card.objects.get(course=course, card_id=card_id)
                except Card.DoesNotExist:
                    self.stderr.write(f"Card not found: {slug}/{card_id}")
                    continue

                update_fields = []
                for field, value in card_data.items():
                    old_value = getattr(card, field, "")
                    setattr(card, field, value)
                    update_fields.append(field)
                    display_old = str(old_value)[:80] if old_value else ""
                    display_new = str(value)[:80] if value else ""
                    self.stdout.write(f"{prefix}{slug}/{card_id}.{field}:")
                    self.stdout.write(f"  OLD: {display_old}...")
                    self.stdout.write(f"  NEW: {display_new}...")

                if not dry_run:
                    card.save(update_fields=update_fields)

        self.stdout.write(
            self.style.SUCCESS(f"{prefix}Arabic content fix complete.")
        )
