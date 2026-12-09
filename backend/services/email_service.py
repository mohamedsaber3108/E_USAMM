"""
Gmail OAuth2 Email Service for E-USAM Platform.

This module provides email functionality using Gmail's OAuth2 authentication
instead of traditional SMTP with passwords.

Usage:
    from services.email_service import GmailEmailService

    email_service = GmailEmailService()
    email_service.send_email(
        to='recipient@example.com',
        subject='Test Subject',
        body='Email body content'
    )
"""

import os
import json
import logging
from pathlib import Path
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import Optional, List

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
import base64

logger = logging.getLogger(__name__)

# Gmail API scopes - we need full access to send emails
SCOPES = ["https://www.googleapis.com/auth/gmail.send"]


class GmailEmailService:
    """
    Gmail OAuth2 Email Service.

    Handles authentication and email sending via Gmail API with OAuth2.
    """

    def __init__(self, credentials=None, sender_email=None):
        """Initialize the Gmail email service.

        With no arguments: the old path (env settings, token file, OAuth flow).
        With `credentials` (a mailbox row's own credentials): no file is read or
        written and no OAuth flow runs.
        """
        self.credentials_file = os.getenv(
            "GMAIL_CLIENT_SECRETS_FILE", "gmail_credentials.json"
        )
        self.sender_email = sender_email or os.getenv("GMAIL_SENDER_EMAIL", "career@usamif.com")
        self.token_file = Path(__file__).parent.parent / "gmail_token.json"
        self.credentials: Optional[Credentials] = credentials
        self._injected = credentials is not None
        self.service = None
        if self._injected:
            self.service = build("gmail", "v1", credentials=credentials, cache_discovery=False)
        else:
            self._authenticate()

    def _authenticate(self) -> None:
        """
        Authenticate with Gmail API using OAuth2.

        First tries to use existing token, then falls back to new authorization flow.
        """
        try:
            # Check if we have a valid token
            if self.token_file.exists():
                self.credentials = Credentials.from_authorized_user_file(
                    str(self.token_file), SCOPES
                )
                logger.info("Loaded credentials from token file")

            # If no valid credentials, refresh or get new ones
            if not self.credentials or not self.credentials.valid:
                if (
                    self.credentials
                    and self.credentials.expired
                    and self.credentials.refresh_token
                ):
                    logger.info("Refreshing expired credentials")
                    self.credentials.refresh(Request())
                else:
                    # Need to get new credentials via OAuth flow
                    logger.info("Getting new OAuth2 credentials")
                    credentials_path = (
                        Path(__file__).parent.parent / self.credentials_file
                    )

                    if not credentials_path.exists():
                        raise FileNotFoundError(
                            f"Gmail credentials file not found at {credentials_path}"
                        )

                    flow = InstalledAppFlow.from_client_secrets_file(
                        str(credentials_path), SCOPES
                    )
                    self.credentials = flow.run_local_server(port=0)

                # Save the credentials for future use
                self._save_token()

            # Build the Gmail service
            self.service = build("gmail", "v1", credentials=self.credentials)
            logger.info("Gmail service initialized successfully")

        except Exception as e:
            logger.error(f"Failed to authenticate with Gmail: {e}")
            raise

    def _save_token(self) -> None:
        """Save the OAuth2 token to file for future use."""
        try:
            with open(self.token_file, "w") as token:
                token.write(self.credentials.to_json())
            logger.info(f"Token saved to {self.token_file}")
        except Exception as e:
            logger.warning(f"Failed to save token: {e}")

    def _create_message(
        self,
        to: str,
        subject: str,
        body: str,
        html_body: Optional[str] = None,
        cc: Optional[List[str]] = None,
        bcc: Optional[List[str]] = None,
        reply_to: Optional[str] = None,
        headers: Optional[dict] = None,
    ) -> dict:
        """
        Create a MIME message for Gmail API.

        Args:
            to: Recipient email address
            subject: Email subject
            body: Plain text body
            html_body: Optional HTML body
            cc: Optional list of CC recipients
            bcc: Optional list of BCC recipients
            reply_to: Optional reply-to address

        Returns:
            Dict with 'raw' key containing base64 encoded message
        """
        message = MIMEMultipart("alternative")
        message["To"] = to
        message["From"] = self.sender_email
        message["Subject"] = subject

        if cc:
            message["Cc"] = ", ".join(cc)
        if bcc:
            message["Bcc"] = ", ".join(bcc)
        if reply_to:
            message["Reply-To"] = reply_to
        for name, value in (headers or {}).items():
            message[name] = value

        # Attach plain text version
        message.attach(MIMEText(body, "plain"))

        # Attach HTML version if provided
        if html_body:
            message.attach(MIMEText(html_body, "html"))

        # Encode the message
        raw = base64.urlsafe_b64encode(message.as_bytes()).decode()
        return {"raw": raw}

    def send_email(
        self,
        to: str,
        subject: str,
        body: str,
        html_body: Optional[str] = None,
        cc: Optional[List[str]] = None,
        bcc: Optional[List[str]] = None,
        reply_to: Optional[str] = None,
        headers: Optional[dict] = None,
    ) -> bool:
        """
        Send an email via Gmail API.

        Args:
            to: Recipient email address
            subject: Email subject
            body: Plain text body
            html_body: Optional HTML body
            cc: Optional list of CC recipients
            bcc: Optional list of BCC recipients
            reply_to: Optional reply-to address

        Returns:
            True if email was sent successfully, False otherwise
        """
        try:
            # Refresh credentials if needed
            if self.credentials.expired and getattr(self.credentials, "refresh_token", None):
                self.credentials.refresh(Request())
                if not self._injected:
                    self._save_token()

            # Create the message
            message = self._create_message(
                to=to,
                subject=subject,
                body=body,
                html_body=html_body,
                cc=cc,
                bcc=bcc,
                reply_to=reply_to,
                headers=headers,
            )

            # Send the message
            result = (
                self.service.users()
                .messages()
                .send(userId="me", body=message)
                .execute()
            )

            self.last_message_id = result.get("id", "")
            logger.info(f"Email sent successfully to {to}. Message ID: {result['id']}")
            return True

        except HttpError as e:
            logger.error(f"Gmail API error: {e}")
            return False
        except Exception as e:
            logger.error(f"Failed to send email: {e}")
            return False

    def send_template_email(
        self,
        to: str,
        subject: str,
        template_name: str,
        context: dict,
        cc: Optional[List[str]] = None,
    ) -> bool:
        """
        Send an email using a template.

        Args:
            to: Recipient email address
            subject: Email subject
            template_name: Name of the template file
            context: Dictionary of variables to render in template
            cc: Optional list of CC recipients

        Returns:
            True if email was sent successfully, False otherwise
        """
        # This can be extended to load templates from files
        # For now, we'll use a simple approach
        body = context.get("body", "")
        html_body = context.get("html_body", "")

        return self.send_email(
            to=to, subject=subject, body=body, html_body=html_body, cc=cc
        )


