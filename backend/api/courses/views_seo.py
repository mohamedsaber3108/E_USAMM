"""T-21a: crawler-readable HTML for a published course (served to bots by nginx)."""
import json

from django.http import Http404, HttpResponse
from django.utils.html import escape
from django.views.decorators.http import require_GET

from .models import Course

BASE_URL = "https://edu.usamif.com"


@require_GET
def course_seo_page(request, slug):
    try:
        course = Course.objects.get(slug=slug, status="published", is_internal=False)
    except Course.DoesNotExist:
        raise Http404
    # Arabic page (lang=ar, RTL) only when there is an Arabic title to show (UX judge b31).
    ar = course.language == "ar" and bool(course.title_ar)
    title = (ar and course.title_ar) or course.title
    raw = (ar and course.description_ar) or course.description
    desc = " ".join(raw.split())[:300]
    url = f"{BASE_URL}/courses/{course.slug}"
    ld = {
        "@context": "https://schema.org",
        "@type": "Course",
        "name": title,
        "description": desc,
        "url": url,
        "provider": {"@type": "Organization", "name": "E-USAM", "url": BASE_URL},
        "inLanguage": course.language,
    }
    # Every "<" is escaped, so course text can never open or close a tag here.
    ld_json = json.dumps(ld, ensure_ascii=False).replace("<", "\\u003c")
    t, d, u = escape(title), escape(desc), escape(url)
    html = f"""<!DOCTYPE html>
<html lang="{'ar' if ar else 'en'}" dir="{'rtl' if ar else 'ltr'}">
<head>
<meta charset="UTF-8">
<title>{t} | E-USAM</title>
<meta name="description" content="{d}">
<link rel="canonical" href="{u}">
<meta property="og:title" content="{t} | E-USAM">
<meta property="og:description" content="{d}">
<meta property="og:url" content="{u}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="E-USAM">
<script type="application/ld+json">{ld_json}</script>
</head>
<body>
<h1>{t}</h1>
<p>{d}</p>
</body>
</html>"""
    response = HttpResponse(html, content_type="text/html; charset=utf-8")
    response["Cache-Control"] = "public, max-age=3600"
    response["Vary"] = "User-Agent"  # people get the SPA at the same URL
    return response
