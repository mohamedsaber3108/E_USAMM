"""P26 PR1: admin copilot. Multi-step plans that run READ-ONLY tools, inside the admin chat.

Off unless settings.ADMIN_COPILOT_ENABLED. No model call is made here: the plan comes from
keywords in the admin's own message, and every step is checked against COPILOT_TOOLS.
COPILOT_TOOLS holds read tools only (ToolRegistry refuses nothing else here because this
module never registers a draft or write tool; a test pins that). A tool name that is not in
the registry is refused and audited, whoever asked for it.

Text read from the database (names, titles) is user content. It is fenced with
wrap_untrusted and is only ever returned to the page, never read back as an instruction.
No tool here reads secrets, the vault, or the settings.
"""

import logging
import re

from django.conf import settings
from django.db.models import Q
from django.utils import timezone

from api.core.audit import record as audit_record
from services import ai_budget
from services.agent_tools.base import CLASS_READ, ToolSpec, UnknownToolError
from services.agent_tools.registry import ToolRegistry, schema_from_rules
from services.agent_tools.untrusted import wrap_untrusted

from . import agent_plans
from .operator_policy import ToolArgumentError, validate_params

logger = logging.getLogger(__name__)

MAX_STEPS = 5
MAX_ROWS = 25
PERMISSION = "ai_agent.use"

_Q = (str, 100)
_LIMIT = ("int", 1, MAX_ROWS)
COPILOT_RULES = {
    "search_users": {"query": _Q, "limit": _LIMIT},
    "search_courses": {"query": _Q, "limit": _LIMIT},
    "search_orders": {"status": (str, 20), "limit": _LIMIT},
    "search_enrolments": {"course_id": ("int", 1, 10**9), "status": (str, 20), "limit": _LIMIT},
    "platform_stats": {},
    "health_report": {"limit": _LIMIT},
    "list_drafts": {"limit": _LIMIT},
}


def enabled():
    return bool(getattr(settings, "ADMIN_COPILOT_ENABLED", False))


def _fence(text, source):
    return wrap_untrusted(text or "", source, 200)


def _mask_email(email):
    name, _, domain = (email or "").partition("@")
    return f"{name[:1]}***@{domain}" if domain else ""


def _limit(args):
    return args.get("limit", 10)


def _search_users(args):
    from django.contrib.auth import get_user_model

    qs = get_user_model().objects.all().order_by("-date_joined")
    q = args.get("query")
    if q:
        qs = qs.filter(Q(first_name__icontains=q) | Q(last_name__icontains=q) | Q(email__icontains=q))
    rows = [
        {"id": u.pk, "name": _fence(f"{u.first_name} {u.last_name}".strip(), "learner"), "email": _mask_email(u.email),
         "is_active": u.is_active, "is_staff": u.is_staff, "joined": u.date_joined.date().isoformat()}
        for u in qs[: _limit(args)]
    ]
    return {"rows": rows}


def _search_courses(args):
    from api.courses.models import Course

    qs = Course.objects.all().order_by("-id")
    q = args.get("query")
    if q:
        qs = qs.filter(Q(title__icontains=q) | Q(slug__icontains=q))
    rows = [
        {"id": c.pk, "title": _fence(c.title, "course"), "status": c.status, "difficulty": c.difficulty}
        for c in qs[: _limit(args)]
    ]
    return {"rows": rows}


def _search_orders(args):
    from api.payments.models import Order

    qs = Order.objects.all().order_by("-id")
    if args.get("status"):
        qs = qs.filter(status=args["status"])
    rows = [
        {"id": o.pk, "user_id": o.user_id, "status": o.status, "item_type": o.item_type,
         "amount": str(o.amount), "currency": o.currency, "created": o.created_at.date().isoformat()}
        for o in qs[: _limit(args)]
    ]
    return {"rows": rows}


def _search_enrolments(args):
    from api.courses.models import CourseEnrollment

    qs = CourseEnrollment.objects.all().order_by("-id")
    if args.get("course_id"):
        qs = qs.filter(course_id=args["course_id"])
    if args.get("status"):
        qs = qs.filter(status=args["status"])
    rows = [
        {"id": e.pk, "user_id": e.user_id, "course_id": e.course_id, "status": e.status,
         "progress": str(e.progress_percentage)}
        for e in qs[: _limit(args)]
    ]
    return {"rows": rows}


