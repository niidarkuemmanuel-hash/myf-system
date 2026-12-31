"""Production only. Missing credentials must stop startup."""
import os

from django.core.exceptions import ImproperlyConfigured

from .settings import *  # noqa: F403

DEBUG = False
SECRET_KEY = os.environ["DJANGO_SECRET_KEY"]
ALLOWED_HOSTS = [h.strip() for h in os.environ["DJANGO_ALLOWED_HOSTS"].split(",") if h.strip()]
if len(SECRET_KEY) < 50 or not ALLOWED_HOSTS or any("*" in h for h in ALLOWED_HOSTS):
    raise ImproperlyConfigured("Set a long random key and explicit host names.")
CORS_ALLOW_ALL_ORIGINS = False
SECURE_SSL_REDIRECT = True
SECURE_HSTS_SECONDS = 3600
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_REFERRER_POLICY = "same-origin"
if os.environ.get("TRUST_HTTPS_PROXY") == "1":
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

DATABASES = {"default": {
    "ENGINE": "django.db.backends.postgresql",
    "NAME": os.environ["PGDATABASE"],
    "USER": os.environ["PGUSER"],
    "PASSWORD": os.environ["PGPASSWORD"],
    "HOST": os.environ["PGHOST"],
    "PORT": os.environ.get("PGPORT", "5432"),
    "OPTIONS": {"sslmode": "disable" if os.environ["PGHOST"].startswith("/") else "verify-full"},
    "CONN_MAX_AGE": 60,
    "CONN_HEALTH_CHECKS": True,
}}
MEDIA_ROOT = Path(os.environ["MYF_MEDIA_ROOT"])
if not MEDIA_ROOT.is_absolute() or not MEDIA_ROOT.is_dir():
    raise ImproperlyConfigured("Mount a persistent media directory at MYF_MEDIA_ROOT.")
STATIC_ROOT = BASE_DIR / "staticfiles"
STATIC_URL = "/static/"
MIDDLEWARE = list(MIDDLEWARE)
MIDDLEWARE.insert(MIDDLEWARE.index("django.middleware.security.SecurityMiddleware") + 1,
                  "whitenoise.middleware.WhiteNoiseMiddleware")
