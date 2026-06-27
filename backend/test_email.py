"""
Test script for Gmail OAuth2 email service.

This script will:
1. Initialize the Gmail email service
2. Trigger OAuth2 flow if needed (opens browser)
3. Send a test email to career@usamif.com

Run with: python test_email.py
"""

import os
import sys
import django

# Setup Django
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.base")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
django.setup()

from services.email_service import GmailEmailService


def test_gmail_email():
    """Test sending email via Gmail OAuth2."""
    print("=" * 60)
    print("Gmail OAuth2 Email Test")
    print("=" * 60)

    try:
        print("\n1. Initializing Gmail email service...")
        email_service = GmailEmailService()
        print("   ✓ Service initialized successfully")

        print("\n2. Sending test email to career@usamif.com...")
        result = email_service.send_email(
            to="career@usamif.com",
            subject="E-USAM Gmail OAuth2 Test",
            body="This is a test email from E-USAM platform using Gmail OAuth2.\n\nIf you received this email, the Gmail OAuth2 integration is working correctly!\n\nBest regards,\nE-USAM Team",
            html_body="""
                <html>
                <body>
                    <h2>E-USAM Gmail OAuth2 Test</h2>
                    <p>This is a test email from E-USAM platform using <strong>Gmail OAuth2</strong>.</p>
                    <p>If you received this email, the Gmail OAuth2 integration is working correctly!</p>
                    <hr>
                    <p><em>Best regards,<br>E-USAM Team</em></p>
                </body>
                </html>
            """,
        )

        if result:
            print("   ✓ Email sent successfully!")
            print("\n" + "=" * 60)
            print("SUCCESS: Test email sent to career@usamif.com")
            print("=" * 60)
        else:
            print("   ✗ Failed to send email")
            print("\n" + "=" * 60)
            print("FAILED: Email could not be sent")
            print("=" * 60)

        return result

    except FileNotFoundError as e:
        print(f"\n   ✗ Error: {e}")
        print("\n   Make sure gmail_credentials.json is in the backend directory.")
        return False
    except Exception as e:
        print(f"\n   ✗ Error: {e}")
        print(f"\n   Type: {type(e).__name__}")
        return False


if __name__ == "__main__":
    test_gmail_email()
