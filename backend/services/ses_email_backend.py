import boto3
import logging
from django.conf import settings
from django.core.mail.backends.base import BaseEmailBackend

logger = logging.getLogger(__name__)


class SESEmailBackend(BaseEmailBackend):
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

                self.client.send_email(
                    Source=from_email,
                    Destination={"ToAddresses": list(msg.to)},
                    Message={
                        "Subject": {"Data": msg.subject, "Charset": "UTF-8"},
                        "Body": body,
                    },
                )
                sent += 1
            except Exception as e:
                logger.error(f"SES email failed: {e}")
                if not self.fail_silently:
                    raise
        return sent