def _platform_stats(args):
    from django.contrib.auth import get_user_model

    from api.courses.models import Course, CourseEnrollment
    from api.payments.models import Order

    return {"stats": {
        "users": get_user_model().objects.count(),
        "courses_published": Course.objects.filter(status="published").count(),
        "courses_draft": Course.objects.filter(status="draft").count(),
        "enrolments": CourseEnrollment.objects.count(),
        "orders_paid": Order.objects.filter(status="paid").count(),
    }}


def _health_report(args):
    from . import course_health

    rows = course_health.latest(only_issues=True, limit=_limit(args))
    return {"rows": [
        {"course_id": r["course_id"], "title": _fence(r["title"], "course"), "day": r["day"],
         "issues": r["issues"], "enrolled": r["enrolled"], "completed": r["completed"]}
        for r in rows
    ]}


def _list_drafts(args):
    from api.courses.models import Course

    qs = Course.objects.filter(status="draft").order_by("-id")
    return {"rows": [
        {"id": c.pk, "title": _fence(c.title, "course"), "difficulty": c.difficulty}
        for c in qs[: _limit(args)]
    ]}


_EXECUTORS = {
    "search_users": _search_users,
    "search_courses": _search_courses,
    "search_orders": _search_orders,
    "search_enrolments": _search_enrolments,
    "platform_stats": _platform_stats,
    "health_report": _health_report,
    "list_drafts": _list_drafts,
}

COPILOT_TOOLS = ToolRegistry()
for _name, _rules in COPILOT_RULES.items():
    COPILOT_TOOLS.register(ToolSpec(
        name=_name, args_schema=schema_from_rules(_rules), tool_class=CLASS_READ,
        permission=PERMISSION, executor=_EXECUTORS[_name], description="copilot read-only tool",
    ))

# Keyword -> tool. English and Arabic. The first match of each tool, in this order, makes a step.
_KEYWORDS = [
    ("platform_stats", r"\bstats?\b|\bstatistics\b|\bsummary\b|إحصائ|احصائ"),
    ("search_users", r"\busers?\b|\blearners?\b|\bstudents?\b|مستخدم|طلاب|طالب"),
    ("search_courses", r"\bcourses?\b|دورة|دورات|كورس"),
    ("search_orders", r"\borders?\b|\bpayments?\b|طلبات|طلب شراء|مدفوع"),
    ("search_enrolments", r"\benrol+ments?\b|\benrol+ed\b|تسجيل|اشتراك"),
    ("health_report", r"\bhealth\b|\bissues?\b|\bweak\b|صحة|مشاكل|ضعيف"),
    ("list_drafts", r"\bdrafts?\b|مسود"),
]
# Words that ask for a change. The copilot is read-only in this version.
_WRITE_WORDS = re.compile(
    r"\b(delete|remove|ban|suspend|refund|publish|unpublish|create|update|edit|change|grant|revoke|reset|send|approve)\b"
    r"|احذف|حذف|امسح|ألغ|الغ|استرد|انشر|أنشئ|انشئ|عدل|عدّل|امنح|أرسل|ارسل",
    re.IGNORECASE,
)
_DRAFT_WORD = re.compile(r"\bdrafts?\b|مسود", re.IGNORECASE)

REFUSED_WRITE = {
    "en": "The copilot is read-only in this version. I did not run anything that changes data.",
    "ar": "المساعد للقراءة فقط في هذا الإصدار. لم أنفذ أي شيء يغير البيانات.",
}


def _lang(message):
    return "ar" if re.search(r"[\u0600-\u06FF]", message or "") else "en"


def _search_text(message, tool):
    """A short search text only for tools that take one: the first quoted phrase, else none."""
    if tool not in ("search_users", "search_courses"):
        return None
    m = re.search(r"[\"“'‘]([^\"”'’]{1,100})[\"”'’]", message)
    return m.group(1).strip() if m else None


def plan_from_message(message):
    """List of {"tool", "args"} steps found in the admin's own message. May be empty."""
    steps = []
    for tool, pattern in _KEYWORDS:
        if re.search(pattern, message, re.IGNORECASE):
            if tool == "search_courses" and _DRAFT_WORD.search(message):
                continue  # "course drafts" means list_drafts, not a course search
            args = {}
            text = _search_text(message, tool)
            if text:
                args["query"] = text
            steps.append({"tool": tool, "args": args})
    return steps[:MAX_STEPS]


def check_steps(steps):
    """Validate every step against COPILOT_TOOLS. Returns (clean_steps, refused_names).

    A name that is not a registered read tool is refused. Bad arguments raise ToolArgumentError.
    """
    clean, refused = [], []
    if not isinstance(steps, list):
        return [], ["steps"]
    for step in steps[:MAX_STEPS]:
        name = step.get("tool") if isinstance(step, dict) else None
        try:
            spec = COPILOT_TOOLS.lookup(name)
        except UnknownToolError:
            refused.append(str(name)[:80])
            continue
        args = validate_params(name, step.get("args"), rules=COPILOT_RULES[name])
        clean.append({"tool": spec.name, "args": args})
    if len(steps) > MAX_STEPS:
        refused.append("too_many_steps")
    return clean, refused


