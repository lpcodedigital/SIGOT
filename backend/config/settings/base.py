"""Base settings shared by every environment.

Secrets and connection strings are read exclusively from environment
variables (see the environment catalogue in the 00-bootstrap plan).
"""

from datetime import timedelta
from pathlib import Path
from urllib.parse import unquote, urlsplit

import environ

BASE_DIR = Path(__file__).resolve().parent.parent.parent

env = environ.Env(
    DEBUG=(bool, False),
    ALLOWED_HOSTS=(list, []),
)

# Secrets: no defaults, fail loudly if missing.
SECRET_KEY = env("SECRET_KEY")

# Fernet keys for EncryptedTextField, comma-separated. The first key encrypts;
# every listed key can decrypt, enabling rotation without downtime. The field
# raises ImproperlyConfigured lazily when the list is empty (plan 03 §Cifrado).
FERNET_KEYS = env.list("FERNET_KEYS", default=[])

# Private file storage (plan 03 §Archivos): root outside STATIC/MEDIA, signed
# download URLs capped at 5 minutes by the signing module.
FILES_STORAGE_ROOT = env("FILES_STORAGE_ROOT", default=str(BASE_DIR / "media_private"))
FILE_URL_TTL_SECONDS = env.int("FILE_URL_TTL_SECONDS", default=300)

DEBUG = env("DEBUG")
ALLOWED_HOSTS = env("ALLOWED_HOSTS")

# Version reported by the health check.
VERSION = "0.1.0"

INSTALLED_APPS = [
    "django.contrib.contenttypes",
    "django.contrib.auth",
    "rest_framework",
    "rest_framework_simplejwt.token_blacklist",
    "apps.core",
    "apps.catalogos",
    "apps.genericos",
    "apps.prensa",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.middleware.common.CommonMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {"context_processors": []},
    },
]

WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

DATABASES = {"default": env.db("DATABASE_URL")}

# Each request runs inside a transaction so the tenant context issued by
# ``TenantAPIView`` via ``SET LOCAL app.current_org_id`` lives for the whole
# request (plan §Contexto de tenant).
DATABASES["default"]["ATOMIC_REQUESTS"] = True

# Test database: created by sigot_migrate (CREATEDB), runtime stays minimal.
_migrate_url = env("DATABASE_URL_MIGRATE", default="")
if _migrate_url:
    _migrate_parts = urlsplit(_migrate_url)
    _test_db = DATABASES["default"].setdefault("TEST", {})
    if _migrate_parts.username:
        _test_db["USER"] = unquote(_migrate_parts.username)
    if _migrate_parts.password:
        _test_db["PASSWORD"] = unquote(_migrate_parts.password)

AUTH_USER_MODEL = "core.User"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

LANGUAGE_CODE = "es-mx"
TIME_ZONE = "America/Merida"
USE_I18N = True
USE_TZ = True

REST_FRAMEWORK = {
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "apps.core.authentication.TenantJWTAuthentication",
    ],
}

# Tokens (plan 02-core-auth §Decisiones): short access, long refresh in an
# HttpOnly cookie, rotation with the previous refresh blacklisted in the DB.
SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=15),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=7),
    "ROTATE_REFRESH_TOKENS": True,
    "BLACKLIST_AFTER_ROTATION": True,
}
