import boto3
import logging
from django.conf import settings
from django.core.mail.backends.base import BaseEmailBackend

logger = logging.getLogger(__name__)

# EmailLog.template_id of every row this backend writes. The failure monitor counts them.
SES_BACKEND_TAG = "ses_backend"


def _error_label(exc):
    """Exception class plus the AWS error code (for example UnrecognizedClientException).

    Never the message: it can hold an address or request details.
    """
    code = ""
    response = getattr(exc, "response", None)
    if isinstance(response, dict):
        code = str((response.get("Error") or {}).get("Code") or "")[:80]
    return f"{type(exc).__name__}" + (f" code={code}" if code else "")


def _log_row(msg, ok, label=""):
    """Write one EmailLog row for one SES send. Never raises."""
    try:
        from django.utils import timezone

        from api.notifications.models import EmailLog

        EmailLog.objects.create(
            email_type="transactional",
            subject=(msg.subject or "")[:200],
            recipient_email=(list(msg.to) or [""])[0][:254],
            template_id=SES_BACKEND_TAG,
            status="sent" if ok else "failed",
            sent_at=timezone.now() if ok else None,
            error_message="" if ok else label[:200],
        )
    except Exception as exc:  # a log row must never break a send
        logger.warning("EmailLog row not written for SES send: %s", type(exc).__name__)


class SESEmailBackend(BaseEmailBackend):
    # False when a caller with its own retry loop writes the one final EmailLog row.
    write_log_rows = True

    def __init__(self, fail_silently=False, **kwargs):
        super().__init__(fail_silently=fail_silently)
        region = getattr(settings, "AWS_SES_REGION", None) or getattr(settings, "AWS_REGION", "us-east-2")
        self.client = boto3.client("ses", region_name=region)

    def send_messages(self, email_messages):
        sent = 0
        for msg in email_messages:
            try:
                from_email = msg.from_email or settings.DEFAULT_FROM_EMAIL
                body = {"Text": {"Data": msg.body, "Charset": "UTF-8"}}
                if hasattr(msg, "alternatives"):
                    for content, mimetype in msg.alternatives:
                        if mimetype == "text/html":
                            body["Html"] = {"Data": content, "Charset": "UTF-8"}
                            break

                if "List-Unsubscribe" in (getattr(msg, "extra_headers", None) or {}):
                    # The simple SES call cannot carry custom headers (RFC 8058), so send raw MIME.
                    self.client.send_raw_email(
                        Source=from_email,
                        Destinations=list(msg.to),
                        RawMessage={"Data": msg.message().as_bytes()},
                    )
                else:
                    self.client.send_email(
                        Source=from_email,
                        Destination={"ToAddresses": list(msg.to)},
                        Message={
                            "Subject": {"Data": msg.subject, "Charset": "UTF-8"},
                            "Body": body,
                        },
                    )
                sent += 1
                if self.write_log_rows:
                    _log_row(msg, True)
            except Exception as e:
                label = _error_label(e)
                logger.error("SES email failed: %s", label)
                if self.write_log_rows:
                    _log_row(msg, False, label)
                if not self.fail_silently:
                    raise
        return sent
