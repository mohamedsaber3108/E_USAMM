from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from django_rq import job


@job("default")
def send_email_in_background(
    subject, html_body, recipient_list, from_email=None, plain_body=None
):
    msg = EmailMultiAlternatives(
        subject=subject,
        body=plain_body or "",
        from_email=from_email or settings.DEFAULT_FROM_EMAIL,
        to=(
            recipient_list
            if isinstance(recipient_list, (list, tuple))
            else [recipient_list]
        ),
    )
    if html_body:
        msg.attach_alternative(html_body, "text/html")
    return msg.send(fail_silently=False)
