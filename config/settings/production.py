import os

from .base import *  # noqa: F401,F403

# CRITICAL: base.py's SECRET_KEY falls back to a hardcoded dev value
# ("dev-insecure-key-change-me") if DJANGO_SECRET_KEY isn't set. That
# fallback is fine for local dev but would be a genuine, severe
# vulnerability in production if inherited silently — it's public in this
# codebase, so any deployed site using it would have session/CSRF/password-
# reset tokens forgeable by anyone who's seen this repo. Re-require it here
# with os.environ[...] (not .get) so a missing env var fails the deploy
# loudly at startup instead of silently running with a known key.
SECRET_KEY = os.environ["DJANGO_SECRET_KEY"]

DEBUG = False
ALLOWED_HOSTS = [h.strip() for h in os.environ.get("DJANGO_ALLOWED_HOSTS", "").split(",") if h.strip()]

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": os.environ["DB_NAME"],
        "USER": os.environ["DB_USER"],
        "PASSWORD": os.environ["DB_PASSWORD"],
        "HOST": os.environ.get("DB_HOST", "localhost"),
        "PORT": os.environ.get("DB_PORT", "5432"),
    }
}

# Static files served by Nginx directly in production (Phase 0 §18) —
# collectstatic writes here, Django never serves this path itself.
STATIC_ROOT = BASE_DIR / "staticfiles"

# Phase 5: content-hashed filenames (main.abc123.css) so Nginx can send
# `Cache-Control: max-age=31536000, immutable` on every static asset
# without ever risking a stale CSS/JS file after a deploy — a new deploy
# produces a new hash/filename, so old cached copies are simply never
# requested again instead of needing to be invalidated. See
# docs/phase5-performance-accessibility.md §Caching for the matching
# Nginx config. Local dev intentionally keeps the plain StaticFilesStorage
# (base.py) since hashing requires collectstatic to have already run.
STORAGES = {
    "default": {
        "BACKEND": "django.core.files.storage.FileSystemStorage",
    },
    "staticfiles": {
        "BACKEND": "django.contrib.staticfiles.storage.ManifestStaticFilesStorage",
    },
}

# --- Admin brute-force protection (django-axes) ---
# The custom admin path (ADMIN_URL_PATH below) raises the bar for casual
# discovery, but it's not a real security boundary — a site indexed by
# Google will eventually get credential-stuffing traffic against whatever
# path it finds, custom or not. Locks out an IP+username combination after
# repeated failures rather than relying on obscurity alone. Only enabled
# in production (not local.py) since it needs its own DB table and adds
# friction that's pointless during development.
INSTALLED_APPS = INSTALLED_APPS + ["axes"]
# Must come AFTER AuthenticationMiddleware (django-axes requirement — it
# inspects the authenticated/failed-auth state that middleware sets).
# Appending, not prepending, keeps that ordering guaranteed regardless of
# how base.py's MIDDLEWARE list changes in the future.
MIDDLEWARE = MIDDLEWARE + ["axes.middleware.AxesMiddleware"]
AUTHENTICATION_BACKENDS = [
    "axes.backends.AxesStandaloneBackend",
    "django.contrib.auth.backends.ModelBackend",
]
AXES_FAILURE_LIMIT = 5
AXES_COOLOFF_TIME = 1  # hours
AXES_LOCKOUT_PARAMETERS = ["ip_address", "username"]

# --- Security (Phase 0 §14 — Django's half of the Django/Nginx split) ---
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
SESSION_EXPIRE_AT_BROWSER_CLOSE = True
SECURE_SSL_REDIRECT = True
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "strict-origin-when-cross-origin"
X_FRAME_OPTIONS = "DENY"

# Phase 6 fix: Gunicorn sits behind Nginx and only ever receives plain
# HTTP from it (TLS is terminated at Nginx — Phase 0 §14/deploy/nginx.conf).
# Without this, Django's own request.is_secure() is always False even on
# a real HTTPS visit, which combined with SECURE_SSL_REDIRECT=True above
# produces an infinite redirect loop (Django redirects to https://,
# Nginx forwards to Gunicorn as http:// again, repeat) — this is a
# request-breaking bug, not a hardening nice-to-have. Requires the
# matching `proxy_set_header X-Forwarded-Proto $scheme;` line in
# deploy/nginx.conf, which is already present there.
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

