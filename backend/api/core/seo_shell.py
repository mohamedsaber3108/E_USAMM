"""WT-02a: per-route head tags for share bots (Django part; nginx routing is WT-02b).

The body is the same built index.html every user gets. Only these head tags change:
title, description, canonical, og:*, twitter:*. The text equals what
frontend/src/components/SEO.tsx sets in the browser for the same data
(see tests_seo_shell.py). Route is 404 while WT_SEO_SHELL_ENABLED is off.

shortcuts:
- English text only (SEO.tsx sets Arabic text in the browser from the i18n file
  for ?lang=ar; the shell has no language input yet). Upgrade with WT-02b.
- index.html is read from disk on every request (a small file). Cache it by
  mtime when traffic needs it.
- Certificate meta never shows a name or looks up the code. No field on
  Certificate or ProgramCertificate records the learner's consent to show a
  name (S0 read both models), so every code gets "A certificate".
"""
import os
import re
from pathlib import Path

from django.conf import settings
from django.http import Http404, HttpResponse
from django.template.loader import render_to_string
from django.views.decorators.http import require_safe

BASE_URL = "https://edu.usamif.com"
SITE_NAME = "E-USAM"
DEFAULT_TITLE = "E-USAM - AI-Powered Learning Platform"
DEFAULT_DESCRIPTION = (
    "Transform your career with gamified courses, AI coaching, and personalized "
    "learning paths. Learn in Arabic and English with 55+ expert courses."
)
DEFAULT_IMAGE = f"{BASE_URL}/og-image.jpg"
# English text of landing.seoTitle / landing.seoDescription / courseDetail.seoDesc in i18n/en.json.
LANDING_TITLE = "AI-Powered Learning Platform"
LANDING_DESCRIPTION = (
    "Transform your career with gamified courses, AI coaching, and personalized "
    "learning paths. Learn in Arabic and English."
)
COURSE_FALLBACK_DESCRIPTION = "Learn {title} on E-USAM. Interactive card-based learning with gamification."
CERT_TITLE = "A certificate"
CERT_DESCRIPTION = "A certificate issued on E-USAM. Check that it is real."
CERT_ID_RE = re.compile(r"^[A-Za-z0-9_-]{1,100}$")

# Tags in index.html that the shell replaces.
_STRIP = [
    re.compile(r"<title\b[^>]*>.*?</title>\s*", re.I | re.S),
    re.compile(r"<meta\b[^>]*(?:name|property)\s*=\s*[\"'](?:description|robots|og:[^\"']*|twitter:[^\"']*)[\"'][^>]*>\s*", re.I),
    re.compile(r"<link\b[^>]*rel\s*=\s*[\"']canonical[\"'][^>]*>\s*", re.I),
]


def spa_title(title):
    """Same rule as SEO.tsx: `${title} | E-USAM`, or the default when there is no title."""
    return f"{title} | {SITE_NAME}" if title else DEFAULT_TITLE


def _meta(title, description, path, noindex=False):
    return {
        "title": spa_title(title),
        "description": description or DEFAULT_DESCRIPTION,
        "canonical": f"{BASE_URL}{path}",
        "image": DEFAULT_IMAGE,
        "site_name": SITE_NAME,
        "robots": "noindex, nofollow" if noindex else "index, follow",
    }


def generic_meta(path="/"):
    """What a draft, unpublished or unknown item gets: no title or text from the database."""
    return _meta(None, None, "/" if path == "/" else path, noindex=True)


def landing_meta():
    return _meta(LANDING_TITLE, LANDING_DESCRIPTION, "/")


def course_meta(slug):
    from api.courses.models import Course

    course = Course.objects.filter(slug=slug, status="published", is_internal=False).first()
    if course is None:
        return generic_meta("/")
    desc = (course.description or "")[:160] or COURSE_FALLBACK_DESCRIPTION.format(title=course.title)
    return _meta(course.title, desc, f"/courses/{course.slug}")


def program_meta(slug):
    from api.programs.models import Program

    program = Program.objects.filter(slug=slug, status=Program.STATUS_PUBLISHED).first()
    if program is None:
        return generic_meta("/")
    return _meta(program.title_en, program.description_en, f"/programs/{program.slug}")


def certificate_meta(cert_id):
    if not CERT_ID_RE.match(cert_id):
        raise Http404
    return _meta(CERT_TITLE, CERT_DESCRIPTION, f"/certificates/verify/{cert_id}")


def _index_html():
    path = getattr(settings, "SEO_SHELL_INDEX_HTML", None) or os.environ.get("WT_SEO_SHELL_INDEX_HTML")
    p = Path(path) if path else Path(settings.BASE_DIR).parent / "frontend" / "dist" / "index.html"
    try:
        return p.read_text(encoding="utf-8")
    except OSError:
        return None


def render_page(meta):
    head = render_to_string("core/seo_shell_head.html", meta)
    html = _index_html()
    if html and "</head>" in html:
        for rx in _STRIP:
            html = rx.sub("", html)
        html = html.replace("</head>", head + "\n</head>", 1)
    else:
        # No built index.html on this host: minimal page, so bots still get the tags.
        html = (
            '<!doctype html>\n<html lang="en">\n<head>\n<meta charset="UTF-8">\n'
            f'{head}\n</head>\n<body>\n<div id="root"></div>\n</body>\n</html>\n'
        )
    response = HttpResponse(html, content_type="text/html; charset=utf-8")
    response["Cache-Control"] = "public, max-age=300"
    return response


def _gate():
    if not getattr(settings, "WT_SEO_SHELL_ENABLED", False):
        raise Http404


@require_safe
def shell_home(request):
    _gate()
    return render_page(landing_meta())


@require_safe
def shell_course(request, slug):
    _gate()
    return render_page(course_meta(slug))


@require_safe
def shell_program(request, slug):
    _gate()
    return render_page(program_meta(slug))


@require_safe
def shell_certificate(request, cert_id):
    _gate()
    return render_page(certificate_meta(cert_id))
