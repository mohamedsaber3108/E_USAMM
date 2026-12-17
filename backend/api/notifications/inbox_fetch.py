"""C5a (A4-T1, T3): read a mailbox, strip quoted text, store the messages.

IMAP is the default read path (imapclient). The Gmail API path is built but stays behind
INBOX_GMAIL_READ_ENABLED (owner approval OA-14). Nothing here sends mail.

IMAP settings come from the mailbox secret (JSON keys imap_host, imap_port, imap_username,
imap_password, imap_security: ssl or starttls, nothing else) or, for a missing key, from the env
names IMAP_HOST, IMAP_PORT, IMAP_USER, IMAP_PASSWORD. No credential is in code. Plain IMAP is refused.

Logging: counts, the mailbox id and a position number only. Never an address, a subject or a body.
Any failure while reading becomes InboxReadError with the exception class name only.
"""
import base64
import json
import logging
import os
import re
import ssl
from dataclasses import dataclass, field
from datetime import timezone as dt_timezone
from email import message_from_bytes, policy
from email.utils import parseaddr, parsedate_to_datetime

from django.conf import settings
from django.db import IntegrityError, transaction
from django.utils import timezone

from .inbox_link import link_user
from .models_inbox import InboxMessage, InboxThread

logger = logging.getLogger(__name__)

IMAP_TIMEOUT = 20
MAX_BODY = 20000
MAX_STRIP_INPUT = 100000  # characters handed to the reply parser
MAX_RAW = 2_000_000  # bytes; a larger mail is skipped
SECURITY_MODES = ("ssl", "starttls")
GMAIL_READ_SCOPE = "https://www.googleapis.com/auth/gmail.readonly"


class InboxReadError(Exception):
    """Short label only. Never carries an address or a secret."""


@dataclass(frozen=True)
class RawMail:
    external_id: str
    thread_key: str
    sender: str
    subject: str
    body: str
    received_at: object
    verified: bool = False  # receiving server saw dkim=pass or spf=pass for the From domain


@dataclass
class FetchResult:
    mails: list = field(default_factory=list)
    skipped: int = 0  # oversize, automated, bounce, unreadable


def strip_quotes(text):
    """Reply text without quoted history and signature. Empty input gives empty output."""
    if not text:
        return ""
    from email_reply_parser import EmailReplyParser

    return EmailReplyParser.parse_reply(text[:MAX_STRIP_INPUT]).strip()[:MAX_BODY]


def imap_settings(mailbox):
    secret = {}
    raw = mailbox.get_secret()
    if raw:
        try:
            data = json.loads(raw)
            secret = data if isinstance(data, dict) else {}
        except ValueError:
            secret = {}
    host = secret.get("imap_host") or os.environ.get("IMAP_HOST", "")
    if not host:
        raise InboxReadError("imap host is not set")
    security = secret.get("imap_security") or "ssl"
    if security not in SECURITY_MODES:
        raise InboxReadError("imap security must be ssl or starttls")
    port = secret.get("imap_port")
    if port in (None, ""):
        port = os.environ.get("IMAP_PORT") or 993
    port = int(port)
    if not 1 <= port <= 65535:
        raise InboxReadError("imap port is out of range")
    return {
        "host": host,
        "port": port,
        "username": secret.get("imap_username") or os.environ.get("IMAP_USER", "") or mailbox.email,
        "password": secret.get("imap_password") or os.environ.get("IMAP_PASSWORD", ""),
        "security": security,
    }


def _text_of(msg):
    part = msg.get_body(preferencelist=("plain",))
    if part is not None:
        return part.get_content()
    html = msg.get_body(preferencelist=("html",))
    if html is not None:  # no plain part: crude tag removal, enough for a reply preview
        return re.sub(r"<[^>]+>", " ", html.get_content())
    return ""


def _domain(address):
    return address.rsplit("@", 1)[-1].strip().lower().rstrip(">") if "@" in address else ""


def _aligned(found, sender_domain):
    found = found.strip().strip(";").lower().rstrip(">")
    found = found.rsplit("@", 1)[-1]
    return bool(found) and (found == sender_domain or found.endswith("." + sender_domain)
                            or sender_domain.endswith("." + found))


