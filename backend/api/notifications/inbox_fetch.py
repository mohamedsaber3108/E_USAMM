"""C5a (A4-T1, T3): read a mailbox, strip quoted text, store the messages.

IMAP is the default read path (imapclient). The Gmail API path is built but stays behind
INBOX_GMAIL_READ_ENABLED (owner approval OA-14). Nothing here sends mail.

IMAP settings come from the mailbox secret (JSON keys imap_host, imap_port, imap_username,
imap_password, imap_security: ssl or starttls) or, for a missing key, from the env names
IMAP_HOST, IMAP_PORT, IMAP_USER, IMAP_PASSWORD. No credential is in code.

Logging: counts and the mailbox id only. Never an address, a subject or a body.
"""
import json
import logging
import os
from dataclasses import dataclass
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
MAX_RAW = 2_000_000  # bytes; a larger mail is skipped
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


def strip_quotes(text):
    """Reply text without quoted history and signature. Empty input gives empty output."""
    if not text:
        return ""
    from email_reply_parser import EmailReplyParser

    return EmailReplyParser.parse_reply(text).strip()[:MAX_BODY]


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
    port = secret.get("imap_port") or os.environ.get("IMAP_PORT") or 993
    return {
        "host": host,
        "port": int(port),
        "username": secret.get("imap_username") or os.environ.get("IMAP_USER", "") or mailbox.email,
        "password": secret.get("imap_password") or os.environ.get("IMAP_PASSWORD", ""),
        "security": secret.get("imap_security") or "ssl",
    }


def _text_of(msg):
    part = msg.get_body(preferencelist=("plain",))
    if part is not None:
        return part.get_content()
    html = msg.get_body(preferencelist=("html",))
    if html is not None:  # no plain part: crude tag removal, enough for a reply preview
        import re

        return re.sub(r"<[^>]+>", " ", html.get_content())
    return ""


def parse_raw(raw_bytes):
    """One RFC822 mail to RawMail. Returns None when it has no Message-ID or sender."""
    if len(raw_bytes) > MAX_RAW:
        return None
    msg = message_from_bytes(raw_bytes, policy=policy.default)
    message_id = (msg.get("Message-ID") or "").strip()
    sender = parseaddr(str(msg.get("From") or ""))[1].strip().lower()
    if not message_id or not sender:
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
    )


def fetch_imap(mailbox, limit=20, client_factory=None):
    """Newest `limit` mails of INBOX, read-only (does not mark them seen)."""
    cfg = imap_settings(mailbox)
    if not cfg["password"]:
        raise InboxReadError("imap password is not set")
    if client_factory is None:
        from imapclient import IMAPClient as client_factory  # lazy: only the real path needs it
    out = []
    client = client_factory(cfg["host"], port=cfg["port"], ssl=cfg["security"] == "ssl", timeout=IMAP_TIMEOUT)
    try:
        if cfg["security"] == "starttls":
            client.starttls()
        client.login(cfg["username"], cfg["password"])
        client.select_folder("INBOX", readonly=True)
        ids = sorted(client.search(["ALL"]))[-max(1, int(limit)):]
        data = client.fetch(ids, ["RFC822"]) if ids else {}
        for uid in ids:
            body = (data.get(uid) or {}).get(b"RFC822")
            parsed = parse_raw(body) if body else None
            if parsed:
                out.append(parsed)
    except InboxReadError:
        raise
    except Exception as exc:  # a message can hold an address: keep the class name only
        raise InboxReadError(type(exc).__name__) from None
    finally:
        try:
            client.logout()
        except Exception:
            pass
    return out


def fetch_gmail(mailbox, limit=20, service=None):
    """Gmail API read. Off unless INBOX_GMAIL_READ_ENABLED (owner approval OA-14)."""
    if not getattr(settings, "INBOX_GMAIL_READ_ENABLED", False):
        raise InboxReadError("gmail read is off")
    if service is None:
        service = _gmail_service(mailbox)
    try:
        listing = service.users().messages().list(userId="me", maxResults=int(limit), labelIds=["INBOX"]).execute()
        out = []
        for ref in listing.get("messages", []):
            full = service.users().messages().get(userId="me", id=ref["id"], format="raw").execute()
            import base64

            parsed = parse_raw(base64.urlsafe_b64decode(full["raw"] + "=="))
            if parsed:
                out.append(parsed)
        return out
    except InboxReadError:
        raise
    except Exception as exc:
        raise InboxReadError(type(exc).__name__) from None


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
    """Pick the read path for the mailbox provider."""
    if mailbox.provider in ("gmail_oauth", "gmail_service_account"):
        return fetch_gmail(mailbox, limit, **fakes)
    return fetch_imap(mailbox, limit, **fakes)


def store(mailbox, mails):
    """Save mails not seen before. Returns {"new": n, "linked": n, "skipped": n}."""
    counts = {"new": 0, "linked": 0, "skipped": 0}
    for mail in mails:
        if InboxMessage.objects.filter(mailbox=mailbox, external_id=mail.external_id).exists():
            counts["skipped"] += 1
            continue
        user, state = link_user(mail.sender)
        try:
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
        counts["new"] += 1
        counts["linked"] += 1 if user else 0
    logger.info("inbox sync mailbox=%s new=%s linked=%s skipped=%s",
                mailbox.pk, counts["new"], counts["linked"], counts["skipped"])
    return counts


def sync_mailbox(mailbox, limit=20, **fakes):
    return store(mailbox, read_mailbox(mailbox, limit, **fakes))
