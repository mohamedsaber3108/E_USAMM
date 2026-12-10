"""P15-S2-T01: fetch the page of a knowledge source and store it as a document.

Staff job only. Order of checks, each before the next step runs:
  1. flag kb.url_fetch (default OFF): off means no network call at all.
  2. rights: ingestion_allowed(source). metadata_only, unreviewed and revoked sources
     are refused before any network call. The reviewed use level is the terms check.
  3. address: http or https only; every address the host resolves to must be public
     (no loopback, private, link-local or reserved). Checked again on every redirect.
  4. robots.txt of the host must allow our user agent for that path.
  5. type: HTML or plain text. PDF is refused (pdf_unsupported): no PDF reader library is
     approved yet (DEPENDENCIES rule), so it is not guessed.
Then the text is saved with add_text() (same hash = same document, nothing new) and
chunked with the normal job. A changed page makes a new document, and
SourceDocument.save() writes the content_changed alert.

Counts and codes only in reports and logs, never page text. No AI call here.

shortcut: the host is resolved once for the check and again by the connection, so a
host that changes its answer in between could slip through (DNS rebinding). Upgrade:
connect to the checked address, or fetch through an egress proxy.
"""

import ipaddress
import logging
import re
import socket
import urllib.error
import urllib.request
from html.parser import HTMLParser
from urllib.parse import urljoin, urlparse
from urllib.robotparser import RobotFileParser

from api.admin_ai.flags import is_enabled
from api.knowledge.models import RightsError, ingestion_allowed

logger = logging.getLogger(__name__)

FLAG = "kb.url_fetch"
USER_AGENT = "USAMBot/1.0 (+knowledge ingestion; staff-run)"
TIMEOUT = 15
MAX_BYTES = 2_000_000
MAX_REDIRECTS = 3
TEXT_TYPES = ("text/html", "application/xhtml+xml", "text/plain")


class FetchRefused(Exception):
    """A fetch was not made or not used. .code is a short reason, never page text."""

    def __init__(self, code):
        super().__init__(code)
        self.code = code


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None  # we follow redirects ourselves, checking each hop


def _check_url(url):
    p = urlparse(url or "")
    if p.scheme not in ("http", "https") or not p.hostname:
        raise FetchRefused("bad_url")
    try:
        infos = socket.getaddrinfo(p.hostname, p.port or (443 if p.scheme == "https" else 80))
    except OSError:
        raise FetchRefused("dns_failed")
    for info in infos:
        ip = ipaddress.ip_address(info[4][0].split("%")[0])
        if not ip.is_global:
            raise FetchRefused("address_not_public")
    return p


def _raw_get(url, opener=None):
    """One GET with no redirect following. Returns (status, content_type, body bytes)."""
    opener = opener or urllib.request.build_opener(_NoRedirect)
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "text/html,text/plain"})
    try:
        with opener.open(req, timeout=TIMEOUT) as r:
            body = r.read(MAX_BYTES + 1)
            return r.status, r.headers.get("Content-Type", ""), body, r.headers.get("Location")
    except urllib.error.HTTPError as e:
        return e.code, "", b"", e.headers.get("Location") if e.headers else None
    except (urllib.error.URLError, OSError):
        raise FetchRefused("network_error")


def _get(url, opener=None):
    """GET with checked redirects. Returns (status, content_type, body)."""
    for _ in range(MAX_REDIRECTS + 1):
        _check_url(url)
        status, ctype, body, location = _raw_get(url, opener)
        if status in (301, 302, 303, 307, 308) and location:
            url = urljoin(url, location)
            continue
        return status, ctype, body
    raise FetchRefused("too_many_redirects")


def _robots_allow(url, opener=None):
    p = urlparse(url)
    robots_url = f"{p.scheme}://{p.netloc}/robots.txt"
    status, _ctype, body = _get(robots_url, opener)
    rp = RobotFileParser()
    if status in (401, 403):
        raise FetchRefused("robots_disallow")
    if status >= 500:
        raise FetchRefused("robots_unavailable")  # cannot tell, so do not fetch
    if status == 200:
        rp.parse(body.decode("utf-8", "replace").splitlines())
    else:
        rp.parse([])  # 404 and the like: no rules
    if not rp.can_fetch(USER_AGENT, url):
        raise FetchRefused("robots_disallow")


class _TextExtractor(HTMLParser):
    """Visible text, with h1..h6 turned into '#' headings so the chunker keeps heading paths."""

    SKIP = {"script", "style", "noscript", "template", "svg", "head"}
    BLOCK = {"p", "div", "li", "br", "tr", "section", "article", "ul", "ol", "table", "pre"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out, self.title, self._skip, self._h, self._in_title = [], "", 0, 0, False

    def handle_starttag(self, tag, attrs):
        if tag == "title":
            self._in_title = True
        if tag in self.SKIP:
            self._skip += 1
        elif re.fullmatch(r"h[1-6]", tag):
            self._h = int(tag[1])
            self.out.append("\n\n" + "#" * self._h + " ")
        elif tag in self.BLOCK:
            self.out.append("\n")

    def handle_endtag(self, tag):
        if tag == "title":
            self._in_title = False
        if tag in self.SKIP and self._skip:
            self._skip -= 1
        elif re.fullmatch(r"h[1-6]", tag):
            self._h = 0
            self.out.append("\n\n")
        elif tag in self.BLOCK:
            self.out.append("\n")

    def handle_data(self, data):
        if self._in_title:
            self.title += data
        if not self._skip:
            self.out.append(data)


def html_to_text(html):
    """(title, text) from an HTML string."""
    ex = _TextExtractor()
    ex.feed(html)
    text = re.sub(r"[ \t\r\f\v]+", " ", "".join(ex.out))
    text = re.sub(r" ?\n ?", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text).strip()
    return ex.title.strip(), text


def fetch_text(url, opener=None):
    """(title, text) for a public page that robots.txt allows. Raises FetchRefused."""
    _check_url(url)
    _robots_allow(url, opener)
    status, ctype, body = _get(url, opener)
    if status != 200:
        raise FetchRefused(f"http_{status}")
    if len(body) > MAX_BYTES:
        raise FetchRefused("too_large")
    kind = (ctype or "").split(";")[0].strip().lower()
    if kind == "application/pdf":
        raise FetchRefused("pdf_unsupported")
    if kind not in TEXT_TYPES:
        raise FetchRefused("type_not_supported")
    raw = body.decode("utf-8", "replace")
    if kind == "text/plain":
        return "", raw.strip()
    return html_to_text(raw)


def fetch_source(source, opener=None):
    """Fetch source.url, store it, chunk it. Returns a counts-only report with a status code."""
    from services.kb_chunker import ChunkInputError
    from services.kb_ingest import add_text, ingest_pending

    report = {"source": source.pk, "status": "", "document_created": False}
    if not is_enabled(FLAG):
        report["status"] = "flag_off"
        return report
    if not ingestion_allowed(source):  # rights first, before any network call
        report["status"] = "refused_rights"
        return report
    if not source.is_active or not source.url:
        report["status"] = "refused_no_url" if source.is_active else "refused_inactive"
        return report
    try:
        title, text = fetch_text(source.url, opener)
        doc, created = add_text(source, text, title=title or source.title)
    except FetchRefused as e:
        report["status"] = f"refused_{e.code}"
        return report
    except RightsError:
        report["status"] = "refused_rights"
        return report
    except ChunkInputError:
        report["status"] = "refused_empty_or_too_large"
        return report
    report["document_created"] = created
    report["status"] = "stored" if created else "unchanged"
    if created:
        report["ingest"] = ingest_pending(source_id=source.pk)
    return report
