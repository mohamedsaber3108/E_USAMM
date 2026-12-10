"""P15-S2-T01: fetch the page of a knowledge source and store it as a document.

Staff job only. Order of checks, each before the next step runs:
  1. flag kb.url_fetch (default OFF): off means no network call at all.
  2. rights: ingestion_allowed(source). metadata_only, unreviewed and revoked sources
     are refused before any network call. The reviewed use level is the terms check.
  3. interval: a source fetched less than KB_URL_MIN_REFETCH_HOURS ago (default 24) is
     skipped with no network call. After that a conditional GET is sent (ETag and
     Last-Modified kept on the source), so an unchanged page costs one 304.
  4. address: http or https only. The host is resolved ONCE per hop, every address must be
     public (no loopback, private, link-local or reserved), and the connection then goes to
     that exact checked address (pinned). The Host header and the TLS server name stay the
     real host name, so certificates are still verified. Same on every redirect hop, and for
     robots.txt. A second DNS answer can therefore never be used.
  5. robots.txt of the host must allow our user agent for that path.
  6. type: HTML or plain text. PDF is refused (pdf_unsupported): no PDF reader library is
     approved yet (DEPENDENCIES rule), so it is not guessed.
Then the text is saved with add_text() (same hash = same document, nothing new) and
chunked with the normal job. A changed page makes a new document, and
SourceDocument.save() writes the content_changed alert.

The last refused or failed fetch is kept on the source (last_fetch_error, a short code), and
cleared by the next good fetch. Counts and codes only in reports and logs, never page text.
No AI call here.
"""

import http.client
import ipaddress
import logging
import re
import socket
from html.parser import HTMLParser
from urllib.parse import urljoin, urlparse
from urllib.robotparser import RobotFileParser

from django.conf import settings
from django.utils import timezone

from api.admin_ai.flags import is_enabled
from api.knowledge.models import KnowledgeSource, RightsError, ingestion_allowed

logger = logging.getLogger(__name__)

FLAG = "kb.url_fetch"
USER_AGENT = "USAMBot/1.0 (+knowledge ingestion; staff-run)"
TIMEOUT = 15
MAX_BYTES = 2_000_000
MAX_REDIRECTS = 3
TEXT_TYPES = ("text/html", "application/xhtml+xml", "text/plain")
DEFAULT_MIN_REFETCH_HOURS = 24
ERROR_MAX = 100


class FetchRefused(Exception):
    """A fetch was not made or not used. .code is a short reason, never page text."""

    def __init__(self, code):
        super().__init__(code)
        self.code = code


class NotModified(Exception):
    """The server answered 304: the stored copy is still current."""


def min_refetch_hours():
    """Setting KB_URL_MIN_REFETCH_HOURS (default 24); a bad or negative value gives the default."""
    try:
        val = float(getattr(settings, "KB_URL_MIN_REFETCH_HOURS", DEFAULT_MIN_REFETCH_HOURS))
    except (TypeError, ValueError):
        return DEFAULT_MIN_REFETCH_HOURS
    return val if val >= 0 else DEFAULT_MIN_REFETCH_HOURS


def _check_url(url):
    """Resolve the host once and check every address. Returns (parsed url, ip to connect to)."""
    p = urlparse(url or "")
    if p.scheme not in ("http", "https") or not p.hostname:
        raise FetchRefused("bad_url")
    try:
        port = p.port or (443 if p.scheme == "https" else 80)
        infos = socket.getaddrinfo(p.hostname, port)
    except (OSError, ValueError):
        raise FetchRefused("dns_failed")
    chosen = None
    for info in infos:
        ip = ipaddress.ip_address(info[4][0].split("%")[0])
        if ip.version == 6 and ip.ipv4_mapped is not None:
            ip = ip.ipv4_mapped  # ::ffff:10.0.0.1 is the private address 10.0.0.1
        if not ip.is_global:
            raise FetchRefused("address_not_public")
        if chosen is None:
            chosen = str(ip)
    if chosen is None:
        raise FetchRefused("dns_failed")
    return p, chosen


class _PinnedHTTP(http.client.HTTPConnection):
    """Connects to a fixed, already checked address. Host header stays the host name."""

    def __init__(self, host, port, ip, timeout):
        super().__init__(host, port, timeout=timeout)
        self._ip = ip

    def connect(self):
        self.sock = socket.create_connection((self._ip, self.port), self.timeout)


class _PinnedHTTPS(http.client.HTTPSConnection):
    """As _PinnedHTTP, with TLS: the server name and certificate check use the host name."""

    def __init__(self, host, port, ip, timeout):
        super().__init__(host, port, timeout=timeout)
        self._ip = ip

    def connect(self):
        sock = socket.create_connection((self._ip, self.port), self.timeout)
        self.sock = self._context.wrap_socket(sock, server_hostname=self.host)


