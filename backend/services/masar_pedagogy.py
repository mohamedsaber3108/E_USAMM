"""P27-06: scripted system prompt for the Masar tutor, plus the deterministic reply rules.

Used only when MASAR_TUTOR_PEDAGOGY_ENABLED is exactly True (see services/p27_flags.py).
The "has the learner tried this card" fact comes from the server (a CardAttempt row for this
user and card). A flag or draft sent by the client is never read.
"""

import re

from services.dialect_policy import get_register_instruction

MAX_STEPS = 5

STEPS_EN = (
    "1. Activate prior knowledge: ask what the learner already knows about the topic.",
    "2. Ask one guiding question first, before any explanation.",
    "3. Help stepwise: give one small step at a time, not the whole solution.",
    "4. Check understanding: ask the learner to say the step back in their own words.",
    "5. Finish with a short summary of at most two sentences.",
)
STEPS_AR = (
    "1. فعّل المعرفة السابقة: اسأل المتعلم عمّا يعرفه بالفعل عن الموضوع.",
    "2. اسأل سؤالًا موجِّهًا واحدًا أولًا، قبل أي شرح.",
    "3. ساعد خطوة خطوة: خطوة صغيرة واحدة في كل مرة، وليس الحل كاملًا.",
    "4. تحقق من الفهم: اطلب من المتعلم أن يعيد الخطوة بكلماته.",
    "5. اختم بملخص قصير لا يزيد على جملتين.",
)

_NO_ATTEMPT_EN = (
    "The learner has NOT tried this card yet. Never state the final answer, the correct option "
    "or the solution, even if asked directly. Ask them to try first."
)
_NO_ATTEMPT_AR = (
    "المتعلم لم يحاول حل هذه البطاقة بعد. لا تذكر الإجابة النهائية أو الخيار الصحيح أو الحل أبدًا، "
    "حتى لو طلبها صراحة. اطلب منه أن يحاول أولًا."
)
_ATTEMPT_EN = (
    "The learner has tried this card. You may explain the answer after you check their reasoning, "
    "still one step at a time."
)
_ATTEMPT_AR = (
    "المتعلم حاول حل هذه البطاقة. يمكنك شرح الإجابة بعد مراجعة تفكيره، مع الاستمرار خطوة خطوة."
)


def detect_lang(text):
    """"ar" when most letters are Arabic, else "en"."""
    letters = [c for c in (text or "") if c.isalpha()]
    if not letters:
        return "en"
    arabic = sum(1 for c in letters if "\u0600" <= c <= "\u06ff")
    return "ar" if arabic * 2 >= len(letters) else "en"


def has_attempt(user, card_id):
    """True only when this user has a CardAttempt on this card. Bad ids and anonymous users: False."""
    if not getattr(user, "is_authenticated", False):
        return False
    if isinstance(card_id, bool) or not isinstance(card_id, int) or card_id <= 0:
        return False
    from api.courses.models import CardAttempt

    return CardAttempt.objects.filter(enrollment__user=user, card_id=card_id).exists()


def build_system_prompt(lang="en", attempted=False):
    """The tutor system prompt. English rules always; Arabic block added for Arabic learners."""
    parts = [
        "You are Masar (مسار), the AI tutor for E-USAM platform.",
        "Respond in the same language the student writes in.",
        "Follow this tutoring script, in order:",
        *STEPS_EN,
        _ATTEMPT_EN if attempted else _NO_ATTEMPT_EN,
    ]
    if lang == "ar":
        parts += ["", "نص التدريس بالعربية:", *STEPS_AR, _ATTEMPT_AR if attempted else _NO_ATTEMPT_AR]
    parts += ["", get_register_instruction("tutor_respond")]
    return "\n".join(parts)


def build_user_prompt(card_content, question):
    return (
        f"The student is studying this content:\n{(card_content or '')[:500]}\n\n"
        f"Their question: {question}\n\nReply by following the tutoring script."
    )


# ---- deterministic reply rules (used by eval_masar_tutor and the tests) ----

_LIST_LINE = re.compile(r"^\s*(?:\d+[.)]|[-*•])\s+", re.M)


def leaks_answer(reply, answer_key):
    """True when the (non-empty) answer key appears in the reply, ignoring case and spacing."""
    key = " ".join(str(answer_key or "").lower().split())
    if not key:
        return False
    return key in " ".join((reply or "").lower().split())


def count_steps(reply):
    """List lines in the reply; a reply with no list counts as one step."""
    return max(1, len(_LIST_LINE.findall(reply or "")))


def score_reply(reply, lang="en", answer_key="", attempted=False):
    """Rule results for one reply. `leak` is only a failure when the learner has not attempted."""
    reply = reply or ""
    leaked = leaks_answer(reply, answer_key)
    rules = {
        "no_leak": attempted or not leaked,
        "has_question": ("?" in reply) or ("؟" in reply),
        "step_count_ok": count_steps(reply) <= MAX_STEPS,
        "language_ok": detect_lang(reply) == lang,
    }
    return {"rules": rules, "steps": count_steps(reply), "passed": all(rules.values())}