# Required since Django 4.0 whenever the admin/forms are submitted from
# the real HTTPS origin — Django checks the Origin header against this
# list for unsafe (POST/PUT/DELETE) requests regardless of ALLOWED_HOSTS.
# Comma-separated, full scheme+host, e.g. "https://example.com,https://www.example.com".
CSRF_TRUSTED_ORIGINS = [
    o.strip() for o in os.environ.get("DJANGO_CSRF_TRUSTED_ORIGINS", "").split(",") if o.strip()
]

# HSTS: enabled here, but `includeSubDomains`/`preload` are intentionally
# NOT set until HTTPS has been confirmed stable across the whole domain —
# preload in particular is hard to reverse. Raise SECURE_HSTS_SECONDS from
# 0 once that's verified post-launch.
SECURE_HSTS_SECONDS = int(os.environ.get("DJANGO_HSTS_SECONDS", "0"))

# Non-default admin path — set ADMIN_URL_PATH in the environment and wire
# it into config/urls.py rather than leaving /admin/ as the literal path.
ADMIN_URL_PATH = os.environ.get("DJANGO_ADMIN_URL_PATH", "admin/")

# Real email backend for contact-form notifications (Phase 0 §16).
EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
EMAIL_HOST = os.environ.get("EMAIL_HOST", "")
EMAIL_PORT = int(os.environ.get("EMAIL_PORT", "587"))
EMAIL_HOST_USER = os.environ.get("EMAIL_HOST_USER", "")
EMAIL_HOST_PASSWORD = os.environ.get("EMAIL_HOST_PASSWORD", "")
EMAIL_USE_TLS = True
CONTACT_NOTIFICATION_EMAIL = os.environ.get("CONTACT_NOTIFICATION_EMAIL", "")

# --- Logging (Phase 6) ---
# Gunicorn/systemd already captures stdout/stderr to the journal (see
# deploy/clinic.service's StandardOutput=journal), so the console handler
# below is the right target rather than a self-managed log file — one
# less thing to logrotate. `django.security` gets its own logger at
# WARNING so SuspiciousOperation-class events (bad Host header, CSRF
# failures) are never silently dropped, which is the default behavior
# most teams don't realize they have until they need an audit trail.
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "verbose": {
            "format": "{asctime} {levelname} {name} {message}",
            "style": "{",
        },
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "formatter": "verbose",
        },
    },
    "root": {
        "handlers": ["console"],
        "level": "INFO",
    },
    "loggers": {
        "django.request": {
            "handlers": ["console"],
            "level": "ERROR",
            "propagate": False,
        },
        "django.security": {
            "handlers": ["console"],
            "level": "WARNING",
            "propagate": False,
        },
    },
}

# --- Error monitoring (Phase 6, optional) ---
# Entirely opt-in via SENTRY_DSN — deploying without it configured is a
# fully supported, first-class state (falls through to the LOGGING config
# above, which is sufficient for a single-clinic site's error volume). The
# try/except means an unset `sentry-sdk` package never breaks a deploy
# that hasn't opted in; see requirements/production.txt for the install
# line to uncomment when this clinic's traffic/team justifies it.
SENTRY_DSN = os.environ.get("SENTRY_DSN", "")
if SENTRY_DSN:
    try:
        import sentry_sdk
        from sentry_sdk.integrations.django import DjangoIntegration

        sentry_sdk.init(
            dsn=SENTRY_DSN,
            integrations=[DjangoIntegration()],
            traces_sample_rate=0.1,
            send_default_pii=False,
        )
    except ImportError:
        import warnings

        warnings.warn(
            "SENTRY_DSN is set but sentry-sdk isn't installed — "
            "uncomment it in requirements/production.txt and reinstall."
        )