def _audit(user, action, request, changes):
    """Strict: if the audit row cannot be written, the caller must not run the tool."""
    audit_record(user, action, "AdminCopilot", "", "", changes, request, strict=True)


def run_steps(steps, user, request=None, plan=None):
    """Run checked steps one by one. Each call is audited before it runs. Returns the result list."""
    results = []
    for step in steps:
        tool, args = step["tool"], step["args"]
        gate = ai_budget.reserve_agent_call(user.id, tool)
        if gate["ok"] is not True:
            _audit(user, "copilot_tool_capped", request, {"tool": tool})
            results.append({"tool": tool, "status": "capped"})
            break
        try:
            _audit(user, "copilot_tool_call", request, {"tool": tool, "args": agent_plans.redact(args)})
        except Exception:
            logger.exception("copilot audit write failed; tool not run")
            results.append({"tool": tool, "status": "audit_failed"})
            break
        try:
            out = COPILOT_TOOLS.lookup(tool).executor(args)
            status, summary = "ok", f"{len(out.get('rows', []))} rows" if "rows" in out else "ok"
        except Exception:
            logger.exception("copilot tool failed: %s", tool)
            out, status, summary = {}, "error", "error"
        agent_plans.record_tool_call(plan, tool, args, result_summary=summary, actor=user)
        results.append({"tool": tool, "args": args, "status": status, **out})
    return results


_TEXT = {
    "en": {"plan": "Plan (read-only, runs at once):", "results": "Results:", "rows": "rows", "none": "no rows"},
    "ar": {"plan": "الخطة (قراءة فقط، تعمل فوراً):", "results": "النتائج:", "rows": "صفوف", "none": "لا توجد صفوف"},
}


def render_text(steps, results, lang):
    """Plain text for the page. The page must show it as text, never as HTML (it holds fenced user text)."""
    t = _TEXT[lang]
    lines = [t["plan"]]
    lines += [f"{i}. {s['tool']}" for i, s in enumerate(steps, 1)]
    lines += ["", t["results"]]
    for r in results:
        if r["status"] != "ok":
            lines.append(f"- {r['tool']}: {r['status']}")
        elif "stats" in r:
            lines.append(f"- {r['tool']}: " + ", ".join(f"{k}={v}" for k, v in r["stats"].items()))
        else:
            rows = r.get("rows", [])
            lines.append(f"- {r['tool']}: {len(rows)} {t['rows'] if rows else t['none']}")
            lines += [f"    {row}" for row in rows[:MAX_ROWS]]
    return "\n".join(lines)


def handle(message, user, request=None):
    """Return a chat result dict, or None when the copilot has nothing to do (the old chat runs)."""
    if not enabled():
        return None
    lang = _lang(message)
    if _WRITE_WORDS.search(message):
        _audit(user, "copilot_write_refused", request, {"message_len": len(message)})
        return {"response": REFUSED_WRITE[lang], "success": False, "action": "refused", "copilot": True}
    steps = plan_from_message(message)
    if not steps:
        return None
    try:
        steps, refused = check_steps(steps)
    except ToolArgumentError as exc:
        _audit(user, "copilot_bad_args", request, {"error": str(exc)[:200]})
        return {"response": f"I could not run the plan: {exc}.", "success": False, "action": "refused", "copilot": True}
    if refused:
        _audit(user, "copilot_tool_refused", request, {"tools": refused})
        return {"response": REFUSED_WRITE[lang], "success": False, "action": "refused", "copilot": True}
    plan = agent_plans.record_plan(
        user.id, "copilot_read_plan", {"steps": steps}, {"assumptions": ["read-only plan, runs at once"]}, page="copilot"
    )
    _audit(user, "copilot_plan", request, {"steps": [s["tool"] for s in steps], "plan_id": str(plan.pk) if plan else None})
    results = run_steps(steps, user, request, plan)
    return {
        "response": render_text(steps, results, lang),
        "success": True,
        "action": "copilot_plan",
        "copilot": True,
        "read_only": True,
        "plan_id": str(plan.pk) if plan else None,
        "plan": [{"tool": s["tool"], "args": s["args"]} for s in steps],
        "results": results,
        "generated_at": timezone.now().isoformat(),
    }
