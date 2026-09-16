"""
Seed a small, high-quality set of bilingual practice problems so the Practice
feature is immediately usable after deploy. Idempotent (keyed by title) and
reversible. Admins can add/edit/deactivate problems freely afterwards.
"""

from django.db import migrations


SEED_PROBLEMS = [
    {
        "title": "FizzBuzz",
        "title_ar": "فيز باز",
        "problem_type": "coding",
        "difficulty": "beginner",
        "language": "python",
        "prompt": (
            "Write a program that prints the numbers from 1 to 20. For multiples of "
            "3 print 'Fizz' instead of the number, for multiples of 5 print 'Buzz', "
            "and for multiples of both 3 and 5 print 'FizzBuzz'."
        ),
        "prompt_ar": (
            "اكتب برنامجاً يطبع الأرقام من 1 إلى 20. لمضاعفات 3 اطبع 'Fizz' بدلاً من "
            "الرقم، ولمضاعفات 5 اطبع 'Buzz'، ولمضاعفات 3 و5 معاً اطبع 'FizzBuzz'."
        ),
        "starter_code": "for i in range(1, 21):\n    # your code here\n    pass\n",
        "expected_output": "1\n2\nFizz\n4\nBuzz\nFizz\n7\n8\nFizz\nBuzz\n11\nFizz\n13\n14\nFizzBuzz\n16\n17\nFizz\n19\nBuzz",
        "evaluation_guidance": (
            "A strong answer correctly handles the 3, 5, and 15 cases in the right "
            "order and prints exactly the expected sequence."
        ),
        "tags": ["loops", "conditionals", "fundamentals"],
        "xp_reward": 15,
    },
    {
        "title": "Reverse a String",
        "title_ar": "عكس سلسلة نصية",
        "problem_type": "coding",
        "difficulty": "beginner",
        "language": "python",
        "prompt": (
            "Write a function reverse_string(s) that returns the string s reversed, "
            "without using the built-in reversed() function. Then print the result "
            "for the input 'practice'."
        ),
        "prompt_ar": (
            "اكتب دالة reverse_string(s) تُعيد السلسلة s معكوسة دون استخدام دالة "
            "reversed() المدمجة. ثم اطبع النتيجة للمدخل 'practice'."
        ),
        "starter_code": "def reverse_string(s):\n    # your code here\n    pass\n\nprint(reverse_string('practice'))\n",
        "expected_output": "ecitcarp",
        "evaluation_guidance": "Look for a correct manual reversal (loop or slicing) and correct output.",
        "tags": ["strings", "functions", "fundamentals"],
        "xp_reward": 15,
    },
    {
        "title": "Explain Big-O Notation",
        "title_ar": "اشرح تدوين Big-O",
        "problem_type": "written",
        "difficulty": "intermediate",
        "language": "",
        "prompt": (
            "In your own words, explain what Big-O notation describes and why it is "
            "useful. Give one example of an O(n) operation and one example of an "
            "O(1) operation."
        ),
        "prompt_ar": (
            "بأسلوبك الخاص، اشرح ما الذي يصفه تدوين Big-O ولماذا هو مفيد. أعطِ مثالاً "
            "واحداً لعملية O(n) ومثالاً واحداً لعملية O(1)."
        ),
        "evaluation_guidance": (
            "A strong answer explains that Big-O describes how runtime/space grows "
            "with input size (worst case), why it helps compare algorithms, and "
            "gives correct O(n) and O(1) examples."
        ),
        "tags": ["algorithms", "complexity", "concepts"],
        "xp_reward": 20,
    },
    {
        "title": "Design a URL Shortener",
        "title_ar": "صمّم خدمة اختصار الروابط",
        "problem_type": "conceptual",
        "difficulty": "advanced",
        "language": "",
        "prompt": (
            "Outline how you would design a URL shortening service (like bit.ly). "
            "Address: how you generate short codes, how you store the mapping, and "
            "how you handle redirects at scale."
        ),
        "prompt_ar": (
            "اشرح كيف تصمّم خدمة لاختصار الروابط (مثل bit.ly). تناول: كيفية توليد "
            "الرموز القصيرة، وكيفية تخزين الربط، وكيفية التعامل مع إعادة التوجيه على "
            "نطاق واسع."
        ),
        "evaluation_guidance": (
            "Look for: a sound short-code strategy (hashing/base62/counter), a "
            "key-value store for the mapping, redirect handling, and awareness of "
            "scale concerns (caching, collisions, read-heavy load)."
        ),
        "tags": ["system-design", "architecture", "scalability"],
        "xp_reward": 30,
    },
    {
        "title": "Sum of a List",
        "title_ar": "مجموع قائمة",
        "problem_type": "coding",
        "difficulty": "beginner",
        "language": "python",
        "prompt": (
            "Write a program that computes and prints the sum of the numbers in the "
            "list [4, 8, 15, 16, 23, 42] without using the built-in sum() function."
        ),
        "prompt_ar": (
            "اكتب برنامجاً يحسب ويطبع مجموع الأرقام في القائمة "
            "[4, 8, 15, 16, 23, 42] دون استخدام دالة sum() المدمجة."
        ),
        "starter_code": "numbers = [4, 8, 15, 16, 23, 42]\ntotal = 0\n# your code here\nprint(total)\n",
        "expected_output": "108",
        "evaluation_guidance": "Correct accumulation over the list and correct printed total (108).",
        "tags": ["loops", "lists", "fundamentals"],
        "xp_reward": 12,
    },
]


def seed(apps, schema_editor):
    PracticeProblem = apps.get_model("practice", "PracticeProblem")
    for data in SEED_PROBLEMS:
        PracticeProblem.objects.update_or_create(
            title=data["title"],
            defaults={**data, "is_active": True},
        )


def unseed(apps, schema_editor):
    PracticeProblem = apps.get_model("practice", "PracticeProblem")
    titles = [d["title"] for d in SEED_PROBLEMS]
    PracticeProblem.objects.filter(title__in=titles).delete()


class Migration(migrations.Migration):

    dependencies = [
        ("practice", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(seed, unseed),
    ]
