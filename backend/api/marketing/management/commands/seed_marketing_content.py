"""
Seed command for marketing content (testimonials, landing page content)
"""

from django.core.management.base import BaseCommand
from api.marketing.models import LandingPageContent, Testimonial


class Command(BaseCommand):
    help = "Seed marketing content with initial data"

    def handle(self, *args, **options):
        self.seed_landing_content()
        self.seed_testimonials()
        self.stdout.write(self.style.SUCCESS("Marketing content seeded successfully!"))

    def seed_landing_content(self):
        content_data = [
            {
                "section": "hero_title",
                "content_en": "Transform Your Career with AI-Powered Learning",
                "content_ar": "طور مسيرتك المهنية مع التعلم المدعوم بالذكاء الاصطناعي",
            },
            {
                "section": "hero_subtitle",
                "content_en": "Personalized learning paths, AI coaching, and gamified experiences to accelerate your professional growth.",
                "content_ar": "مسارات تعلم مخصصة، تدريب ذكي، وتجارع معسكية لتسريع نموك المهني.",
            },
            {
                "section": "stats",
                "content_en": '{"students": "10,000+", "courses": "500+", "success_rate": "95%"}',
                "content_ar": '{"students": "+10,000", "courses": "+500", "success_rate": "95%"}',
            },
            {
                "section": "features",
                "content_en": '[{"title": "AI Career Coach", "description": "Get personalized guidance 24/7"}, {"title": "Adaptive Learning", "description": "Content that adapts to your pace"}, {"title": "Gamified Experience", "description": "Earn badges and climb leaderboards"}]',
                "content_ar": '[{"title": "مدرب مهني ذكي", "description": "احصل على إرشاد مخصص على مدار الساعة"}, {"title": "تعلم تكيفي", "description": "محتوى يتكيف مع سرعتك"}, {"title": "تجربة معسكية", "description": "اكسب الشارات وتسلق لوحات المتصدرين"}]',
            },
            {
                "section": "cta_text",
                "content_en": "Start Your Journey Today",
                "content_ar": "ابدأ رحلتك اليوم",
            },
            {
                "section": "footer_text",
                "content_en": "© 2024 E-USAM. All rights reserved. Empowering careers through intelligent learning.",
                "content_ar": "© 2024 E-USAM. جميع الحقوق محفوظة. تمكين المسارات المهنية من خلال التعلم الذكي.",
            },
        ]

        for data in content_data:
            obj, created = LandingPageContent.objects.update_or_create(
                section=data["section"],
                defaults={"content_en": data["content_en"], "content_ar": data["content_ar"], "is_active": True},
            )
            action = "Created" if created else "Updated"
            self.stdout.write(f"  {action} landing content: {data['section']}")

    def seed_testimonials(self):
        testimonials_data = [
            {
                "name": "Ahmed Hassan",
                "name_ar": "أحمد حسن",
                "role": "Software Engineer",
                "role_ar": "مهندس برمجيات",
                "quote": "E-USAM transformed my career. The AI coach helped me identify skill gaps and create a personalized learning path that landed me my dream job.",
                "quote_ar": "حول E-USAM مسيرتي المهنية. ساعدني المدرب الذكي في تحديد فجوات المهارات وإنشاء مسار تعلم مخصص جلب لي وظيفة أحلامي.",
                "avatar_url": "",
                "is_featured": True,
                "order": 1,
            },
            {
                "name": "Sara Mohamed",
                "name_ar": "سارة محمد",
                "role": "Data Scientist",
                "role_ar": "عالمة بيانات",
                "quote": "The gamified learning experience kept me motivated throughout my journey. I earned badges, competed on leaderboards, and actually enjoyed learning!",
                "quote_ar": "تجربة التعلم المعسكية أبقتني متحمسة طوال رحلتي. كسبت الشارات، تنافست على لوحات المتصدرين، واستمتعت بالتعلم فعلاً!",
                "avatar_url": "",
                "is_featured": True,
                "order": 2,
            },
            {
                "name": "Omar Khalil",
                "name_ar": "عمر خليل",
                "role": "Product Manager",
                "role_ar": "مدير منتج",
                "quote": "The career path recommendations were spot-on. The AI understood my goals and suggested courses that perfectly aligned with my aspirations.",
                "quote_ar": "توصيات المسار المهني كانت دقيقة جداً. فهم الذكاء الاصطناعي أهدافي واقترح دورات تتوافق تماماً مع طموحاتي.",
                "avatar_url": "",
                "is_featured": True,
                "order": 3,
            },
        ]

        for data in testimonials_data:
            obj, created = Testimonial.objects.update_or_create(
                name=data["name"],
                defaults={
                    "name_ar": data["name_ar"],
                    "role": data["role"],
                    "role_ar": data["role_ar"],
                    "quote": data["quote"],
                    "quote_ar": data["quote_ar"],
                    "avatar_url": data["avatar_url"],
                    "is_featured": data["is_featured"],
                    "order": data["order"],
                    "is_active": True,
                },
            )
            action = "Created" if created else "Updated"
            self.stdout.write(f"  {action} testimonial: {data['name']}")