def sender_verified(msg, sender):
    """True when an Authentication-Results header shows dkim=pass or spf=pass for the From domain.

    shortcut: any Authentication-Results header counts. It is only as honest as the receiving
    server: it must strip those headers from outside mail (Gmail and SES inbound do). Pin the
    authserv-id here if the mailbox host does not.
    """
    domain = _domain(sender)
    if not domain:
        return False
    for header in msg.get_all("Authentication-Results") or []:
        text = str(header).lower()
        for method, prop in (("dkim", "header.d"), ("spf", "smtp.mailfrom")):
            if re.search(rf"\b{method}=pass\b", text):
                for m in re.finditer(rf"{re.escape(prop)}=([^\s;]+)", text):
                    if _aligned(m.group(1), domain):
                        return True
    return False


def _is_automated(msg, sender):
    auto = str(msg.get("Auto-Submitted") or "").strip().lower()
    if auto and auto != "no":
        return True
    if str(msg.get("Precedence") or "").strip().lower() in ("bulk", "junk", "list"):
        return True
    if str(msg.get("Return-Path") or "").strip() == "<>":
        return True
    if msg.get_content_type() == "multipart/report":
        return True
    return sender.split("@", 1)[0] in ("mailer-daemon", "postmaster")


def parse_raw(raw_bytes):
    """One RFC822 mail to RawMail. Returns None for no Message-ID or sender, oversize, or automated mail."""
    if len(raw_bytes) > MAX_RAW:
        return None
    msg = message_from_bytes(raw_bytes, policy=policy.default)
    message_id = (msg.get("Message-ID") or "").strip()
    sender = parseaddr(str(msg.get("From") or ""))[1].strip().lower()
    if not message_id or not sender or _is_automated(msg, sender):
        return None
    refs = str(msg.get("References") or "").split()
    root = refs[0] if refs else (str(msg.get("In-Reply-To") or "").strip() or message_id)
    try:
        received = parsedate_to_datetime(str(msg.get("Date")))
        if received.tzinfo is None:
            received = received.replace(tzinfo=dt_timezone.utc)
    except (TypeError, ValueError):
        received = timezone.now()
    return RawMail(
        external_id=message_id[:200], thread_key=root[:200], sender=sender,
        subject=str(msg.get("Subject") or "")[:300], body=_text_of(msg), received_at=received,
        verified=sender_verified(msg, sender),
    )


def _parse_safely(raw_bytes, mailbox, position, result):
    """parse_raw that never raises: a bad mail is counted as skipped and logged by position."""
    try:
        parsed = parse_raw(raw_bytes)
    except Exception as exc:
        logger.warning("inbox mailbox=%s item=%s unreadable: %s", mailbox.pk, position, type(exc).__name__)
        parsed = None
    if parsed:
        result.mails.append(parsed)
    else:
        result.skipped += 1


def fetch_imap(mailbox, limit=20, client_factory=None):
    """Newest `limit` mails of INBOX, read-only (does not mark them seen). Returns FetchResult."""
    result = FetchResult()
    client = None
    try:
        cfg = imap_settings(mailbox)  # refuses plain IMAP before any connection
        if not cfg["password"]:
            raise InboxReadError("imap password is not set")
        if client_factory is None:
            from imapclient import IMAPClient as client_factory  # lazy: only the real path needs it
        context = ssl.create_default_context()
        client = client_factory(cfg["host"], port=cfg["port"], ssl=cfg["security"] == "ssl",
                                ssl_context=context, timeout=IMAP_TIMEOUT)
        if cfg["security"] == "starttls":
            client.starttls(ssl_context=context)
        client.login(cfg["username"], cfg["password"])
        client.select_folder("INBOX", readonly=True)
        ids = sorted(client.search(["ALL"]))[-max(1, int(limit)):]
        sizes = client.fetch(ids, ["RFC822.SIZE"]) if ids else {}
        small = []
        for uid in ids:
            size = (sizes.get(uid) or {}).get(b"RFC822.SIZE")
            if isinstance(size, int) and size <= MAX_RAW:
                small.append(uid)
            else:
                result.skipped += 1  # too big, or no size given: never download it
        data = client.fetch(small, ["BODY.PEEK[]"]) if small else {}
        for uid in small:
            body = (data.get(uid) or {}).get(b"BODY[]")
            if body:
                _parse_safely(body, mailbox, uid, result)
            else:
                result.skipped += 1
    except InboxReadError:
        raise
    except Exception as exc:  # a message can hold an address: keep the class name only
        raise InboxReadError(type(exc).__name__) from None
    finally:
        if client is not None:
            try:
                client.logout()
            except Exception:
                pass
    return result


