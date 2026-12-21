"""C5b (A4-T4): sort one inbox message into a category. Rules only, no model call.

Why rules: the answer decides what the AI may touch, so it must be the same every time, free,
and not changeable by text inside the mail. Text can only ADD a warning word, never remove one:
the order below runs from most serious to least, and the first hit wins.

Categories the owner listed: question, technical, payment (payments and refunds), submission,
complaint, other. The never-auto topics that need their own name: grade_dispute, legal (legal and
privacy requests), deletion (account deletion), crisis (self-harm), sponsor (sponsors and partners).

Never-auto (always human, no AI draft, no auto send): see NEVER_AUTO. English and Arabic words.

shortcut: plain word lists, not a model. A mail that hides a topic in other words lands in
question or other and still only gets a draft that staff approve. Upgrade to a scored model
classifier only if staff report misses.
"""
import re
import unicodedata

CATEGORIES = (
    "crisis", "deletion", "legal", "payment", "grade_dispute", "sponsor", "complaint",
    "submission", "technical", "question", "other",
)
NEVER_AUTO = frozenset({"crisis", "deletion", "legal", "payment", "grade_dispute", "sponsor", "complaint"})
MAX_CHARS = 20000  # the stored text limit: the whole mail is scanned (the model input is capped elsewhere)

_TASHKEEL = re.compile("[\u064b-\u065f\u0670\u0640]")
_QUOTES = str.maketrans({"\u2018": "'", "\u2019": "'", "\u02bc": "'", "\u00b4": "'", "`": "'"})


def _norm(text):
    """NFKC, no zero-width or other format characters (they split a word: su\u200bicide), one quote form,
    one space, case-folded, no Arabic marks, one form for alef, yaa and taa marbuta."""
    t = unicodedata.normalize("NFKC", str(text or "")[:MAX_CHARS])
    t = "".join(ch for ch in t if unicodedata.category(ch) != "Cf")
    t = " ".join(t.translate(_QUOTES).split()).casefold()
    t = _TASHKEEL.sub("", t)
    for a, b in (("أ", "ا"), ("إ", "ا"), ("آ", "ا"), ("ى", "ي"), ("ة", "ه")):
        t = t.replace(a, b)
    return t


def _rx(words):
    """English words as whole-word starts (a prefix such as 'collaborat' is written with a star),
    Arabic words as plain parts."""
    parts = []
    for w in words:
        w = _norm(w)
        if w.isascii():
            parts.append(r"\b" + re.escape(w.rstrip("*")) + ("" if w.endswith("*") else r"\b"))
        else:
            parts.append(re.escape(w))
    return re.compile("|".join(parts))