def _raw_get(url, ip, extra_headers=None):
    """One GET to the pinned ip, no redirect following.

    Returns (status, content_type, body bytes, location, headers dict with lower-case keys).
    """
    p = urlparse(url)
    port = p.port or (443 if p.scheme == "https" else 80)
    cls = _PinnedHTTPS if p.scheme == "https" else _PinnedHTTP
    conn = cls(p.hostname, port, ip, TIMEOUT)
    path = (p.path or "/") + (f"?{p.query}" if p.query else "")
    headers = {"User-Agent": USER_AGENT, "Accept": "text/html,text/plain"}
    headers.update(extra_headers or {})
    try:
        conn.request("GET", path, headers=headers)
        r = conn.getresponse()
        body = r.read(MAX_BYTES + 1)
        hdrs = {k.lower(): v for k, v in r.getheaders()}
        return r.status, hdrs.get("content-type", ""), body, hdrs.get("location"), hdrs
    except (http.client.HTTPException, OSError):
        raise FetchRefused("network_error")
    finally:
        conn.close()


def _get(url, extra_headers=None):
    """GET with checked, pinned hops. Returns (status, content_type, body, headers).

    extra_headers go to the first hop only (never to a redirect target).
    """
    for hop in range(MAX_REDIRECTS + 1):
        _p, ip = _check_url(url)
        status, ctype, body, location, hdrs = _raw_get(url, ip, extra_headers if hop == 0 else None)
        if status in (301, 302, 303, 307, 308) and location:
            url = urljoin(url, location)
            continue
        return status, ctype, body, hdrs
    raise FetchRefused("too_many_redirects")


def _robots_allow(url):
    p = urlparse(url)
    robots_url = f"{p.scheme}://{p.netloc}/robots.txt"
    status, _ctype, body, _h = _get(robots_url)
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


def fetch_text(url, etag="", last_modified=""):
    """(title, text, response headers) for a public page that robots.txt allows.

    Raises FetchRefused, or NotModified (304) when etag or last_modified still match.
    """
    _robots_allow(url)
    cond = {}
    if etag:
        cond["If-None-Match"] = etag
    if last_modified:
        cond["If-Modified-Since"] = last_modified
    status, ctype, body, hdrs = _get(url, cond)
    if status == 304:
        raise NotModified()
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
        return "", raw.strip(), hdrs
    title, text = html_to_text(raw)
    return title, text, hdrs


def record_error(source_id, code):
    """Keep the short code of the last failed or refused fetch on the source."""
    KnowledgeSource.objects.filter(pk=source_id).update(
        last_fetch_error=str(code)[:ERROR_MAX], last_fetch_error_at=timezone.now(),
    )


def _record_ok(source_id, **extra):
    KnowledgeSource.objects.filter(pk=source_id).update(
        last_fetched_at=timezone.now(), last_fetch_error="", last_fetch_error_at=None, **extra,
    )


def fetch_source(source):
    """Fetch source.url, store it, chunk it. Returns a counts-only report with a status code."""
    from datetime import timedelta

    from services.kb_chunker import ChunkInputError
    from services.kb_ingest import add_text, ingest_pending

    report = {"source": source.pk, "status": "", "document_created": False}
    if not is_enabled(FLAG):
        report["status"] = "flag_off"
        return report

    def refuse(code):
        report["status"] = f"refused_{code}"
        record_error(source.pk, report["status"])
        return report

    if not ingestion_allowed(source):  # rights first, before any network call
        return refuse("rights")
    if not source.is_active or not source.url:
        return refuse("no_url" if source.is_active else "inactive")
    # A failed try also waits out the interval, so a broken page is not hit on every run.
    last_try = max(filter(None, [source.last_fetched_at, source.last_fetch_error_at]), default=None)
    if last_try and timezone.now() - last_try < timedelta(hours=min_refetch_hours()):
        report["status"] = "skipped_recent"  # no network call, no state change
        return report
    have_copy = source.documents.filter(is_active=True).exists()
    try:
        title, text, hdrs = fetch_text(
            source.url,
            etag=source.fetch_etag if have_copy else "",
            last_modified=source.fetch_last_modified if have_copy else "",
        )
        doc, created = add_text(source, text, title=title or source.title)
    except NotModified:
        _record_ok(source.pk)
        report["status"] = "unchanged"
        return report
    except FetchRefused as e:
        return refuse(e.code)
    except RightsError:
        return refuse("rights")
    except ChunkInputError:
        return refuse("empty_or_too_large")
    _record_ok(
        source.pk,
        fetch_etag=(hdrs.get("etag") or "")[:300],
        fetch_last_modified=(hdrs.get("last-modified") or "")[:100],
    )
    report["document_created"] = created
    report["status"] = "stored" if created else "unchanged"
    if created:
        report["ingest"] = ingest_pending(source_id=source.pk)
    return report
