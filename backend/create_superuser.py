import os
import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.dev")
django.setup()

from django.contrib.auth import get_user_model

User = get_user_model()

# Check if admin user already exists
if User.objects.filter(email="admin@e-usam.com").exists():
    print("Admin user already exists!")
else:
    # Create superuser
    admin = User.objects.create_superuser(
        email="admin@e-usam.com",
        password="admin123",
        first_name="Admin",
        last_name="User",
    )
    print(f"Superuser created successfully!")
    print(f"Email: admin@e-usam.com")
    print(f"Password: admin123")
    print(f"IMPORTANT: Change this password after first login!")
