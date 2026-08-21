from .base import *  # noqa: F401,F403
import os

DEBUG = True
ALLOWED_HOSTS = ["*"]

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": os.environ.get("DB_NAME", "clinic_db"),
        "USER": os.environ.get("DB_USER", "clinic_user"),
        "PASSWORD": os.environ.get("DB_PASSWORD", ""),
        "HOST": os.environ.get("DB_HOST", "localhost"),
        "PORT": os.environ.get("DB_PORT", "5432"),
    }
}

# Console backend so contact-form email notifications (Phase 0 §16) are
# visible in the terminal during local development instead of needing a
# real SMTP server configured just to test the flow.
EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"
