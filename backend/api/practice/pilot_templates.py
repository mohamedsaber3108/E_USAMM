"""P14 T11: pilot practice templates (original content, English and Arabic).

Six ``mcq_param`` and six ``numeric_calc`` templates for two courses:
JavaScript Essentials (slug ``javascript-essentials``) and Digital Marketing
Mastery (slug ``digital-marketing-mastery``; ROAS, CAC, LTV).

Every template here must pass services.practice_validator. The seed command
saves them as draft only. The owner reviews them and publishes in the admin.

Authoring rules: slots look like ``{name}``; no other curly braces in any text.
MCQ options are language neutral (symbols, code, short words) because one option
list serves both languages.
"""

JS = "javascript-essentials"
MK = "digital-marketing-mastery"


def _int(name, lo, hi):
    return {"name": name, "kind": "int", "min": lo, "max": hi}


def _mcq(code, course, title, title_ar, stem, stem_ar, schema, correct, distractors, hints, solution, solution_ar):
    return {
        "code": code, "course_slug": course, "family": "mcq_param", "title": title, "title_ar": title_ar,
        "stem": stem, "stem_ar": stem_ar, "param_schema": schema,
        "answer_spec": {"correct": correct, "distractors": distractors},
        "hints": hints, "worked_solution": solution, "worked_solution_ar": solution_ar,
        "bloom": "apply", "estimated_seconds": 45,
    }


def _num(code, course, title, title_ar, stem, stem_ar, schema, spec, hints, solution, solution_ar, seconds=90):
    return {
        "code": code, "course_slug": course, "family": "numeric_calc", "title": title, "title_ar": title_ar,
        "stem": stem, "stem_ar": stem_ar, "param_schema": schema, "answer_spec": spec,
        "hints": hints, "worked_solution": solution, "worked_solution_ar": solution_ar,
        "bloom": "apply", "estimated_seconds": seconds,
    }


