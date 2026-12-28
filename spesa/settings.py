"""Impostazioni della Spesa. Tutto ciò che cambia sul server sta in .env."""
import os
import sys
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured

BASE_DIR = Path(__file__).resolve().parent.parent


def _leggi_env(percorso):
    """Carica un file .env semplice (CHIAVE=valore) senza sovrascrivere l'ambiente."""
    if not percorso.exists():
        return
    for riga in percorso.read_text(encoding="utf-8").splitlines():
        riga = riga.strip()
        if riga and not riga.startswith("#") and "=" in riga:
            chiave, valore = riga.split("=", 1)
            os.environ.setdefault(chiave.strip(), valore.strip().strip("\"'"))


_leggi_env(BASE_DIR / ".env")

DEBUG = os.environ.get("DEBUG", "0") == "1"
TESTING = "test" in sys.argv

SECRET_KEY = os.environ.get("SECRET_KEY", "")
# Password unica per entrare, al posto degli account.
SPESA_PASSWORD = "" if TESTING else os.environ.get("SPESA_PASSWORD", "").strip()
if not (DEBUG or TESTING):
    if not SECRET_KEY:
        raise ImproperlyConfigured("Manca SECRET_KEY nel file .env")
    if not SPESA_PASSWORD:
        raise ImproperlyConfigured("Manca SPESA_PASSWORD nel file .env")
SECRET_KEY = SECRET_KEY or "solo-per-sviluppo"

HOSTS = [h.strip() for h in os.environ.get("SPESA_HOST", "").split(",") if h.strip()]
ALLOWED_HOSTS = ["*"] if DEBUG else ["localhost", "127.0.0.1", *HOSTS]
CSRF_TRUSTED_ORIGINS = [f"https://{h}" for h in HOSTS]
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

INSTALLED_APPS = [
    "django.contrib.sessions",
    "whitenoise.runserver_nostatic",
    "django.contrib.staticfiles",
    "lista",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "lista.accesso.PasswordMiddleware",
]

ROOT_URLCONF = "spesa.urls"
WSGI_APPLICATION = "spesa.wsgi.application"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "APP_DIRS": True,
        "OPTIONS": {"context_processors": ["django.template.context_processors.request"]},
    },
]

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": os.environ.get("DB_NAME", "spesa"),
        "USER": os.environ.get("DB_USER", "spesa"),
        "PASSWORD": os.environ.get("DB_PASSWORD", ""),
        "HOST": os.environ.get("DB_HOST", "localhost"),
        "PORT": os.environ.get("DB_PORT", "5432"),
        "ATOMIC_REQUESTS": True,
    }
}
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

LANGUAGE_CODE = "it"
TIME_ZONE = "Europe/Rome"
USE_I18N = True
USE_TZ = True

STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {
        "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"
        if DEBUG or TESTING
        else "whitenoise.storage.CompressedManifestStaticFilesStorage"
    },
}

# Al supermercato non si vuole rifare l'accesso.
SESSION_COOKIE_AGE = 60 * 60 * 24 * 180
SESSION_COOKIE_SECURE = CSRF_COOKIE_SECURE = bool(HOSTS) and not DEBUG
