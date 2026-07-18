"""Add Arabic translations to JavaScript Essentials course cards."""

from django.core.management.base import BaseCommand
from api.courses.models import Card

TRANSLATIONS = {
    "k1": {
        "content_ar": "JavaScript هي اللغة الوحيدة التي تفهمها المتصفحات بشكل أصلي. HTML تبني الهيكل، CSS تضيف الأنماط، و JavaScript تجعل الصفحة حية — تستجيب للنقرات، تجلب البيانات، وتحرّك العناصر.",
        "details_ar": {
            "explanation": "JavaScript تعمل في بيئتين:\n\n🌐 المتصفح:\n→ التعامل مع DOM (عناصر الصفحة)\n→ الأحداث (نقرات، تمرير، كتابة)\n→ Fetch API لجلب البيانات\n→ التخزين المحلي (localStorage)\n\n🖥️ Node.js:\n→ نظام الملفات\n→ خوادم HTTP\n→ قواعد البيانات\n\n📋 خصائص JavaScript:\n• ديناميكية الأنواع: لا تحتاج تعريف الأنواع\n• أحادية الخيط: شيء واحد في كل مرة، لكن غير متزامنة عبر Event Loop\n• مُفسَّرة: تعمل سطراً بسطر، بدون خطوة ترجمة\n• مبنية على النماذج الأولية: الكائنات ترث من كائنات أخرى\n\n📅 الإصدارات: ES6 (2015) حدّثت اللغة بالكامل — async/await، الدوال السهمية، التفكيك، الوحدات — كلها ES6+.",
            "example": "كل نقرة زر، إرسال نموذج، نافذة منبثقة، تمرير لا نهائي، وتحديث فوري على أي موقع تستخدمه هو JavaScript. هذه اللغة لا مفر منها في تطوير الويب.",
            "whyItMatters": "JavaScript هي أكثر لغة برمجة استخداماً في العالم لمدة 11 سنة متتالية (استطلاع Stack Overflow). هي نقطة الدخول لتطوير الويب، React، Node.js، TypeScript، والمزيد.",
        },
    },
    "k2": {
        "content_ar": "الدوال هي اللبنات الأساسية لجافاسكريبت. فهم النطاق — حيث تعيش المتغيرات — والإغلاقات — الوظائف التي تتذكر بيئة ولادتها — يفتحان أنماط JS المتقدمة.",
        "details_ar": {
            "explanation": "📌 إعلان الوظيفة:\nfunction greet(name) { return `Hello, ${name}!` }\n\n📌 وظيفة السهم (ES6):\nconst greet = (name) => `Hello, ${name}`\n\n📌 النطاق:\n• عالمي: يمكن الوصول إليه في كل مكان\n• وظيفة: يمكن الوصول إليه فقط داخل الوظيفة\n• كتلة (let/const): يمكن الوصول إليه فقط داخل الكتلة {}\n\n📌 الإغلاق: وظيفة تحتفظ بالوصول إلى متغيرات وظيفتها الخارجية حتى بعد انتهاء الوظيفة الخارجية.\n\nfunction counter() {\n  let count = 0\n  return () => ++count  // وظيفة السهم تغلق على count\n}\nconst increment = counter()\nincrement()  // 1\nincrement()  // 2\nincrement()  // 3",
            "example": "الإغلاقات تُشغّل: أنماط الوحدات، وظائف المصنع، التخزين المؤقت (memoization)، خطافات React (useState هو إغلاق)، ومعالجات الأحداث.",
            "whyItMatters": "فهم الإغلاقات يفصل المبتدئين عن المطورين المتوسطين. كل نمط متقدم — من خطافات React إلى الكود غير المتزامن — يعتمد عليها.",
        },
    },
    "k3": {
        "content_ar": "DOM (نموذج كائن المستند) هو واجهة JavaScript للتعامل مع HTML. تعامل معه لتغيير ما يراه المستخدمون والاستجابة لأفعالهم.",
        "details_ar": {
            "explanation": "📌 اختيار العناصر:\ndocument.getElementById('id')\ndocument.querySelector('.class')  // يعيد أول تطابق\ndocument.querySelectorAll('p')    // يعيد الكل\n\n📌 تعديل العناصر:\nelement.textContent = 'نص جديد'\nelement.innerHTML = '<strong>عريض</strong>'\nelement.style.color = 'red'\nelement.classList.add('active')\n\n📌 إنشاء العناصر:\nconst div = document.createElement('div')\ndiv.textContent = 'عنصر جديد'\ndocument.body.appendChild(div)\n\n📌 معالجة الأحداث:\nbutton.addEventListener('click', (e) => {\n  e.preventDefault()\n  console.log('تم النقر!')\n})",
            "example": "قائمة المهام:\n1. إدخال + زر في HTML\n2. addEventListener('click') على الزر\n3. قراءة input.value\n4. createElement('li') بهذا النص\n5. appendChild إلى ul\n6. مسح الإدخال\n\nهذا هو جوهر 90% من الميزات التفاعلية على الويب.",
            "whyItMatters": "التعامل مع DOM هو ما يجعل الموقع يبدو كتطبيق. بدونه، كل إجراء يتطلب إعادة تحميل كاملة للصفحة.",
        },
    },
    "a1": {
        "content_ar": "ابنِ قائمة مهام تفاعلية باستخدام HTML/CSS/JavaScript فقط. الميزات المطلوبة: إضافة مهمة بالكتابة والضغط على Enter، عرض المهام في قائمة، النقر على مهمة لوضع علامة إتمام (خط في المنتصف)، زر حذف لكل مهمة.",
        "details_ar": {
            "timeLimit": "30 دقيقة",
            "expectedOutput": "ملف HTML يعمل (بدون أُطر عمل). إضافة/إتمام/حذف كلها تعمل. استخدام واحد على الأقل من addEventListener و createElement و classList.",
            "instructorTip": "ابدأ بالـ HTML: إدخال + زر + قائمة ul فارغة. ثم JS: استمع لنقر الزر، اقرأ input.value، أنشئ li، أضفها لـ ul، امسح الإدخال.\nللخط في المنتصف: بدّل class باسم 'completed' مع classList.toggle('completed') عند النقر.",
        },
    },
    "q1": {
        "content_ar": "ماذا سيُخرج هذا الكود؟\nlet x = 'global'\nfunction test() { let x = 'local'; console.log(x) }\ntest()\nconsole.log(x)",
        "details_ar": {
            "options": [
                "local, local",
                "global, global",
                "local, global",
                "local, undefined",
            ],
            "correctAnswer": 2,
            "explanation": "داخل test()، المتغير x يشير إلى المتغير المحلي 'local'. خارج الوظيفة، x يشير إلى المتغير العالمي 'global'. كلمة let محدودة النطاق بالكتلة/الوظيفة — الإعلان الداخلي لا يؤثر على الخارجي.",
        },
    },
    "k4": {
        "content_ar": "JavaScript أحادية الخيط لكنها غير حاجبة. Promises و async/await تتيح لك كتابة كود غير متزامن (جلب بيانات، مؤقتات) دون حجب الصفحة بالكامل.",
        "details_ar": {
            "explanation": "📌 المشكلة:\nfetch('/api/users') تستغرق 200 ميلي ثانية. لو انتظرت JS، ستتجمد الصفحة.\n\n📌 الحل:\nالعمليات غير المتزامنة تُرجع promise — عنصر نائب لقيمة مستقبلية.\n\n📌 Promise:\nfetch('/api/users')\n  .then(res => res.json())\n  .then(data => console.log(data))\n  .catch(err => console.error(err))\n\n📌 Async/await (صيغة أنظف):\nasync function getUsers() {\n  try {\n    const res = await fetch('/api/users')\n    const data = await res.json()\n    console.log(data)\n  } catch (err) {\n    console.error(err)\n  }\n}",
            "example": "جلب مستخدم GitHub:\nasync function getUser(username) {\n  const res = await fetch(`https://api.github.com/users/${username}`)\n  const user = await res.json()\n  document.getElementById('name').textContent = user.name\n}\ngetUser('torvalds')",
            "whyItMatters": "كل تطوير الويب الحديث غير متزامن: استدعاءات API، استعلامات قواعد البيانات، قراءة الملفات، المؤقتات. بدون async/await، كل هذا يتحول إلى جحيم callbacks.",
        },
    },
    "q2": {
        "content_ar": "ماذا تفعل كلمة 'await' داخل دالة async؟",
        "details_ar": {
            "options": [
                "توقف البرنامج بأكمله حتى يتم حل الوعد",
                "توقف فقط الدالة غير المتزامنة الحالية حتى يتم حل الوعد، مما يسمح لكود آخر بالعمل",
                "تحول الوعد إلى دالة استدعاء",
                "تجعل الدالة تعمل بشكل متزامن",
            ],
            "correctAnswer": 1,
            "explanation": "await توقف تنفيذ الدالة async فقط — وليس البرنامج بأكمله. باقي JavaScript يستمر في العمل. عندما يتم حل الوعد، تستأنف الدالة async. هذا ما يجعل JS غير حاجبة: العمليات غير المتزامنة تتنازل عن التحكم أثناء الانتظار.",
        },
    },
    "d1": {
        "content_ar": "JavaScript مشهورة بغرائبها — null == undefined يُرجع true، typeof null يُرجع 'object'، و NaN !== NaN. شارك أغرب سلوك JavaScript واجهته. كيف اكتشفت السبب؟",
        "details_ar": {
            "discussionGoal": "غرائب JavaScript هي طقس عبور. مشاركتها تربط المجتمع وتساعد المبتدئين على معرفة أن الارتباك أمر عالمي — وليس علامة على عدم الكفاءة.",
            "followUp": "ما هو مفهوم JavaScript الذي تفهمه بأقل درجة حالياً؟ صِفه بكلماتك الخاصة — بما في ذلك ما لا تفهمه. الآخرون سيشرحونه بطريقة مختلفة عن أي درس قرأته.",
        },
    },
    "a2": {
        "content_ar": "استخدم fetch() في JavaScript لاستدعاء واجهة JSONPlaceholder العامة (jsonplaceholder.typicode.com). اجلب قائمة المنشورات، اعرض أول 10 عناوين كقائمة في الصفحة. أضف حالة تحميل ومعالجة أخطاء.",
        "details_ar": {
            "timeLimit": "25 دقيقة",
            "expectedOutput": "صفحة HTML/JS تعمل.\nتجلب https://jsonplaceholder.typicode.com/posts.\nتعرض 'جاري التحميل...' أثناء الجلب.\nتعرض أول 10 عناوين منشورات كعناصر li.\nتعرض رسالة خطأ إذا فشل الجلب.",
            "instructorTip": "اعرض التحميل: element.textContent = 'جاري التحميل...'\nثم اجلب: const res = await fetch(url)\nثم اعرض: posts.slice(0, 10).forEach(p => { const li = document.createElement('li'); li.textContent = p.title; ul.appendChild(li) })",
        },
    },
    "p1": {
        "content_ar": "العب هذه البطاقة لتحدٍّ سريع في JS: متعلم آخر ينشر 5 مقتطفات كود. توقع ناتج كل واحدة بدون تشغيلها. احصل على نقطة واحدة لكل إجابة صحيحة.",
        "details_ar": {
            "usageRule": "متعلم آخر ينشر 5 مقتطفات JS (typeof، النطاق، الإغلاق، async، النموذج الأولي). أنت تنشر توقعك لناتج كل واحدة. شغّل المقتطفات للتحقق. النتيجة: 5/5 = حزام أسود JS. 3/5 = أساسيات قوية. 1/5 = أعد قراءة البطاقات.",
            "learningEffect": "التنبؤ بالناتج بدون تشغيل الكود يبني المحاكاة الذهنية — أهم مهارة لتصحيح الأخطاء. يدربك على قراءة الكود بالطريقة التي يقرأها محرك JS.",
        },
    },
}


class Command(BaseCommand):
    help = "Add Arabic translations to JavaScript Essentials course cards"

    def handle(self, *args, **options):
        cards = Card.objects.filter(course__slug="javascript-essentials")
        updated = 0
        for card in cards:
            if card.card_id in TRANSLATIONS:
                trans = TRANSLATIONS[card.card_id]
                card.content_ar = trans.get("content_ar", "")
                card.details_ar = trans.get("details_ar", {})
                card.save(update_fields=["content_ar", "details_ar"])
                updated += 1
                self.stdout.write(f"  ✓ {card.card_id}: {card.title}")

        self.stdout.write(
            self.style.SUCCESS(f"\nUpdated {updated} cards with Arabic translations")
        )