def fetch_gmail(mailbox, limit=20, service=None):
    """Gmail API read. Off unless INBOX_GMAIL_READ_ENABLED (owner approval OA-14)."""
    if not getattr(settings, "INBOX_GMAIL_READ_ENABLED", False):
        raise InboxReadError("gmail read is off")
    result = FetchResult()
    try:
        if service is None:
            service = _gmail_service(mailbox)
        listing = service.users().messages().list(userId="me", maxResults=int(limit), labelIds=["INBOX"]).execute()
        for position, ref in enumerate(listing.get("messages", [])):
            try:
                full = service.users().messages().get(userId="me", id=ref["id"], format="raw").execute()
                encoded = full["raw"]
                if len(encoded) > MAX_RAW * 4 // 3 + 8:
                    result.skipped += 1
                    continue
                _parse_safely(base64.urlsafe_b64decode(encoded + "=="), mailbox, position, result)
            except Exception as exc:
                logger.warning("inbox mailbox=%s item=%s unreadable: %s", mailbox.pk, position, type(exc).__name__)
                result.skipped += 1
    except InboxReadError:
        raise
    except Exception as exc:
        raise InboxReadError(type(exc).__name__) from None
    return result


def _gmail_service(mailbox):
    info = json.loads(mailbox.get_secret() or "null")
    if not isinstance(info, dict):
        raise InboxReadError("gmail secret is not set")
    if mailbox.provider == "gmail_service_account":
        from google.oauth2 import service_account

        creds = service_account.Credentials.from_service_account_info(
            info, scopes=[GMAIL_READ_SCOPE], subject=mailbox.email)
    else:
        from google.oauth2.credentials import Credentials

        creds = Credentials.from_authorized_user_info(info, [GMAIL_READ_SCOPE])
    from googleapiclient.discovery import build

    return build("gmail", "v1", credentials=creds, cache_discovery=False)


def read_mailbox(mailbox, limit=20, **fakes):
    """Pick the read path for the mailbox provider. Returns FetchResult."""
    if mailbox.provider in ("gmail_oauth", "gmail_service_account"):
        return fetch_gmail(mailbox, limit, **fakes)
    return fetch_imap(mailbox, limit, **fakes)


def store(mailbox, mails, skipped=0):
    """Save mails not seen before. Returns {"new": n, "linked": n, "skipped": n}.

    One bad mail never stops the run: it is counted as skipped and logged by position only.
    """
    counts = {"new": 0, "linked": 0, "skipped": skipped}
    for position, mail in enumerate(mails):
        try:
            if InboxMessage.objects.filter(mailbox=mailbox, external_id=mail.external_id).exists():
                counts["skipped"] += 1
                continue
            user, state = link_user(mail.sender, verified=mail.verified)
            with transaction.atomic():
                thread, _ = InboxThread.objects.get_or_create(
                    mailbox=mailbox, thread_key=mail.thread_key, defaults={"subject": mail.subject})
                InboxMessage.objects.create(
                    thread=thread, mailbox=mailbox, external_id=mail.external_id,
                    sender_email=mail.sender, subject=mail.subject, body_text=strip_quotes(mail.body),
                    received_at=mail.received_at, user=user, link_state=state,
                )
                if not thread.last_message_at or mail.received_at > thread.last_message_at:
                    thread.last_message_at = mail.received_at
                    thread.save(update_fields=["last_message_at"])
        except IntegrityError:  # another run stored it first
            counts["skipped"] += 1
            continue
        except Exception as exc:
            logger.warning("inbox mailbox=%s item=%s not stored: %s", mailbox.pk, position, type(exc).__name__)
            counts["skipped"] += 1
            continue
        counts["new"] += 1
        counts["linked"] += 1 if user else 0
    logger.info("inbox sync mailbox=%s new=%s linked=%s skipped=%s",
                mailbox.pk, counts["new"], counts["linked"], counts["skipped"])
    return counts


def sync_mailbox(mailbox, limit=20, **fakes):
    try:
        result = read_mailbox(mailbox, limit, **fakes)
    except InboxReadError:
        raise
    except Exception as exc:
        raise InboxReadError(type(exc).__name__) from None
    return store(mailbox, result.mails, result.skipped)