PILOT_TEMPLATES = [
    # ---------------------------------------------------------------- JavaScript, mcq_param
    _mcq(
        "pilot-js-mcq-array-index", JS,
        "Read an array item by index", "قراءة عنصر من المصفوفة بالفهرس",
        "const items = [{a}, {b}, {c}]. Which expression returns the second value, {b}?",
        "const items = [{a}, {b}, {c}]. أي تعبير يرجع القيمة الثانية، وهي {b}؟",
        [_int("a", 10, 99), _int("b", 10, 99), _int("c", 10, 99)],
        "items[1]", ["items[0]", "items[2]", "items[{b}]"],
        ["Array positions start at 0, not 1.", "The second value sits at position 1."],
        "Positions count from 0. The first value is items[0], so the second value is items[1].",
        "تبدأ مواضع المصفوفة من 0. القيمة الأولى هي items[0]، إذن القيمة الثانية هي items[1].",
    ),
    _mcq(
        "pilot-js-mcq-typeof-number", JS,
        "typeof on a number", "typeof على رقم",
        "What does typeof {a} return?",
        "ماذا يرجع typeof {a}؟",
        [_int("a", 1, 999)],
        "number", ["string", "undefined", "object"],
        ["{a} is written without quotes.", "JavaScript has one type for whole and decimal numbers."],
        "{a} has no quotes, so it is a number value. typeof returns the text number.",
        "{a} مكتوب بدون علامات اقتباس، فهو قيمة رقمية. تعيد typeof النص number.",
    ),
    _mcq(
        "pilot-js-mcq-strict-equals", JS,
        "Strict equality: number and text", "المساواة الصارمة: رقم ونص",
        "What does {a} === '{a}' evaluate to?",
        "ماذا ينتج التعبير {a} === '{a}'؟",
        [_int("a", 1, 999)],
        "false", ["true", "undefined", "TypeError"],
        ["=== compares the type as well as the value.", "One side is a number. The other side is text."],
        "=== does not convert types. A number and a text value are different types, so the result is false.",
        "العامل === لا يحول الأنواع. الرقم والنص نوعان مختلفان، لذلك النتيجة false.",
    ),
    # ---------------------------------------------------------------- JavaScript, numeric_calc
    _num(
        "pilot-js-num-loop-sum", JS,
        "Sum made by a loop", "مجموع تنتجه حلقة",
        "let total = 0; for (let i = 1; i <= {n}; i++) total += i; What is the value of total after the loop?",
        "let total = 0; for (let i = 1; i <= {n}; i++) total += i; ما قيمة total بعد انتهاء الحلقة؟",
        [_int("n", 5, 60)],
        {"expression": "n*(n+1)/2", "tolerance": {"abs": 0}},
        ["The loop adds 1, then 2, then 3, up to {n}.", "Sum of 1 to n equals n * (n + 1) / 2."],
        "The loop adds every whole number from 1 to {n}. The sum of 1 to n is n * (n + 1) / 2.",
        "تجمع الحلقة كل عدد صحيح من 1 إلى {n}. مجموع الأعداد من 1 إلى n يساوي n * (n + 1) / 2.",
    ),
    _num(
        "pilot-js-num-reduce-double", JS,
        "reduce with a doubling step", "reduce بخطوة مضاعفة",
        "What does [{a}, {b}, {c}].reduce((s, x) => s + x * 2, 0) return?",
        "ماذا يرجع [{a}, {b}, {c}].reduce((s, x) => s + x * 2, 0)؟",
        [_int("a", 1, 30), _int("b", 1, 30), _int("c", 1, 30)],
        {"expression": "(a+b+c)*2", "tolerance": {"abs": 0}},
        ["s starts at 0 and grows by x * 2 for each item.", "Double each item, then add."],
        "Each step adds twice the item to s. The result is 2 * ({a} + {b} + {c}).",
        "كل خطوة تضيف ضعف العنصر إلى s. النتيجة هي 2 * ({a} + {b} + {c}).",
    ),
    _num(
        "pilot-js-num-remainder", JS,
        "The remainder operator", "معامل الباقي",
        "What does {a} % {b} evaluate to in JavaScript?",
        "ما ناتج {a} % {b} في JavaScript؟",
        [_int("a", 20, 200), _int("b", 3, 19)],
        {"expression": "a % b", "tolerance": {"abs": 0}},
        ["% gives what is left after whole divisions.", "How many times does {b} fit into {a}? What remains?"],
        "Divide {a} by {b} with whole numbers. The remainder is the answer.",
        "اقسم {a} على {b} بأعداد صحيحة. الباقي هو الجواب.",
        seconds=60,
    ),
    # ---------------------------------------------------------------- Marketing, mcq_param
    _mcq(
        "pilot-mk-mcq-roas-vs-one", MK,
        "Is ROAS above or below 1?", "هل عائد الإنفاق الإعلاني أعلى من 1 أم أقل؟",
        "An ad campaign spent {s} EGP and brought {r} EGP in revenue. Revenue is larger than spend. Is ROAS above or below 1?",
        "أنفقت حملة إعلانية {s} جنيهًا وحققت إيرادًا قدره {r} جنيهًا. الإيراد أكبر من الإنفاق. هل ROAS أعلى من 1 أم أقل؟",
        {"params": [_int("s", 1000, 9000), _int("r", 1000, 9000)], "constraints": ["r > s"]},
        "Above 1", ["Below 1", "Exactly 1", "Cannot tell"],
        ["ROAS is revenue divided by ad spend.", "A larger top number gives a result over 1."],
        "ROAS = revenue / spend. {r} / {s} is more than 1 because revenue is larger than spend.",
        "ROAS = الإيراد / الإنفاق. الناتج {r} / {s} أكبر من 1 لأن الإيراد أكبر من الإنفاق.",
    ),
    _mcq(
        "pilot-mk-mcq-cac-formula", MK,
        "Pick the CAC formula", "اختر معادلة تكلفة اكتساب العميل",
        "A shop spent {s} EGP on ads and sales (S) and won {n} new customers (N) this month. Which formula gives CAC?",
        "أنفق متجر {s} جنيهًا على الإعلانات والمبيعات (S) واكتسب {n} عميلًا جديدًا (N) هذا الشهر. أي معادلة تعطي CAC؟",
        [_int("s", 10000, 90000), _int("n", 20, 400)],
        "S ÷ N", ["N ÷ S", "S × N", "S − N"],
        ["CAC means cost to win one customer.", "Total cost goes on top, customers at the bottom."],
        "CAC = total acquisition spend / new customers = S ÷ N.",
        "CAC = إجمالي إنفاق الاكتساب / العملاء الجدد = S ÷ N.",
    ),
    _mcq(
        "pilot-mk-mcq-ltv-lifetime", MK,
        "Customer lifetime from churn", "عمر العميل من معدل الانصراف",
        "A service has {n} customers. Each month {c} percent of them leave (C = {c}). Which formula gives the average customer lifetime in months?",
        "لدى خدمة {n} عميلًا. يغادر منهم {c} بالمئة كل شهر (C = {c}). أي معادلة تعطي متوسط عمر العميل بالأشهر؟",
        [_int("n", 200, 9999), _int("c", 2, 25)],
        "100 ÷ C", ["C ÷ 100", "100 × C", "100 − C"],
        ["Lifetime is how many months pass before a customer leaves.", "A lower churn means a longer life."],
        "Average lifetime in months = 100 / churn percent. With C = {c} it is 100 ÷ {c}.",
        "متوسط العمر بالأشهر = 100 / نسبة الانصراف. مع C = {c} يصبح 100 ÷ {c}.",
    ),
    # ---------------------------------------------------------------- Marketing, numeric_calc
    _num(
        "pilot-mk-num-roas", MK,
        "Calculate ROAS", "احسب عائد الإنفاق الإعلاني",
        "You spent {s} EGP on ads and earned {r} EGP in revenue from them. What is the ROAS? Give the ratio with 2 decimals.",
        "أنفقت {s} جنيهًا على الإعلانات وحققت منها إيرادًا قدره {r} جنيهًا. كم يبلغ ROAS؟ اكتب النسبة بخانتين عشريتين.",
        [_int("s", 1000, 9000), _int("r", 2000, 30000)],
        {"expression": "round(r/s, 2)", "tolerance": {"abs": 0.01}},
        ["ROAS = revenue / ad spend.", "Divide {r} by {s}."],
        "ROAS = {r} / {s}. Round to 2 decimals.",
        "ROAS = {r} / {s}. قرّب الناتج إلى خانتين عشريتين.",
    ),
    _num(
        "pilot-mk-num-cac", MK,
        "Calculate CAC", "احسب تكلفة اكتساب العميل",
        "A shop spent {s} EGP on ads and sales this month and won {n} new customers. What is the CAC in EGP? Use 2 decimals.",
        "أنفق متجر {s} جنيهًا على الإعلانات والمبيعات هذا الشهر واكتسب {n} عميلًا جديدًا. كم تبلغ CAC بالجنيه؟ استخدم خانتين عشريتين.",
        [_int("s", 10000, 90000), _int("n", 20, 400)],
        {"expression": "round(s/n, 2)", "tolerance": {"abs": 0.01}, "unit": "EGP"},
        ["CAC = total spend / new customers.", "Divide {s} by {n}."],
        "CAC = {s} / {n}. The answer is in EGP per new customer.",
        "CAC = {s} / {n}. الناتج بالجنيه لكل عميل جديد.",
    ),
    _num(
        "pilot-mk-num-ltv", MK,
        "Calculate simple LTV", "احسب القيمة العمرية للعميل (LTV) المبسطة",
        "Average revenue per customer is {p} EGP per month. Gross margin is {g} percent. Monthly churn is {c} percent. What is the simple LTV in EGP? LTV = (p x margin) / churn.",
        "متوسط الإيراد لكل عميل {p} جنيهًا في الشهر. هامش الربح الإجمالي {g} بالمئة. الانصراف الشهري {c} بالمئة. كم تبلغ LTV المبسطة بالجنيه؟ LTV = (p x الهامش) / الانصراف.",
        [_int("p", 50, 500), {"name": "g", "kind": "choice", "values": [40, 50, 60, 70, 80]}, _int("c", 2, 10)],
        {"expression": "round(p*g/c, 2)", "tolerance": {"abs": 0.5}, "unit": "EGP"},
        ["Margin and churn are both percents, so the 100s cancel.", "LTV = p x g / c."],
        "LTV = {p} x {g} / {c}. The two percent signs cancel. The answer is in EGP.",
        "LTV = {p} x {g} / {c}. تلغي علامتا النسبة المئوية بعضهما. الناتج بالجنيه.",
        seconds=120,
    ),
]