# Singleton instance
_email_service = None


def get_email_service():
    """Get or create email service instance"""
    global _email_service
    if _email_service is None:
        _email_service = GmailEmailService()
    return _email_service


# Convenience function for quick email sending
def send_gmail_email(
    to: str, subject: str, body: str, html_body: Optional[str] = None
) -> bool:
    """
    Convenience function to send an email via Gmail.

    Args:
        to: Recipient email address
        subject: Email subject
        body: Plain text body
        html_body: Optional HTML body

    Returns:
        True if email was sent successfully, False otherwise
    """
    service = GmailEmailService()
    return service.send_email(to=to, subject=subject, body=body, html_body=html_body)


# Django email backend integration
class GmailOAuth2Backend:
    """
    Custom Django email backend using Gmail OAuth2.

    This can be used as EMAIL_BACKEND in Django settings:
    EMAIL_BACKEND = 'services.email_service.GmailOAuth2Backend'
    """

    def __init__(self, *args, **kwargs):
        self.service = GmailEmailService()

    def send_messages(self, email_messages):
        """
        Send email messages via Gmail API.

        Args:
            email_messages: List of EmailMessage objects

        Returns:
            Number of successfully sent messages
        """
        sent_count = 0

        for message in email_messages:
            try:
                # Extract message details
                to = ", ".join(message.to)
                subject = message.subject
                body = message.body

                # Get HTML content if available
                html_body = None
                if hasattr(message, "alternatives"):
                    for alt in message.alternatives:
                        if alt[1] == "text/html":
                            html_body = alt[0]
                            break

                # Send the email
                if self.service.send_email(
                    to=to, subject=subject, body=body, html_body=html_body
                ):
                    sent_count += 1

            except Exception as e:
                logger.error(f"Failed to send message: {e}")

        return sent_count
