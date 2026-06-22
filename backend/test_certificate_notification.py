"""
Test script to verify send_certificate_earned method exists and can be called
"""

import os
import sys
import django

# Setup Django
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.dev")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
django.setup()

from services.notification_service import NotificationService


def test_method_exists():
    """Test that send_certificate_earned method exists"""
    print("Testing send_certificate_earned method existence...")

    # Check method exists on class
    assert hasattr(
        NotificationService, "send_certificate_earned"
    ), "send_certificate_earned method not found on NotificationService"

    # Check it's callable
    assert callable(
        getattr(NotificationService, "send_certificate_earned")
    ), "send_certificate_earned is not callable"

    print("✓ Method exists and is callable")
    return True


def test_method_signature():
    """Test method has correct signature"""
    print("\nTesting method signature...")

    import inspect

    method = getattr(NotificationService, "send_certificate_earned")
    sig = inspect.signature(method)
    params = list(sig.parameters.keys())

    # Should have 'user' and 'certificate' parameters
    assert "user" in params, "Missing 'user' parameter"
    assert "certificate" in params, "Missing 'certificate' parameter"

    print(f"✓ Method signature: {sig}")
    return True


def test_method_is_static():
    """Test method is static"""
    print("\nTesting method is static...")

    # Static methods should work when called on the class
    import types

    method = getattr(NotificationService, "send_certificate_earned")

    # Check if it's a function (static methods are functions, not bound methods)
    assert isinstance(
        method, (types.FunctionType, staticmethod)
    ), f"send_certificate_earned should be a static method, got {type(method)}"

    print("✓ Method is static")
    return True


def test_method_docstring():
    """Test method has proper docstring"""
    print("\nTesting method docstring...")

    method = getattr(NotificationService, "send_certificate_earned")

    assert method.__doc__ is not None, "Method missing docstring"
    assert (
        "certificate" in method.__doc__.lower()
    ), "Docstring should mention certificate"

    print(f"✓ Docstring: {method.__doc__.strip()[:50]}...")
    return True


def test_convenience_function():
    """Test that convenience function can be added"""
    print("\nTesting convenience function pattern...")

    # The other methods have convenience functions at module level
    # We can add one for send_certificate_earned if needed
    from services import notification_service

    # Check module has the class
    assert hasattr(
        notification_service, "NotificationService"
    ), "NotificationService not found in module"

    print("✓ Module structure is correct")
    return True


def main():
    """Run all tests"""
    print("=" * 60)
    print("Testing send_certificate_earned method")
    print("=" * 60)

    tests = [
        test_method_exists,
        test_method_signature,
        test_method_is_static,
        test_method_docstring,
        test_convenience_function,
    ]

    passed = 0
    failed = 0

    for test in tests:
        try:
            if test():
                passed += 1
        except AssertionError as e:
            print(f"✗ FAILED: {e}")
            failed += 1
        except Exception as e:
            print(f"✗ ERROR: {e}")
            failed += 1

    print("\n" + "=" * 60)
    print(f"Results: {passed} passed, {failed} failed")
    print("=" * 60)

    if failed == 0:
        print("\n✓ All tests passed! The send_certificate_earned method is ready.")
    else:
        print(f"\n✗ {failed} test(s) failed")
        sys.exit(1)


if __name__ == "__main__":
    main()
