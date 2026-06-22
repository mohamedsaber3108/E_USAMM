"""
Test script to verify all service imports work correctly
"""

import sys
import os

# Add the backend directory to the path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def test_direct_imports():
    """Test direct imports from each service module"""
    print("Testing direct imports...")

    try:
        from services.ai_service import get_ai_service, AIService

        print("  ✓ ai_service: get_ai_service, AIService")
    except ImportError as e:
        print(f"  ✗ ai_service import failed: {e}")
        return False

    try:
        from services.certificate_service import (
            get_certificate_service,
            CertificateService,
        )

        print("  ✓ certificate_service: get_certificate_service, CertificateService")
    except ImportError as e:
        print(f"  ✗ certificate_service import failed: {e}")
        return False

    try:
        from services.email_service import get_email_service, GmailEmailService

        print("  ✓ email_service: get_email_service, GmailEmailService")
    except ImportError as e:
        print(f"  ✗ email_service import failed: {e}")
        return False

    try:
        from services.gamification_service import (
            get_gamification_service,
            GamificationService,
        )

        print("  ✓ gamification_service: get_gamification_service, GamificationService")
    except ImportError as e:
        print(f"  ✗ gamification_service import failed: {e}")
        return False

    try:
        from services.notification_service import (
            get_notification_service,
            NotificationService,
        )

        print("  ✓ notification_service: get_notification_service, NotificationService")
    except ImportError as e:
        print(f"  ✗ notification_service import failed: {e}")
        return False

    return True


def test_package_imports():
    """Test imports from the services package"""
    print("\nTesting package-level imports...")

    try:
        from services import get_ai_service

        print("  ✓ from services import get_ai_service")
    except ImportError as e:
        print(f"  ✗ get_ai_service import failed: {e}")
        return False

    try:
        from services import get_certificate_service

        print("  ✓ from services import get_certificate_service")
    except ImportError as e:
        print(f"  ✗ get_certificate_service import failed: {e}")
        return False

    try:
        from services import get_email_service

        print("  ✓ from services import get_email_service")
    except ImportError as e:
        print(f"  ✗ get_email_service import failed: {e}")
        return False

    try:
        from services import get_gamification_service

        print("  ✓ from services import get_gamification_service")
    except ImportError as e:
        print(f"  ✗ get_gamification_service import failed: {e}")
        return False

    try:
        from services import get_notification_service

        print("  ✓ from services import get_notification_service")
    except ImportError as e:
        print(f"  ✗ get_notification_service import failed: {e}")
        return False

    return True


def test_getter_functions_exist():
    """Test that all getter functions exist and are callable"""
    print("\nTesting getter functions exist and are callable...")

    from services.ai_service import get_ai_service as ai_getter
    from services.certificate_service import get_certificate_service as cert_getter
    from services.email_service import get_email_service as email_getter
    from services.gamification_service import get_gamification_service as game_getter
    from services.notification_service import get_notification_service as notif_getter

    getters = [
        ("get_ai_service", ai_getter),
        ("get_certificate_service", cert_getter),
        ("get_email_service", email_getter),
        ("get_gamification_service", game_getter),
        ("get_notification_service", notif_getter),
    ]

    for name, getter in getters:
        if callable(getter):
            print(f"  ✓ {name} is callable")
        else:
            print(f"  ✗ {name} is not callable")
            return False

    return True


def main():
    """Run all tests"""
    print("=" * 60)
    print("Testing Service Imports")
    print("=" * 60)

    all_passed = True

    if not test_direct_imports():
        all_passed = False

    if not test_package_imports():
        all_passed = False

    if not test_getter_functions_exist():
        all_passed = False

    print("\n" + "=" * 60)
    if all_passed:
        print("✓ All import tests passed!")
    else:
        print("✗ Some import tests failed")
        sys.exit(1)
    print("=" * 60)


if __name__ == "__main__":
    main()
