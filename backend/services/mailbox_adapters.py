"""P20-A2-T3/T4: one interface for every mailbox provider.

An adapter takes a GmailAccount row and sends (or reads, or checks) with it.
    send(OutMessage) -> SendResult      never raises, never returns a secret
    fetch(limit)     -> list            read is not built yet: empty list
    health()         -> dict            {"ok": bool, "detail": short label}

Secrets come from mailbox.get_secret() (decrypted only here, at send time).
Errors are reduced to a class name (and AWS code); a message can hold an address
or a secret, so it is never logged or returned.

Secret formats (JSON text in the encrypted field):
    gmail_oauth            authorized-user JSON. No secret: old file-token path.
    gmail_service_account  service-account key JSON. Needs Workspace domain-wide
                           delegation (owner action). Scope: gmail.send only.
    smtp                   {"host","port","username","password","security"}
                           security is starttls (default), ssl or none.
    ses                    none. Uses the AWS role of the server.

Callers write the EmailLog row. These adapters do not.
"""
import json
import logging
from dataclasses import dataclass
from email.utils import formataddr

logger = logging.getLogger(__name__)

GMAIL_SEND_SCOPE = "https://www.googleapis.com/auth/gmail.send"  # the only scope we ask for
SMTP_TIMEOUT = 15


@dataclass(frozen=True)
class OutMessage:
    to: str
    subject: str
    body: str
    html_body: str = ""
    reply_to: str = ""


@dataclass(frozen=True)
class SendResult:
    ok: bool
    error: str = ""  # short label only
    message_id: str = ""  # provider message id when the provider gives one


def _label(exc):
    code = ""
    response = getattr(exc, "response", None)
    if isinstance(response, dict):
        code = str((response.get("Error") or {}).get("Code") or "")[:80]
    return type(exc).__name__ + (f" code={code}" if code else "")


def _one_line(*values):
    """Refuse header injection: no line breaks in any header value."""
    for v in values:
        if v and ("\r" in v or "\n" in v):
            raise ValueError("line break in header value")


def _check(msg, mailbox):
    _one_line(msg.to, msg.subject, msg.reply_to, mailbox.email, mailbox.display_name)
    if not msg.to or "@" not in msg.to:
        raise ValueError("bad recipient")


def _from_header(mailbox):
    return formataddr((mailbox.display_name, mailbox.email)) if mailbox.display_name else mailbox.email


def _json_secret(mailbox):
    raw = mailbox.get_secret()
    if raw is None:
        return None
    data = json.loads(raw)
    if not isinstance(data, dict):
        raise ValueError("secret is not a JSON object")
    return data


class MailboxAdapter:
    provider = ""

    def __init__(self, mailbox, **fakes):
        self.mailbox = mailbox
        self._fakes = fakes  # test doubles only; production passes nothing

    def send(self, msg):
        try:
            _check(msg, self.mailbox)
            message_id = self._send(msg)
            return SendResult(True, message_id=str(message_id or "")[:200])
        except Exception as exc:
            label = _label(exc)
            logger.warning("Mailbox %s send failed: %s", self.mailbox.pk, label)
            return SendResult(False, label)

    def fetch(self, limit=20):
        return []

    def health(self):
        try:
            self._probe()
            return {"ok": True, "detail": "ok"}
        except Exception as exc:
            return {"ok": False, "detail": _label(exc)}

    def _send(self, msg):
        raise NotImplementedError

    def _probe(self):
        raise NotImplementedError


class _GmailBase(MailboxAdapter):
    """Gmail API send. Reuses GmailEmailService (message building, refresh)."""

    def _credentials(self, info):
        raise NotImplementedError

    def _service(self):
        info = _json_secret(self.mailbox)
        creds = self._fakes["credentials_factory"](info) if "credentials_factory" in self._fakes \
            else (self._credentials(info) if info is not None else None)
        factory = self._fakes.get("service_factory")
        if factory:
            return factory(creds, _from_header(self.mailbox))
        from services.email_service import GmailEmailService

        if creds is None:  # no secret stored: the old file-token path
            return GmailEmailService()
        return GmailEmailService(credentials=creds, sender_email=_from_header(self.mailbox))

    def _send(self, msg):
        svc = self._service()
        ok = svc.send_email(
            to=msg.to, subject=msg.subject, body=msg.body,
            html_body=msg.html_body or None, reply_to=msg.reply_to or None,
        )
        if not ok:
            raise RuntimeError("gmail send returned False")
        return getattr(svc, "last_message_id", "")

    def health(self):
        """gmail.send cannot call getProfile, so check that the token refreshes.

        No stored secret (old file-token path): nothing to refresh, so "unknown (scope)".
        ok is None for unknown; the pool treats None as not unhealthy.
        """
        try:
            info = _json_secret(self.mailbox)
            if info is None and "credentials_factory" not in self._fakes:
                return {"ok": None, "detail": "unknown (scope)"}
            creds = self._fakes["credentials_factory"](info) if "credentials_factory" in self._fakes \
                else self._credentials(info)
            refresh = self._fakes.get("refresh") or self._refresh
            refresh(creds)
            return {"ok": True, "detail": "token refresh ok"}
        except Exception as exc:
            return {"ok": False, "detail": _label(exc)}

    @staticmethod
    def _refresh(creds):
        from google.auth.transport.requests import Request

        creds.refresh(Request())


