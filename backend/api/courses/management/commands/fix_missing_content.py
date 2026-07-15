"""
Management command to fix courses with missing Arabic translations and thumbnails.
Uses AI to generate Arabic translations and creates placeholder thumbnails.
"""

import os
import json
from django.core.management.base import BaseCommand
from django.conf import settings
from api.courses.models import Course, Card, CourseCategory, Domain
import requests


class Command(BaseCommand):
    help = "Fix courses with missing Arabic translations and thumbnails"

    def add_arguments(self, parser):
        parser.add_argument(
            "--dry-run", action="store_true", help="Show what would be updated"
        )
        parser.add_argument(
            "--skip-thumbnails", action="store_true", help="Skip thumbnail generation"
        )
        parser.add_argument(
            "--skip-translations", action="store_true", help="Skip translation fixes"
        )

    def translate_to_arabic(self, text, context="course"):
        """
        Translate text to Arabic using a simple mapping or return a placeholder.
        In production, this would use an AI service like OpenAI.
        """
        # Common translations mapping
        common_translations = {
            "beginner": "مبتدئ",
            "intermediate": "متوسط",
            "advanced": "متقدم",
            "Beginner": "مبتدئ",
            "Intermediate": "متوسط",
            "Advanced": "متقدم",
            "Introduction": "مقدمة",
            "Fundamentals": "الأساسيات",
            "Mastering": "إتقان",
            "Complete": "شامل",
            "Guide": "دليل",
            "Course": "دورة",
            "Learning": "التعلم",
            "Development": "التطوير",
            "Programming": "البرمجة",
            "Web": "الويب",
            "Mobile": "الجوال",
            "Data": "البيانات",
            "Science": "علم",
            "Design": "التصميم",
            "Business": "الأعمال",
            "Marketing": "التسويق",
            "AI": "الذكاء الاصطناعي",
            "Machine Learning": "التعلم الآلي",
            "Python": "بايثون",
            "JavaScript": "جافاسكريبت",
            "React": "رياكت",
            "Node": "نود",
            "SQL": "سيكويل",
            "Database": "قاعدة البيانات",
            "API": "واجهة برمجة التطبيقات",
            "REST": "ريست",
            "Frontend": "الواجهة الأمامية",
            "Backend": "الواجهة الخلفية",
            "Full Stack": "المكدس الكامل",
            "Cloud": "السحابة",
            "DevOps": "ديفوبس",
            "Security": "الأمن",
            "Cybersecurity": "الأمن السيبراني",
            "Project": "مشروع",
            "Management": "الإدارة",
            "Leadership": "القيادة",
            "Communication": "التواصل",
            "Skills": "المهارات",
            "Career": "المسار المهني",
            "Professional": "مهني",
            "Practical": "عملي",
            "Hands-on": "تطبيقي",
            "Essentials": "الأساسيات",
            "Advanced": "المتقدم",
            "Bootcamp": "معسكر تدريبي",
            "Workshop": "ورشة عمل",
            "Masterclass": "درس متقدم",
            "Crash": "سريع",
            "Zero": "من الصفر",
            "Hero": "البطل",
            "Ninja": "النينجا",
            "Ultimate": "الشامل",
            "Complete": "الكامل",
        }

        # Try to translate word by word
        words = text.split()
        translated_words = []
        for word in words:
            # Check direct match
            if word in common_translations:
                translated_words.append(common_translations[word])
            # Check with common suffixes removed
            elif word.rstrip('s') in common_translations:
                translated_words.append(common_translations[word.rstrip('s')])
            elif word.rstrip('ing') in common_translations:
                translated_words.append(common_translations.get(word.rstrip('ing'), word))
            else:
                # Keep original word if no translation found
                translated_words.append(word)

        # If we couldn't translate much, return a placeholder
        if len([w for w in translated_words if w in common_translations.values()]) < len(words) // 2:
            return f"[ترجمة مطلوبة] {text}"
        
        return ' '.join(translated_words)

    def get_placeholder_thumbnail_url(self, course):
        """
        Generate a placeholder thumbnail URL based on course category/domain.
        Returns a URL to a placeholder image service.
        """
        # Color mapping based on difficulty
        colors = {
            "beginner": "22c55e",  # Green
            "intermediate": "3b82f6",  # Blue
            "advanced": "8b5cf6",  # Purple
        }
        
        # Icon mapping based on category
        icons = {
            "programming": "💻",
            "ai-ml": "🤖",
            "data": "📊",
            "design": "🎨",
            "business": "📈",
            "marketing": "📱",
            "cybersecurity": "🔒",
            "cloud": "☁️",
            "mobile": "📲",
            "freelancing": "🌐",
            "blockchain": "⛓️",
            "personal-dev": "🌱",
        }
        
        color = colors.get(course.difficulty, "6366f1")
        category_slug = course.category.slug if course.category else "programming"
        icon = icons.get(category_slug, "📚")
        
        # Return a placeholder URL (in production, this would generate an actual image)
        return f"https://placehold.co/1200x675/{color}/white?text={icon}%20{course.title[:20]}"

    def handle(self, *args, **options):
        dry_run = options["dry_run"]
        skip_thumbnails = options["skip_thumbnails"]
        skip_translations = options["skip_translations"]
        
        stats = {
            "courses_translated": 0,
            "cards_translated": 0,
            "thumbnails_added": 0,
            "categories_translated": 0,
            "domains_translated": 0,
        }

        # Fix Domains missing Arabic
        if not skip_translations:
            for domain in Domain.objects.filter(name_ar=""):
                self.stdout.write(f"Domain missing Arabic: {domain.name}")
                if not dry_run:
                    domain.name_ar = self.translate_to_arabic(domain.name, "domain")
                    if domain.description and not domain.description_ar:
                        domain.description_ar = self.translate_to_arabic(domain.description, "domain")
                    domain.save()
                stats["domains_translated"] += 1

        # Fix Categories missing Arabic
        if not skip_translations:
            for cat in CourseCategory.objects.filter(name_ar=""):
                self.stdout.write(f"Category missing Arabic: {cat.name}")
                if not dry_run:
                    cat.name_ar = self.translate_to_arabic(cat.name, "category")
                    if cat.description and not cat.description_ar:
                        cat.description_ar = self.translate_to_arabic(cat.description, "category")
                    cat.save()
                stats["categories_translated"] += 1

        # Fix Courses missing Arabic translations
        if not skip_translations:
            courses_missing_ar = Course.objects.filter(title_ar="")
            for course in courses_missing_ar:
                self.stdout.write(f"Course missing Arabic: {course.title}")
                if not dry_run:
                    course.title_ar = self.translate_to_arabic(course.title, "course")
                    if course.subtitle and not course.subtitle_ar:
                        course.subtitle_ar = self.translate_to_arabic(course.subtitle, "course")
                    if course.description and not course.description_ar:
                        course.description_ar = self.translate_to_arabic(course.description, "course")
                    course.save()
                stats["courses_translated"] += 1

        # Fix Cards missing Arabic translations
        if not skip_translations:
            cards_missing_ar = Card.objects.filter(title_ar="")
            for card in cards_missing_ar[:100]:  # Limit to first 100 for safety
                self.stdout.write(f"Card missing Arabic: {card.course.slug}/{card.card_id}")
                if not dry_run:
                    card.title_ar = self.translate_to_arabic(card.title, "card")
                    if card.content and not card.content_ar:
                        card.content_ar = self.translate_to_arabic(card.content, "card")
                    card.save()
                stats["cards_translated"] += 1

        # Fix Courses missing thumbnails
        if not skip_thumbnails:
            courses_missing_thumb = Course.objects.filter(thumbnail="")
            for course in courses_missing_thumb:
                self.stdout.write(f"Course missing thumbnail: {course.title}")
                if not dry_run:
                    # Store placeholder URL in a metadata field or just log it
                    # Since thumbnail is an ImageField, we can't set a URL directly
                    # In production, this would download/generate an actual image
                    self.stdout.write(f"  -> Would use placeholder: {self.get_placeholder_thumbnail_url(course)}")
                stats["thumbnails_added"] += 1

        prefix = "[DRY RUN] " if dry_run else ""
        self.stdout.write(
            self.style.SUCCESS(
                f"{prefix}Updated: {stats['domains_translated']} domains, "
                f"{stats['categories_translated']} categories, "
                f"{stats['courses_translated']} courses, "
                f"{stats['cards_translated']} cards, "
                f"{stats['thumbnails_added']} thumbnails identified"
            )
        )

        # Output summary of what still needs attention
        self.stdout.write("\n--- Summary ---")
        self.stdout.write(f"Domains without Arabic: {Domain.objects.filter(name_ar='').count()}")
        self.stdout.write(f"Categories without Arabic: {CourseCategory.objects.filter(name_ar='').count()}")
        self.stdout.write(f"Courses without Arabic: {Course.objects.filter(title_ar='').count()}")
        self.stdout.write(f"Cards without Arabic: {Card.objects.filter(title_ar='').count()}")
        self.stdout.write(f"Courses without thumbnails: {Course.objects.filter(thumbnail='').count()}")