"""Free demonstration only. Keep real member data in a separate deployment."""
import os
from django.core.exceptions import ImproperlyConfigured
from .settings import *  # noqa: F403

DEBUG = False
DEMO_DIR = Path(os.environ.get("MYF_DEMO_DIR", Path.home() / ".myf-demo"))
SECRET_KEY = (DEMO_DIR / "secret").read_text().strip()
host = (DEMO_DIR / "host").read_text().strip()
if not host or "*" in host or len(SECRET_KEY) < 50:
    raise ImproperlyConfigured("Run the demo setup script first.")
ALLOWED_HOSTS = [host]
CORS_ALLOW_ALL_ORIGINS = False
SECURE_SSL_REDIRECT = True
SESSION_COOKIE_SECURE = CSRF_COOKIE_SECURE = True
SECURE_HSTS_SECONDS = 3600
STATIC_URL = "/static/"
STATIC_ROOT = DEMO_DIR / "static"
MEDIA_ROOT = DEMO_DIR / "uploads"
DATABASES = {"default": {
    "ENGINE": "django.db.backends.sqlite3",
    "NAME": DEMO_DIR / "demo.sqlite3",
    "OPTIONS": {"timeout": 15},
}}
MIDDLEWARE = list(MIDDLEWARE)
MIDDLEWARE.insert(MIDDLEWARE.index("django.middleware.security.SecurityMiddleware") + 1,
                  "whitenoise.middleware.WhiteNoiseMiddleware")
