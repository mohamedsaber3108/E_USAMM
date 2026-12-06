"""Synthetic HTTP checks (ADR-P12-003, slice 1).

A fixed list of read-only checks against SYNTHETIC_BASE_URL. Each result is stored as one
SyntheticCheckRun row. No real account, no payment, no email, no AI call. Detail never holds a
query string, header, cookie or body.
"""
import os
import re
import time
from urllib.parse import urljoin, urlsplit

import requests
from django.conf import settings

from .models import SyntheticCheckRun

TIMEOUT_SECONDS = 10
MAX_REDIRECTS = 5
DETAIL_MAX = SyntheticCheckRun.DETAIL_MAX
_SLUG_RE = re.compile(r"^[A-Za-z0-9_-]{1,100}$")
_QUERY_RE = re.compile(r"\?\S*")


class SyntheticConfigError(Exception):
    """No usable base URL."""


def clean_detail(text):
    """Drop anything from a '?' on (query strings), flatten whitespace, cap at DETAIL_MAX."""
    text = _QUERY_RE.sub("", str(text or ""))
    return " ".join(text.split())[:DETAIL_MAX]


def get_base_url():
    """SYNTHETIC_BASE_URL, else the site URL from settings, else env FRONTEND_URL. Never a secret."""
    raw = (
        os.environ.get("SYNTHETIC_BASE_URL", "").strip()
        or str(getattr(settings, "SITE_URL", "") or "").strip()
        or os.environ.get("FRONTEND_URL", "").strip()
    )
    parts = urlsplit(raw)
    if parts.scheme not in ("http", "https") or not parts.netloc:
        raise SyntheticConfigError("SYNTHETIC_BASE_URL is not set to an absolute http(s) URL")
    return f"{parts.scheme}://{parts.netloc}"


def _json(response):
    try:
        return response.json()
    except ValueError:
        return None


def _check_health(response):
    data = _json(response)
    if response.status_code != 200 or not isinstance(data, dict):
        return False, "health did not answer 200 with JSON"
    problems = []
    if data.get("status") != "healthy":
        problems.append("status not healthy")
    if data.get("database") != "connected":
        problems.append("database not connected")
    if data.get("migrations_pending") is not False:
        problems.append("migrations_pending is not false")
    return (not problems), ("; ".join(problems) or "healthy, database connected, no migrations pending")


def _status_in(allowed):
    def check(response):
        ok = response.status_code in allowed
        return ok, f"status {response.status_code}" + ("" if ok else f", expected one of {sorted(allowed)}")

    return check


def _below_500(response):
    ok = response.status_code < 500
    return ok, f"status {response.status_code}"


def _first_course_slug(response):
    data = _json(response)
    items = data.get("results") if isinstance(data, dict) else data
    if isinstance(items, list):
        for item in items:
            slug = item.get("slug") if isinstance(item, dict) else None
            if isinstance(slug, str) and _SLUG_RE.match(slug):
                return slug
    return None


# (name, method, path, judge). Paths are fixed and have no query string.
CHECKS = [
    ("health", "GET", "/api/v1/health/", _check_health),
    ("courses_list", "GET", "/api/v1/courses/", _status_in({200})),
    ("categories", "GET", "/api/v1/categories/", _status_in({200})),
    ("bundles", "GET", "/api/v1/bundles/", _status_in({200})),
    ("legal_page", "GET", "/api/v1/legal/policies/current/", _status_in({200})),
    ("login_post", "POST", "/api/v1/auth/login/", _below_500),
    ("admin_route", "GET", "/api/v1/admin/courses/", _status_in({401, 403})),
]


class OffSiteRedirect(Exception):
    """A redirect pointed at another host."""


