"""Django settings for the Saphi monolith.

Configuration comes from environment variables (see .env.example), read
through django-environ. Defaults are safe for local development; production
values (Vercel or Render, plus Supabase) are set in the environment, never in this file.
"""

from pathlib import Path

import dj_database_url
import environ
from django.core.exceptions import ImproperlyConfigured

BASE_DIR = Path(__file__).resolve().parent.parent

env = environ.Env(
    DEBUG=(bool, False),
    ALLOWED_HOSTS=(list, ["localhost", "127.0.0.1"]),
    CSRF_TRUSTED_ORIGINS=(list, []),
)
environ.Env.read_env(BASE_DIR / ".env")

SECRET_KEY = env("DJANGO_SECRET_KEY", default="django-insecure-saphi-dev-key")
DEBUG = env("DEBUG")
# Vercel sets VERCEL=1 plus the hostnames of the deployment (build and runtime).
# An empty DATABASE_URL would fall back to a SQLite file that function cannot
# keep, and the dev SECRET_KEY is public: refuse to boot instead.
ON_VERCEL = env.bool("VERCEL", default=False)
if ON_VERCEL:
    for _name in ("DJANGO_SECRET_KEY", "DATABASE_URL"):
        if not env(_name, default=""):
            raise ImproperlyConfigured(f"{_name} is required on Vercel. See docs/DEPLOY-VERCEL.md.")
VERCEL_HOSTS = [
    host
    for name in ("VERCEL_PROJECT_PRODUCTION_URL", "VERCEL_BRANCH_URL", "VERCEL_URL")
    if ON_VERCEL and (host := env(name, default=""))
]
ALLOWED_HOSTS = [*env("ALLOWED_HOSTS"), *VERCEL_HOSTS]
CSRF_TRUSTED_ORIGINS = env("CSRF_TRUSTED_ORIGINS")

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.sitemaps",
    "whitenoise.runserver_nostatic",
    "apps.accounts",
    "apps.core",
    "apps.waitlist",
    "apps.art",
    "apps.catalog",
    "apps.weather",
    "apps.spaces",
    "apps.share",
    "apps.gamification",
    "apps.onboarding",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.middleware.gzip.GZipMiddleware",
    "django.middleware.http.ConditionalGetMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "apps.onboarding.middleware.OnboardingMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "apps.core.middleware.ContentSecurityPolicyMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "apps.core.context_processors.csp_nonce",
                "apps.core.context_processors.link_preview",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"

# Vercel runs many short-lived copies of the app, so each request returns its
# connection to Supabase's transaction pooler instead of holding it. That
# pooler cannot keep server-side cursors between statements.
DATABASES = {
    "default": dj_database_url.config(
        env="DATABASE_URL",
        default=f"sqlite:///{BASE_DIR / 'db.sqlite3'}",
        conn_max_age=0 if ON_VERCEL else 600,
        disable_server_side_cursors=ON_VERCEL,
        ssl_require=ON_VERCEL,
    )
}

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

# Rioplatense Spanish UI; strings are wrapped with {% translate %} so a
# catalog can be generated later with makemessages.
LANGUAGE_CODE = "es-ar"
LANGUAGES = [("es", "Spanish")]
LOCALE_PATHS = [BASE_DIR / "locale"]
TIME_ZONE = "America/Argentina/Mendoza"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {
        "BACKEND": (
            "django.contrib.staticfiles.storage.StaticFilesStorage"
            if DEBUG
            else "whitenoise.storage.CompressedManifestStaticFilesStorage"
        )
    },
}

