"""
Django management command to seed default welcome messages
"""
from django.core.management.base import BaseCommand
from api.marketing.models import WelcomeMessage


class Command(BaseCommand):
    help = "Seed the database with 30 default welcome messages"

    def handle(self, *args, **options):
        messages = [
            # English messages (10)
            ("Welcome! Ready to learn something amazing today?", "أهلاً! مستعد لتعلم شيء مذهل اليوم؟", "welcome", "all"),
            ("Hey! We missed you.", "مرحباً! اشتقنا إليك.", "comeback", "logged_in"),
            ("One lesson today is better than none.", "درس واحد اليوم خير من لا شيء.", "motivational", "logged_in"),
            ("You're getting closer to your goal!", "أنت تقترب من هدفك!", "achievement", "logged_in"),
            ("Need help? Masar is here for you.", "تحتاج مساعدة؟ مسار هنا من أجلك.", "welcome", "all"),
            ("Small steps lead to big achievements.", "الخطوات الصغيرة تؤدي لإنجازات كبيرة.", "motivational", "logged_in"),
            ("Your learning journey matters to us.", "رحلة تعلمك مهمة بالنسبة لنا.", "welcome", "logged_in"),
            ("Ready to unlock your potential?", "مستعد لفتح إمكانياتك الكاملة؟", "motivational", "new_users"),
            ("Every expert was once a beginner.", "كل خبير كان مبتدئاً يوماً ما.", "motivational", "all"),
            ("Keep pushing forward!", "استمر في التقدم!", "motivational", "logged_in"),
            # Funny messages (10)
            ("Coffee + Learning = Perfect combo! ☕", "القهوة + التعلم = مزيج مثالي! ☕", "funny", "all"),
            ("Your brain called, it wants to learn!", "دماغك يتصل، يريد أن يتعلم!", "funny", "all"),
            ("Warning: Learning may cause success!", "تحذير: التعلم قد يسبب النجاح!", "funny", "all"),
            ("Plot twist: You're getting smarter!", "تطور مفاجئ: أنت تصبح أذكى!", "funny", "logged_in"),
            ("Breaking news: You're awesome!", "خبر عاجل: أنت رائع!", "funny", "all"),
            ("Pro tip: Keep learning!", "نصيحة محترف: استمر في التعلم!", "funny", "logged_in"),
            ("Learning mode: ACTIVATED 🚀", "وضع التعلم: مفعّل 🚀", "funny", "new_users"),
            ("Your future self says: Thanks!", "نسختك المستقبلية تقول: شكراً!", "funny", "logged_in"),
            ("Fun fact: Learning never gets old!", "حقيقة ممتعة: التعلم لا يشيخ أبداً!", "funny", "all"),
            ("Spoiler: You're going to rock this!", "حرق أحداث: ستبدع في هذا!", "funny", "all"),
            # Reminder/Daily messages (10)
            ("Don't forget your daily goal!", "لا تنسَ هدفك اليومي!", "daily", "logged_in"),
            ("A quick lesson fits any schedule.", "درس سريع يناسب أي جدول.", "reminder", "logged_in"),
            ("5 minutes of learning = progress!", "5 دقائق من التعلم = تقدم!", "daily", "logged_in"),
            ("Your streak is waiting for you!", "سلسلة انتصاراتك بانتظارك!", "reminder", "logged_in"),
            ("Weekend vibes + Learning = 🌟", "أجواء نهاية الأسبوع + التعلم = 🌟", "weekend", "logged_in"),
            ("Make today count!", "اجعل اليوم مميزاً!", "daily", "logged_in"),
            ("Time for a quick knowledge boost?", "حان وقت جرعة معرفة سريعة؟", "reminder", "logged_in"),
            ("Your goals are within reach!", "أهدافك في متناول يدك!", "motivational", "logged_in"),
            ("Come back! We have new content.", "عد! لدينا محتوى جديد.", "comeback", "logged_in"),
            ("It's been a while, welcome back!", "مر وقت طويل، مرحباً بعودتك!", "inactive", "logged_in"),
        ]

        created_count = 0
        for msg, msg_ar, category, audience in messages:
            obj, created = WelcomeMessage.objects.get_or_create(
                message=msg,
                defaults={
                    "message_ar": msg_ar,
                    "category": category,
                    "audience_filter": audience,
                    "is_enabled": True,
                    "display_frequency": 24,
                },
            )
            if created:
                created_count += 1

        self.stdout.write(
            self.style.SUCCESS(f"Successfully seeded {created_count} welcome messages")
        )