class GmailOAuthAdapter(_GmailBase):
    provider = "gmail_oauth"

    def _credentials(self, info):
        from google.oauth2.credentials import Credentials

        return Credentials.from_authorized_user_info(info, [GMAIL_SEND_SCOPE])


class GmailServiceAccountAdapter(_GmailBase):
    """Domain-wide delegation: acts as mailbox.email. Owner must grant it in Workspace admin."""

    provider = "gmail_service_account"

    def _credentials(self, info):
        from google.oauth2 import service_account

        return service_account.Credentials.from_service_account_info(
            info, scopes=[GMAIL_SEND_SCOPE], subject=self.mailbox.email
        )

    def _service(self):
        if _json_secret(self.mailbox) is None and "credentials_factory" not in self._fakes:
            raise ValueError("service account key is not set")
        return super()._service()


class SmtpAdapter(MailboxAdapter):
    provider = "smtp"

    def _connection(self):
        cfg = _json_secret(self.mailbox)
        if not cfg or not cfg.get("host"):
            raise ValueError("smtp settings are not set")
        security = cfg.get("security", "starttls")
        if security not in ("starttls", "ssl", "none"):
            raise ValueError("bad smtp security value")
        kwargs = dict(
            host=cfg["host"], port=int(cfg.get("port") or (465 if security == "ssl" else 587)),
            username=cfg.get("username", ""), password=cfg.get("password", ""),
            use_tls=security == "starttls", use_ssl=security == "ssl",
            timeout=SMTP_TIMEOUT, fail_silently=False,
        )
        factory = self._fakes.get("connection_factory")
        if factory:
            return factory(**kwargs)
        from django.core.mail import get_connection

        return get_connection("django.core.mail.backends.smtp.EmailBackend", **kwargs)

    def _send(self, msg):
        from django.core.mail import EmailMultiAlternatives

        conn = self._connection()
        mail = EmailMultiAlternatives(
            msg.subject, msg.body or msg.html_body, _from_header(self.mailbox), [msg.to],
            reply_to=[msg.reply_to or self.mailbox.reply_to] if (msg.reply_to or self.mailbox.reply_to) else None,
            connection=conn,
        )
        if msg.html_body:
            mail.attach_alternative(msg.html_body, "text/html")
        if mail.send(fail_silently=False) != 1:
            raise RuntimeError("smtp send returned 0")

    def _probe(self):
        conn = self._connection()
        try:
            conn.open()
        finally:
            conn.close()


class SesAdapter(MailboxAdapter):
    """Wraps the existing SES backend (services.ses_email_backend)."""

    provider = "ses"

    def _backend(self):
        factory = self._fakes.get("backend_factory")
        if factory:
            return factory()
        from services.ses_email_backend import SESEmailBackend

        backend = SESEmailBackend(fail_silently=False)
        backend.write_log_rows = False  # the caller writes the one EmailLog row
        return backend

    def _send(self, msg):
        from django.core.mail import EmailMultiAlternatives

        mail = EmailMultiAlternatives(
            msg.subject, msg.body or msg.html_body, _from_header(self.mailbox), [msg.to],
            connection=self._backend(),
        )
        if msg.html_body:
            mail.attach_alternative(msg.html_body, "text/html")
        if mail.send(fail_silently=False) != 1:
            raise RuntimeError("ses send returned 0")

    def _probe(self):
        self._backend().client.get_send_quota()


ADAPTERS = {
    cls.provider: cls
    for cls in (GmailOAuthAdapter, GmailServiceAccountAdapter, SmtpAdapter, SesAdapter)
}


def get_adapter(mailbox, **fakes):
    """Adapter for the mailbox provider. Raises KeyError for an unknown provider."""
    return ADAPTERS[mailbox.provider](mailbox, **fakes)
