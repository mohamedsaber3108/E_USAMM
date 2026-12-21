"""P28-14 Strategy Studio: the four framework studios the owner asked for.

Each studio is data: its fields, its rubric and its model task. Labels are EN and AR.
The prompts live here on the server. The learner never sees or sends a prompt.

Field types:
  text   one answer, at least ``min_words`` words
  items  a list of {"point", "evidence"}; at least ``min_items`` rows. The evidence column is what
         makes a point specific to the learner's business (the "no generic points" rule)
  rated  {"rating": 1..5, "evidence"} for one force or factor
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional


@dataclass(frozen=True)
class Field:
    key: str
    type: str  # text | items | rated
    label_en: str
    label_ar: str
    help_en: str = ""
    help_ar: str = ""
    min_items: int = 0
    min_words: int = 3
    needs_number: bool = False  # the answer must contain at least one figure


@dataclass(frozen=True)
class Criterion:
    id: str
    label_en: str
    label_ar: str
    weight: int  # weights of one studio add up to 100


@dataclass(frozen=True)
class Studio:
    kind: str
    title_en: str
    title_ar: str
    summary_en: str
    summary_ar: str
    fields: List[Field]
    rubric: List[Criterion]
    task: str  # what the model must check, in plain English
    evidence_label_en: str = "Evidence from your business"
    evidence_label_ar: str = "الدليل من نشاطك"


def _items(key, en, ar, min_items, help_en="", help_ar=""):
    return Field(key, "items", en, ar, help_en, help_ar, min_items=min_items)


def _rated(key, en, ar):
    return Field(key, "rated", en, ar, "1 = weak force, 5 = very strong force.", "1 = قوة ضعيفة، 5 = قوة شديدة جدًا.")


STUDIOS: Dict[str, Studio] = {}


def _add(studio: Studio) -> None:
    assert sum(c.weight for c in studio.rubric) == 100, studio.kind
    STUDIOS[studio.kind] = studio


_add(Studio(
    kind="swot_tows",
    title_en="SWOT to TOWS",
    title_ar="من SWOT إلى TOWS",
    summary_en="Find strengths, weaknesses, opportunities and threats with evidence, then turn them into strategies and rank the best three.",
    summary_ar="حدّد نقاط القوة والضعف والفرص والتهديدات بالدليل، ثم حوّلها إلى استراتيجيات ورتّب أفضل ثلاث.",
    fields=[
        Field("business", "text", "Your company or the case", "شركتك أو الحالة", "Name, market, customers, size.", "الاسم والسوق والعملاء والحجم.", min_words=8),
        _items("strengths", "Strengths", "نقاط القوة", 2),
        _items("weaknesses", "Weaknesses", "نقاط الضعف", 2),
        _items("opportunities", "Opportunities", "الفرص", 2),
        _items("threats", "Threats", "التهديدات", 2),
        _items("so", "SO strategies (use strengths to take opportunities)", "استراتيجيات SO (قوة لاقتناص فرصة)", 2,
               "In the evidence column, name the strength and the opportunity you link.", "في عمود الدليل اذكر نقطة القوة والفرصة اللتين تربطهما."),
        _items("st", "ST strategies (use strengths against threats)", "استراتيجيات ST (قوة لمواجهة تهديد)", 2),
        _items("wo", "WO strategies (fix weaknesses with opportunities)", "استراتيجيات WO (فرصة لعلاج ضعف)", 2),
        _items("wt", "WT strategies (reduce weaknesses and threats)", "استراتيجيات WT (تقليل الضعف والتهديد)", 2),
        Field("top3", "text", "Your best 3 strategies, ranked, and why", "أفضل 3 استراتيجيات بالترتيب ولماذا", min_words=15),
    ],
    rubric=[
        Criterion("specific", "Every point is specific to this business", "كل نقطة خاصة بهذا النشاط", 30),
        Criterion("evidence", "Points are backed by evidence or numbers", "النقاط مدعومة بدليل أو أرقام", 25),
        Criterion("logic", "Each TOWS strategy really links its two factors", "كل استراتيجية تربط فعلًا بين عاملَيها", 25),
        Criterion("ranking", "The top 3 ranking has clear reasons", "ترتيب أفضل 3 له أسباب واضحة", 20),
    ],
    task=(
        "Check a SWOT analysis and TOWS matrix. Flag every generic point that could fit any company. "
        "Check that each SO/ST/WO/WT strategy uses the factors it claims. Check that the top-3 ranking is justified."
    ),
))

_add(Studio(
    kind="jtbd",
    title_en="Jobs to be done",
    title_ar="الوظيفة المطلوب إنجازها (JTBD)",
    summary_en="Find the job customers hire your product for, what they fired to hire you, and how to test it with real customers.",
    summary_ar="اكتشف الوظيفة التي يستأجر العميل منتجك من أجلها، وما الذي تركه ليختارك، وكيف تتحقق من ذلك مع عملاء حقيقيين.",
    fields=[
        Field("product", "text", "Your product and customer", "منتجك وعميلك", min_words=8),
        Field("functional", "text", "Functional job (the progress they want)", "الوظيفة العملية (التقدّم الذي يريده)", min_words=6),
        Field("emotional", "text", "Emotional job (how they want to feel)", "الوظيفة العاطفية (كيف يريد أن يشعر)", min_words=6),
        Field("social", "text", "Social job (how they want to be seen)", "الوظيفة الاجتماعية (كيف يريد أن يراه الآخرون)", min_words=6),
        Field("fired", "text", "What did they fire to hire you?", "ما الذي تركه العميل ليختارك؟", min_words=6),
        _items("questions", "5 interview questions to confirm it", "5 أسئلة مقابلة للتحقق", 5,
               "In the evidence column, write what each question tests.", "في عمود الدليل اكتب ما يختبره كل سؤال."),
        _items("marketing", "What to change in your marketing", "ما الذي ستغيّره في التسويق", 2),
    ],
    rubric=[
        Criterion("progress", "Jobs are stated as progress, not product features", "الوظائف مكتوبة كتقدّم لا كمميزات منتج", 30),
        Criterion("fired", "The fired solution is real and specific", "البديل المتروك حقيقي ومحدد", 20),
        Criterion("questions", "Questions are open, about past behaviour, not leading", "الأسئلة مفتوحة وعن سلوك سابق وغير موجِّهة", 30),
        Criterion("marketing", "Marketing changes follow from the jobs", "تغييرات التسويق نابعة من الوظائف", 20),
    ],
    task=(
        "Check a Jobs To Be Done analysis (Christensen). Jobs must describe progress in a circumstance, not features. "
        "Interview questions must be open, about past behaviour, and must not lead the customer."
    ),
))

_add(Studio(
    kind="five_forces",
    title_en="Five forces",
    title_ar="القوى الخمس",
    summary_en="Rate each force from 1 to 5 with evidence, see what it means for prices and margins, and choose 3 moves.",
    summary_ar="قيّم كل قوة من 1 إلى 5 بالدليل، واعرف أثرها على الأسعار والهوامش، واختر 3 تحركات.",
    fields=[
        Field("industry", "text", "Your industry and company", "صناعتك وشركتك", min_words=8),
        _rated("rivalry", "Rivalry among competitors", "حدة المنافسة"),
        _rated("entrants", "Threat of new entrants", "تهديد الداخلين الجدد"),
        _rated("substitutes", "Threat of substitutes", "تهديد البدائل"),
        _rated("buyers", "Buyer power", "قوة المشترين"),
        _rated("suppliers", "Supplier power", "قوة الموردين"),
        Field("pricing", "text", "What this means for your prices and margins", "ماذا يعني ذلك لأسعارك وهوامشك", min_words=15),
        _items("moves", "3 moves to improve your position", "3 تحركات لتحسين موقعك", 3),
    ],
    rubric=[
        Criterion("ratings", "Each rating is justified by evidence", "كل تقييم مبرَّر بدليل", 35),
        Criterion("profit", "The link to prices and margins is clear", "الربط بالأسعار والهوامش واضح", 30),
        Criterion("moves", "Moves are feasible and target the strongest forces", "التحركات ممكنة وتستهدف أقوى القوى", 35),
    ],
    task=(
        "Check a Porter five-forces analysis. Each 1-5 rating needs industry evidence. "
        "The pricing section must explain profitability. Moves must address the strongest forces and be feasible."
    ),
))

_add(Studio(
    kind="board_memo",
    title_en="Board recommendation memo",
    title_ar="مذكرة توصية لمجلس الإدارة",
    summary_en="One page: the decision first, then why, the numbers, risks with mitigations, and a 90-day plan with owners and dates.",
    summary_ar="صفحة واحدة: القرار أولًا، ثم السبب والأرقام والمخاطر وطرق تقليلها، وخطة 90 يومًا بأصحاب المهام والتواريخ.",
    fields=[
        Field("case", "text", "The situation", "الموقف", min_words=12),
        Field("decision", "text", "The decision (one or two sentences)", "القرار (جملة أو جملتان)", min_words=5),
        Field("why", "text", "Why", "لماذا", min_words=15),
        Field("numbers", "text", "The numbers behind it", "الأرقام وراء القرار", min_words=8, needs_number=True),
        _items("risks", "Risks and how to reduce them", "المخاطر وطرق تقليلها", 2,
               "Write the mitigation in the evidence column.", "اكتب طريقة التقليل في عمود الدليل."),
        _items("plan", "90-day plan", "خطة 90 يومًا", 3,
               "In the evidence column, write the owner and the date.", "في عمود الدليل اكتب المسؤول والتاريخ."),
    ],
    rubric=[
        Criterion("answer_first", "The decision comes first and is clear", "القرار يأتي أولًا وواضح", 20),
        Criterion("numbers", "Numbers support the decision", "الأرقام تدعم القرار", 25),
        Criterion("risks", "Risks are real and mitigations concrete", "المخاطر حقيقية وطرق التقليل ملموسة", 25),
        Criterion("plan", "The plan is executable: owners, dates, order", "الخطة قابلة للتنفيذ: مسؤولون وتواريخ وترتيب", 30),
    ],
    task=(
        "Check a one-page board recommendation written answer-first (pyramid principle). "
        "The numbers must support the decision. Each risk needs a concrete mitigation. Each plan step needs an owner and a date."
    ),
))


def get(kind: str) -> Optional[Studio]:
    return STUDIOS.get(kind)


def public(studio: Studio) -> dict:
    """What the learner page needs. No prompt, no task text."""
    return {
        "kind": studio.kind,
        "title": {"en": studio.title_en, "ar": studio.title_ar},
        "summary": {"en": studio.summary_en, "ar": studio.summary_ar},
        "evidence_label": {"en": studio.evidence_label_en, "ar": studio.evidence_label_ar},
        "fields": [
            {
                "key": f.key, "type": f.type,
                "label": {"en": f.label_en, "ar": f.label_ar},
                "help": {"en": f.help_en, "ar": f.help_ar},
                "min_items": f.min_items, "min_words": f.min_words, "needs_number": f.needs_number,
            }
            for f in studio.fields
        ],
        "rubric": [{"id": c.id, "label": {"en": c.label_en, "ar": c.label_ar}, "weight": c.weight} for c in studio.rubric],
    }
