"""P27-13a: English and Arabic texts for the LiaScript import job (codes stay as they are).

Admins see error, status and warning texts in both languages. The codes are kept for code and tests.
shortcut: warnings from the parser are matched by their start; an unknown warning keeps its original text
and gets a generic Arabic prefix (no machine translation). Add a row here when a new warning is added.
"""

STATUS = {
    "queued": ("Queued", "في الانتظار"),
    "running": ("Running", "قيد التنفيذ"),
    "done": ("Done", "تم"),
    "failed": ("Failed", "فشل"),
}

ERRORS = {
    "flag_off": ("LiaScript import is switched off.", "استيراد LiaScript متوقف."),
    "no_attestation": ("Rights were not confirmed, so nothing was imported.",
                       "لم يتم تأكيد الحقوق، لذلك لم يتم استيراد شيء."),
    "rejected": ("The file was rejected. See the warnings.", "تم رفض الملف. راجع التحذيرات."),
    "no_usable_cards": ("The AI made no usable cards.", "لم ينتج الذكاء الاصطناعي بطاقات صالحة."),
    "no_category": ("No course category exists for the draft.", "لا توجد فئة دورات للمسودة."),
    "queue_unavailable": ("The job queue is not available.", "قائمة المهام غير متاحة."),
    "user_gone": ("The user who uploaded the file no longer exists.", "المستخدم الذي رفع الملف لم يعد موجودا."),
    "permission_lost": ("The uploader no longer has the import permission.",
                        "لم تعد لدى من رفع الملف صلاحية الاستيراد."),
    "ai_off": ("The AI is switched off.", "الذكاء الاصطناعي متوقف."),
    "budget_reached": ("The AI budget is used up.", "تم استهلاك ميزانية الذكاء الاصطناعي."),
    "bad_ai_output": ("The AI reply could not be read. Nothing was saved.",
                      "تعذرت قراءة رد الذكاء الاصطناعي. لم يتم حفظ شيء."),
}
GENERIC_ERROR = ("The import failed.", "فشل الاستيراد.")

DESC_AR_WARNING = "description_ar left empty: the file has no Arabic description"

WARNINGS = (
    ("description_ar left empty", "لم يتم ملء الوصف العربي: الملف لا يحتوي على وصف عربي"),
    ("only the first", "تم تحويل أول الدروس فقط (الحد الأقصى للدروس)"),
    ("rejected: ", "تم الرفض: "),
    ("no header comment", "لا يوجد تعليق رأس، اللغة غير معروفة"),
    ("no language in the header", "لا توجد لغة في الرأس، اللغة غير معروفة"),
    ("no title found", "لم يتم العثور على عنوان"),
    ("HTML tags removed", "تمت إزالة وسوم HTML"),
)
GENERIC_WARNING_AR = "تحذير (النص الأصلي بالإنجليزية): "


def status_text(status):
    en, ar = STATUS.get(status, (status, status))
    return {"en": en, "ar": ar}


def error_text(code):
    if not code:
        return {"en": "", "ar": ""}
    en, ar = ERRORS.get(code, GENERIC_ERROR)
    return {"en": en, "ar": ar}


def warning_text(text):
    for key, ar in WARNINGS:
        if key in text:
            tail = text[len(key):] if key.endswith(": ") and text.startswith(key) else ""
            return {"en": text, "ar": ar + tail}
    return {"en": text, "ar": GENERIC_WARNING_AR + text}