# Production hardening. Enabled by default when DEBUG is off; each flag can
# be overridden per environment (e.g. tests set SECURE_SSL_REDIRECT=False).
SECURE_SSL_REDIRECT = env.bool("SECURE_SSL_REDIRECT", default=not DEBUG)
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https") if SECURE_SSL_REDIRECT else None
# HSTS starts at one hour while the production domain may still change (a
# short max-age is easy to walk back); raise it to 31536000 once the final
# domain is set — see docs/DEPLOY.md. Subdomains stay opt-in: a custom
# domain may have subdomains that are not on HTTPS.
SECURE_HSTS_SECONDS = env.int("SECURE_HSTS_SECONDS", default=3600 if SECURE_SSL_REDIRECT else 0)
SECURE_HSTS_INCLUDE_SUBDOMAINS = env.bool("SECURE_HSTS_INCLUDE_SUBDOMAINS", default=False)
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "strict-origin-when-cross-origin"
SESSION_COOKIE_SECURE = env.bool("SESSION_COOKIE_SECURE", default=not DEBUG)
CSRF_COOKIE_SECURE = env.bool("CSRF_COOKIE_SECURE", default=not DEBUG)

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# Number of trusted proxies in front of the app whose rightmost
# X-Forwarded-For entries are theirs. 0 = ignore the header entirely
# (REMOTE_ADDR is the client). On Render use 1: their proxy appends the
# client IP as the last XFF entry — see docs/DEPLOY.md. Vercel overwrites the
# header with the client IP, so one hop is right there too.
TRUSTED_PROXY_HOPS = env.int("TRUSTED_PROXY_HOPS", default=1 if ON_VERCEL else 0)

# Shared cache for production: DatabaseCache works with Supabase Postgres —
# no Redis needed — but requires `manage.py createcachetable` (in render.yaml's
# build). Tests and local dev use locmem. Login rate limits do NOT use the
# cache: they are atomic fixed-window rows (accounts.RateLimitCounter).
_cache_backend = env("CACHE_BACKEND", default="") or ("locmem" if DEBUG else "database")
CACHES = {
    "default": {
        "locmem": {
            "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
            "LOCATION": "saphi-local",
        },
        "database": {
            "BACKEND": "django.core.cache.backends.db.DatabaseCache",
            "LOCATION": "saphi_cache",
        },
    }[_cache_backend]
}

# M3: passwordless accounts — email is the identifier, a 6-digit email code
# starts a session; nobody has a usable password except staff for the admin.
AUTH_USER_MODEL = "accounts.User"
LOGIN_URL = "/entrar/"
LOGIN_REDIRECT_URL = "/inicio/"

# Session cookie: HTTP-only + SameSite=Lax are Django defaults kept explicit;
# sessions last 60 days and Secure is on when DEBUG is off (set above).
SESSION_COOKIE_AGE = 60 * 24 * 60 * 60  # 60 days, in seconds
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"

# Email for login codes: console backend in dev only. Production must set
# EMAIL_URL (e.g. "smtp+tls://user:pass@host:587") or EMAIL_BACKEND + the
# individual EMAIL_* vars — without one the app refuses to boot instead of
# silently dropping emails. Provider is an open question — docs/DEPLOY.md.
if env("EMAIL_URL", default=""):
    vars().update(env.email_url("EMAIL_URL"))
elif env("EMAIL_BACKEND", default=""):
    EMAIL_BACKEND = env("EMAIL_BACKEND")
    EMAIL_HOST = env("EMAIL_HOST", default="localhost")
    EMAIL_PORT = env.int("EMAIL_PORT", default=25)
    EMAIL_HOST_USER = env("EMAIL_HOST_USER", default="")
    EMAIL_HOST_PASSWORD = env("EMAIL_HOST_PASSWORD", default="")
    EMAIL_USE_TLS = env.bool("EMAIL_USE_TLS", default=False)
elif DEBUG:
    EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"
else:
    raise ImproperlyConfigured(
        "Login emails need a real backend: set EMAIL_URL (or EMAIL_BACKEND "
        "plus EMAIL_HOST/EMAIL_PORT/EMAIL_HOST_USER/EMAIL_HOST_PASSWORD/"
        "EMAIL_USE_TLS) when DEBUG is off. See docs/DEPLOY.md."
    )
DEFAULT_FROM_EMAIL = env("DEFAULT_FROM_EMAIL", default="Saphi <hola@saphi.example>")
# Absolute site URL for links inside transactional emails (no request is
# around to build one). Empty locally — templates drop the CTA link then.
_vercel_site = env("VERCEL_PROJECT_PRODUCTION_URL", default="") if ON_VERCEL else ""
SITE_URL = env("SITE_URL", default="") or (f"https://{_vercel_site}" if _vercel_site else "")

# Shared secret for /api/cron/diario/. Empty = the endpoint always refuses.
CRON_SECRET = env("CRON_SECRET", default="")

# Public contact shown on the privacy page (Ley 25.326 deletion requests).
FOUNDER_CONTACT_EMAIL = env("FOUNDER_CONTACT_EMAIL", default="hola@saphi.example")