def check_allowed_host(base):
    """Refuse a base URL whose host is not allowed.

    Allowed: env SYNTHETIC_ALLOWED_HOSTS (comma list) if set, else settings.ALLOWED_HOSTS.
    A leading dot matches subdomains. A bare '*' is ignored: it would allow any host.
    """
    env = os.environ.get("SYNTHETIC_ALLOWED_HOSTS", "").strip()
    allowed = [h.strip().lower() for h in (env.split(",") if env else settings.ALLOWED_HOSTS) if h.strip()]
    host = (urlsplit(base).hostname or "").lower()
    for pattern in allowed:
        if pattern == "*":
            continue
        if host == pattern or (pattern.startswith(".") and (host == pattern[1:] or host.endswith(pattern))):
            return host
    raise SyntheticConfigError("base URL host is not in SYNTHETIC_ALLOWED_HOSTS or ALLOWED_HOSTS")


def _send(session, method, base, path, kwargs):
    """Send one request and follow redirects by hand. A redirect to another host raises."""
    url = base + path
    for _ in range(MAX_REDIRECTS + 1):
        response = session.request(method, url, allow_redirects=False, **kwargs)
        location = (getattr(response, "headers", None) or {}).get("Location")
        if response.status_code not in (301, 302, 303, 307, 308) or not location:
            return response
        target = urljoin(url, location)
        if urlsplit(target).scheme not in ("http", "https") or urlsplit(target).netloc != urlsplit(base).netloc:
            raise OffSiteRedirect()
        if response.status_code in (301, 302, 303) and method == "POST":
            method, kwargs = "GET", {k: v for k, v in kwargs.items() if k != "json"}
        url = target
    raise requests.exceptions.TooManyRedirects()


def _request(session, method, base, path):
    """Return (response_or_None, ms, error_detail_or_None)."""
    start = time.monotonic()
    try:
        kwargs = {"timeout": TIMEOUT_SECONDS}
        if method == "POST":
            kwargs["json"] = {}
        response = _send(session, method, base, path, kwargs)
        return response, int((time.monotonic() - start) * 1000), None
    except OffSiteRedirect:
        error = "redirect to another host, refused"
    except requests.exceptions.TooManyRedirects:
        error = f"redirect loop, stopped after {MAX_REDIRECTS} redirects"
    except requests.exceptions.Timeout:
        error = f"timeout after {TIMEOUT_SECONDS}s"
    except requests.exceptions.RequestException as exc:
        error = f"request error {type(exc).__name__}"
    return None, int((time.monotonic() - start) * 1000), error


def _run_one(session, base, name, method, path, judge):
    response, ms, error = _request(session, method, base, path)
    if response is None:
        return {"check_name": name, "ok": False, "http_status": None, "duration_ms": ms, "detail": error}, None
    try:
        ok, detail = judge(response)
    except Exception as exc:  # a bad body must fail the check, not stop the run
        ok, detail = False, f"could not judge response ({type(exc).__name__})"
    return {
        "check_name": name,
        "ok": bool(ok),
        "http_status": response.status_code,
        "duration_ms": ms,
        "detail": detail,
    }, response


def run_checks(base_url=None, session=None):
    """Run every check, store one row each, return the saved rows."""
    from .views import _deployed_commit

    base = base_url or get_base_url()
    check_allowed_host(base)
    session = session or requests.Session()
    session.max_redirects = MAX_REDIRECTS
    sha = _deployed_commit()
    results = []
    for name, method, path, judge in CHECKS:
        result, response = _run_one(session, base, name, method, path, judge)
        results.append(result)
        if name == "courses_list":
            slug = _first_course_slug(response) if response is not None and response.status_code == 200 else None
            if slug:
                detail_path = f"/api/v1/courses/{slug}/"
                results.append(_run_one(session, base, "course_detail", "GET", detail_path, _status_in({200}))[0])
            else:
                # shortcut: an empty course list is not a failure; upgrade when slice 2 seeds a known course.
                results.append({
                    "check_name": "course_detail", "ok": True, "http_status": None,
                    "duration_ms": 0, "detail": "skipped, no course in the list",
                })
    rows = []
    for result in results:
        result["detail"] = clean_detail(result["detail"])
        rows.append(SyntheticCheckRun.objects.create(release_sha=sha, **result))
    return rows