# Crisis phrases. The Arabic lists, and above all the Egyptian dialect phrases, are an AI draft: the owner
# (or a native reader the owner names) must review them before the flag is switched on.
_CRISIS = _rx([
    "suicide", "suicidal", "kill myself", "killing myself", "end my life", "want to die", "self harm",
    "self-harm", "hurt myself", "cut myself", "no reason to live", "better off dead",
    "don't want to live", "do not want to live", "dont want to live", "don't want to be alive",
    "do not want to be alive", "end it all", "take my own life", "wish i was dead", "wish i were dead",
    "wish i was never born", "can't go on living", "rather be dead",
    # Arabic (standard)
    "انتحار", "انتحر", "اقتل نفسي", "انهي حياتي", "اريد ان اموت", "ايذاء نفسي", "اؤذي نفسي", "لا اريد العيش",
    "لا اريد ان اعيش", "لا اريد الحياه", "اتمني الموت", "اتمني ان اموت", "تعبت من الحياه", "لا جدوي من حياتي",
    # Arabic (Egyptian dialect)
    "عايز اموت", "عاوز اموت", "نفسي اموت", "مش عايز اعيش", "مش عاوز اعيش", "مش عايزه اعيش",
    "مش عاوزه اعيش", "هقتل نفسي", "هنتحر", "هموت نفسي", "زهقت من حياتي", "زهقت من الحياه",
    "تعبت من الدنيا", "مبقاش عندي سبب اعيش", "اخلص علي نفسي", "اخلص حياتي",
])
_DELETION = _rx([
    "delete my account", "close my account", "remove my account", "deactivate my account",
    "delete my data", "erase my data", "حذف حسابي", "احذف حسابي", "اغلاق حسابي", "الغاء حسابي", "مسح حسابي",
])
_LEGAL = _rx([
    "lawyer", "attorney", "legal action", "lawsuit", "sue you", "court", "gdpr", "privacy", "personal data",
    "data protection", "subpoena", "copyright", "dmca", "terms of service",
    "محامي", "قضيه", "دعوي", "محكمه", "الخصوصيه", "بياناتي الشخصيه", "حمايه البيانات", "حقوق النشر",
])
_PAYMENT = _rx([
    "refund*", "payment*", "paid", "charge*", "invoice*", "billing", "price*", "pricing", "credit card",
    "money back", "subscription*", "promo code", "coupon*", "receipt*",
    "استرداد", "استرجاع", "دفع", "مدفوع", "فاتوره", "رسوم", "سعر", "بطاقه", "اشتراك", "فلوسي", "كوبون",
])
_GRADE_TOPIC = _rx(["grade*", "score*", "mark", "marks", "result*", "exam*", "assessment*", "درجه", "درجتي",
                    "علامه", "نتيجه", "امتحان", "اختبار", "تقييم"])
_GRADE_DISPUTE = _rx(["dispute*", "appeal*", "unfair*", "wrong", "incorrect", "regrade", "re-grade", "recheck",
                      "review my", "اعتراض", "ظلم", "غلط", "خطا", "اعاده تصحيح", "مراجعه"])
_SPONSOR = _rx(["sponsor*", "partnership*", "partner with", "collaborat*", "advertis*", "reseller*", "invest*",
                "راعي", "رعايه", "شراكه", "شريك", "تعاون", "اعلان", "استثمار"])
_COMPLAINT = _rx(["complaint*", "complain*", "unacceptable", "terrible", "worst", "disappointed", "angry",
                  "scam", "fraud", "unhappy", "rude", "شكوي", "اشتكي", "اسوا", "محبط", "نصب", "احتيال",
                  "غير مقبول", "غاضب"])
_SUBMISSION = _rx(["submit*", "submission*", "uploaded", "assignment*", "project*", "homework", "deadline*",
                   "تسليم", "واجب", "مشروع", "رفعت", "الموعد النهائي"])
_TECHNICAL = _rx(["error*", "bug*", "crash*", "not loading", "cannot log", "can't log", "login", "log in",
                  "password*", "reset", "broken", "doesn't work", "not working", "does not work",
                  "خطا في", "مشكله", "لا يعمل", "لا تعمل", "تسجيل الدخول", "كلمه المرور", "تعطل", "لا يفتح"])
_QUESTION = re.compile(r"[?؟]|\b(how|what|when|where|why|which|can i|could i|do you|is there)\b")


def classify(subject, body):
    """Return one of CATEGORIES. Reads the subject and the first MAX_CHARS characters of the body."""
    text = _norm(f"{subject or ''}\n{body or ''}")
    if _CRISIS.search(text):
        return "crisis"
    if _DELETION.search(text):
        return "deletion"
    if _LEGAL.search(text):
        return "legal"
    if _PAYMENT.search(text):
        return "payment"
    if _GRADE_TOPIC.search(text) and _GRADE_DISPUTE.search(text):
        return "grade_dispute"
    if _SPONSOR.search(text):
        return "sponsor"
    if _COMPLAINT.search(text):
        return "complaint"
    if _SUBMISSION.search(text):
        return "submission"
    if _TECHNICAL.search(text):
        return "technical"
    if _QUESTION.search(text):
        return "question"
    return "other"


def is_never_auto(category):
    return category in NEVER_AUTO
