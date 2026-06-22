"""
Management command to test Gmail OAuth2 email configuration.

Usage:
    python manage.py test_email
    python manage.py test_email --to custom@example.com
"""

from django.core.management.base import BaseCommand, CommandError
from django.conf import settings
from services.email_service import GmailEmailService, send_gmail_email
from api.core.models import GmailAccount
import os


class Command(BaseCommand):
    help = "Test Gmail OAuth2 email configuration by sending a test email"

    def add_arguments(self, parser):
        parser.add_argument(
            "--to",
            type=str,
            default=None,
            help="Recipient email address (default: GMAIL_SENDER_EMAIL)",
        )
        parser.add_argument(
            "--subject",
            type=str,
            default="E-USAM Email Test",
            help="Email subject line",
        )
        parser.add_argument(
            "--account",
            type=int,
            default=None,
            help="Specific GmailAccount ID to use for sending",
        )

    def handle(self, *args, **options):
        self.stdout.write("=" * 60)
        self.stdout.write("Gmail OAuth2 Email Configuration Test")
        self.stdout.write("=" * 60)

        # Check environment configuration
        self.stdout.write("\n1. Checking environment configuration...")
        
        gmail_sender = os.getenv("GMAIL_SENDER_EMAIL", "career@usamif.com")
        credentials_file = os.getenv("GMAIL_CLIENT_SECRETS_FILE", "gmail_credentials.json")
        
        self.stdout.write(f"   GMAIL_SENDER_EMAIL: {gmail_sender}")
        self.stdout.write(f"   GMAIL_CLIENT_SECRETS_FILE: {credentials_file}")
        self.stdout.write(f"   EMAIL_BACKEND: {settings.EMAIL_BACKEND}")

        # Check if credentials file exists
        from pathlib import Path
        credentials_path = Path(__file__).parent.parent.parent.parent / credentials_file
        
        if credentials_path.exists():
            self.stdout.write(self.style.SUCCESS(f"   ✓ Credentials file found: {credentials_path}"))
        else:
            self.stdout.write(self.style.ERROR(f"   ✗ Credentials file NOT found: {credentials_path}"))
            raise CommandError("Gmail credentials file not found!")

        # Check GmailAccount model
        self.stdout.write("\n2. Checking Gmail accounts in database...")
        accounts = GmailAccount.objects.all()
        
        if accounts.exists():
            self.stdout.write(f"   Found {accounts.count()} Gmail account(s):")
            for acc in accounts:
                status = self.style.SUCCESS("✓") if acc.is_active else self.style.ERROR("✗")
                primary = " (Primary)" if acc.is_primary else ""
                self.stdout.write(f"   {status} {acc.name} <{acc.email}>{primary}")
                self.stdout.write(f"      - Daily limit: {acc.daily_send_limit}, Sent today: {acc.sent_today}")
        else:
            self.stdout.write("   No Gmail accounts configured in database.")
            self.stdout.write("   Using default configuration from environment.")

        # Determine recipient
        recipient = options["to"] or gmail_sender
        subject = options["subject"]
        
        self.stdout.write(f"\n3. Sending test email to: {recipient}")

        # Prepare email content
        html_body = """
        <div style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">
            <h2 style="color: #5288e0;">E-USAM Email Test</h2>
            <p>This is a test email from the E-USAM platform.</p>
            <p>If you received this email, your Gmail OAuth2 configuration is working correctly!</p>
            <hr style="border: 1px solid #eee; margin: 20px 0;">
            <p style="color: #666; font-size: 12px;">
                This email was sent from the E-USAM Learning Platform.<br>
                Configuration: Gmail OAuth2 via API
            </p>
        </div>
        """
        
        text_body = """
E-USAM Email Test
=================

This is a test email from the E-USAM platform.

If you received this email, your Gmail OAuth2 configuration is working correctly!

---
This email was sent from the E-USAM Learning Platform.
Configuration: Gmail OAuth2 via API
        """.strip()

        try:
            # Try to send the email
            success = send_gmail_email(
                to=recipient,
                subject=subject,
                body=text_body,
                html_body=html_body
            )

            if success:
                self.stdout.write(self.style.SUCCESS("\n✓ Test email sent successfully!"))
                self.stdout.write(f"   Check the inbox at: {recipient}")
                
                # Update account counter if using database account
                if options["account"]:
                    try:
                        account = GmailAccount.objects.get(id=options["account"])
                        account.increment_sent()
                    except GmailAccount.DoesNotExist:
                        pass
                        
            else:
                self.stdout.write(self.style.ERROR("\n✗ Failed to send test email."))
                self.stdout.write("   Check the logs for more details.")
                raise CommandError("Email sending failed")

        except Exception as e:
            self.stdout.write(self.style.ERROR(f"\n✗ Error sending email: {str(e)}"))
            self.stdout.write("\nTroubleshooting tips:")
            self.stdout.write("   1. Ensure gmail_credentials.json is valid")
            self.stdout.write("   2. Run OAuth2 flow to generate token (first time only)")
            self.stdout.write("   3. Check that Gmail API is enabled in Google Cloud Console")
            self.stdout.write("   4. Verify the sender email matches the OAuth2 credentials")
            raise CommandError(f"Email test failed: {str(e)}")

        self.stdout.write("\n" + "=" * 60)
        self.stdout.write("Email configuration test complete!")
        self.stdout.write("=" * 60)