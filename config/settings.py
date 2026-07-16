from pathlib import Path
import os
import sys

from dotenv import load_dotenv


if getattr(sys, "frozen", False):
    BASE_DIR = Path(sys.executable).resolve().parent
    APP_SOURCE_DIR = Path(getattr(sys, "_MEIPASS", BASE_DIR))
    RUNTIME_BASE_DIR = Path(os.environ.get("LOCALAPPDATA") or Path.home()) / "NationalCollegeManagement"
else:
    BASE_DIR = Path(__file__).resolve().parent.parent
    APP_SOURCE_DIR = BASE_DIR
    RUNTIME_BASE_DIR = BASE_DIR
load_dotenv(BASE_DIR / ".env")
RUNTIME_BASE_DIR.mkdir(parents=True, exist_ok=True)


def env_required(name: str) -> str:
    value = os.getenv(name)
    if value is None or value.strip() == "":
        raise RuntimeError(f"Missing required environment variable: {name}")
    return value


SECRET_KEY = env_required("SECRET_KEY")
DEBUG = os.getenv("DEBUG", "False").lower() in {"1", "true", "yes", "on"}
ALLOWED_HOSTS = [
    host.strip()
    for host in env_required("ALLOWED_HOSTS").split(",")
    if host.strip()
]


INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "apps.core",
    "apps.accounts",
    "apps.colleges",
    "apps.students",
    "apps.courses",
    "apps.batches",
    "apps.fees",
    "apps.payments",
    "apps.attendance",
    "apps.reports",
    "apps.receipts",
    "apps.settings_app",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [APP_SOURCE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "apps.settings_app.context_processors.college_profile",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": env_required("DB_NAME"),
        "USER": env_required("DB_USER"),
        "PASSWORD": env_required("DB_PASSWORD"),
        "HOST": env_required("DB_HOST"),
        "PORT": env_required("DB_PORT"),
    }
}

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "en-us"
TIME_ZONE = "Asia/Karachi"
USE_I18N = True
USE_TZ = True

STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
if getattr(sys, "frozen", False) and not STATIC_ROOT.exists():
    STATIC_ROOT = APP_SOURCE_DIR / "staticfiles"
STATICFILES_DIRS = []
for static_dir in [APP_SOURCE_DIR / "static", BASE_DIR / "static"]:
    if static_dir.exists() and static_dir.resolve() != STATIC_ROOT.resolve() and static_dir not in STATICFILES_DIRS:
        STATICFILES_DIRS.append(static_dir)
STATICFILES_STORAGE = "whitenoise.storage.CompressedManifestStaticFilesStorage"

MEDIA_URL = "/media/"
MEDIA_ROOT = RUNTIME_BASE_DIR / "media" if getattr(sys, "frozen", False) else BASE_DIR / "media"
BACKUP_ROOT = RUNTIME_BASE_DIR / "backups" if getattr(sys, "frozen", False) else BASE_DIR / "backups"
MEDIA_ROOT.mkdir(parents=True, exist_ok=True)
BACKUP_ROOT.mkdir(parents=True, exist_ok=True)
(RUNTIME_BASE_DIR / "logs").mkdir(parents=True, exist_ok=True)

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

LOGIN_URL = "login"
LOGIN_REDIRECT_URL = "dashboard"
LOGOUT_REDIRECT_URL = "login"
