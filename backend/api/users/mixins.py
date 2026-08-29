from django.contrib.auth.tokens import PasswordResetTokenGenerator
from django.utils.http import urlsafe_base64_encode
from django.utils.encoding import force_bytes
import os
from django.template.loader import render_to_string
from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.utils.html import strip_tags
from django.core.mail import EmailMultiAlternatives


class UserOperationsMixin:
    token_generator = PasswordResetTokenGenerator()

    def send_password_reset_link(self, *, base_url=None):
        uid = urlsafe_base64_encode(force_bytes(self.pk))
        token = self.token_generator.make_token(self)

        base = (
            base_url
            or os.getenv("FRONTEND_URL")
            or getattr(settings, "FRONTEND_URL", "")
        ).strip()
        if not base.startswith(("http://", "https://")):
            site_url = getattr(settings, "SITE_URL", "")
            if site_url.startswith(("http://", "https://")):
                base = site_url
            else:
                raise ImproperlyConfigured(
                    "Set FRONTEND_URL (e.g., https://yumi.store) or pass base_url to send_password_reset_link()."
                )

        reset_link = f"{base.rstrip('/')}/reset-password/{uid}/{token}/"

        subject = "Reset your E-USAM password"
        context = {"user": self, "reset_url": reset_link}
        html_body = render_to_string("emails/forget_password.html", context)
        plain_body = strip_tags(html_body)

        msg = EmailMultiAlternatives(
            subject=subject,
            body=plain_body,
            from_email=getattr(settings, "DEFAULT_FROM_EMAIL", None),
            to=[self.email],
        )
        msg.attach_alternative(html_body, "text/html")
        msg.send(fail_silently=False)
        return True
