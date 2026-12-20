from .base import *

if os.getenv("DJANGO_ENV") == "production":
    from .production import *
else:
    from .dev import *
