"""
Django settings for core project (Knowledge Platform).
"""

from pathlib import Path
from decouple import Csv, config
import dj_database_url

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = config(
    "SECRET_KEY", default="django-insecure-chave-temporaria-desenvolvimento-123"
)
DEBUG = config("DEBUG", default=True, cast=bool)

ALLOWED_HOSTS = [
    "promptdevgames.com.br",
    "www.promptdevgames.com.br",
    "api.promptdevgames.com.br",
    "edu-metrics-api-562010083007.southamerica-east1.run.app",
    "localhost",
    "127.0.0.1",
    "0.0.0.0",
    ".run.app",
]

SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
USE_X_FORWARDED_HOST = True

# -----------------------------------------------------------------------------
# Aplicações
# -----------------------------------------------------------------------------
INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "corsheaders",
    "storages",
    "modules",
    "modules.estoque",
    "modules.vendas",
    "modules.financeiro",
]

MIDDLEWARE = [
    "corsheaders.middleware.CorsMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",  # Duplicidade Removida aqui
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "core.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "core.wsgi.application"

# -----------------------------------------------------------------------------
# Banco de Dados
# -----------------------------------------------------------------------------
DATABASE_URL = config("DATABASE_URL", default=None)

if DATABASE_URL:
    DATABASES = {
        "default": dj_database_url.config(
            default=DATABASE_URL,
            conn_max_age=600,
            conn_health_checks=True,
        )
    }
else:
    if DEBUG:
        DATABASES = {
            "default": {
                "ENGINE": "django.db.backends.postgresql",
                "NAME": config("POSTGRES_DB", default="erp_db"),
                "USER": config("POSTGRES_USER", default="erp_user"),
                "PASSWORD": config("POSTGRES_PASSWORD", default="erp_password"),
                "HOST": config(
                    "POSTGRES_HOST", default=config("DB_HOST", default="127.0.0.1")
                ),
                "PORT": config("POSTGRES_PORT", default="5432"),
            }
        }
    else:
        DATABASES = {
            "default": {
                "ENGINE": "django.db.backends.sqlite3",
                "NAME": BASE_DIR / "db.sqlite3",
            }
        }

# -----------------------------------------------------------------------------
# Validação de Senhas & Internacionalização
# -----------------------------------------------------------------------------
AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"
    },
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "pt-br"
TIME_ZONE = "America/Sao_Paulo"
USE_I18N = True
USE_TZ = True

# -----------------------------------------------------------------------------
# Storages (Estáticos e Mídia)
# -----------------------------------------------------------------------------
STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"

STATICFILES_DIRS = [
    folder for folder in [BASE_DIR / "static", BASE_DIR / "public"] if folder.exists()
]

MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"

STORAGES = {
    "default": {
        "BACKEND": "django.core.files.storage.FileSystemStorage",
    },
    "staticfiles": {
        "BACKEND": (
            "django.contrib.staticfiles.storage.StaticFilesStorage"
            if DEBUG
            else "whitenoise.storage.CompressedManifestStaticFilesStorage"
        ),
    },
}

USE_GCP_STORAGE = config("USE_GCP_STORAGE", default=not DEBUG, cast=bool)

if USE_GCP_STORAGE:
    GS_BUCKET_NAME = config(
        "GS_BUCKET_NAME", default="meu-app-django-bc95f.appspot.com"
    )
    GS_CREDENTIALS_FILE = BASE_DIR / "credentials" / "firebase-key.json"

    options = {
        "bucket_name": GS_BUCKET_NAME,
        "location": "media",
    }

    if GS_CREDENTIALS_FILE.exists():
        from google.oauth2 import service_account

        options["credentials"] = service_account.Credentials.from_service_account_file(
            GS_CREDENTIALS_FILE
        )

    STORAGES["default"] = {
        "BACKEND": "storages.backends.gcloud.GoogleCloudStorage",
        "OPTIONS": options,
    }
    MEDIA_URL = f"https://storage.googleapis.com/{GS_BUCKET_NAME}/media/"

# -----------------------------------------------------------------------------
# CORS & CSRF
# -----------------------------------------------------------------------------
CORS_ALLOWED_ORIGINS = [
    "https://promptdevgames.com.br",
    "https://meu-app-django-bc95f.web.app",
    "https://meu-app-django-bc95f.firebaseapp.com",
    "https://replanejamento-escolar.web.app",
    "https://replanejamento-escolar.web.app",
    "http://127.0.0.1:5005",
    "http://localhost:5005",
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:8085",
    "http://127.0.0.1:8085",
    "http://localhost:3000",
    "http://127.0.0.1:8000",
]

CORS_ALLOW_CREDENTIALS = True

CORS_ALLOWED_ORIGINS = [
    "https://promptdevgames.com.br",
    "https://www.promptdevgames.com.br",
    "https://api.promptdevgames.com.br",
    "https://meu-app-django-bc95f.web.app",
    "https://meu-app-django-bc95f.firebaseapp.com",
    "https://replanejamento-escolar.web.app",
    "http://127.0.0.1:5005",
    "http://localhost:5005",
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:8085",
    "http://127.0.0.1:8085",
    "http://localhost:3000",
    "http://127.0.0.1:8000",
    "http://127.0.0.1:8002",
]

CSRF_TRUSTED_ORIGINS = [
    "https://promptdevgames.com.br",
    "https://www.promptdevgames.com.br",
    "https://api.promptdevgames.com.br",
    "https://meu-app-django-bc95f.web.app",
    "https://meu-app-django-bc95f.firebaseapp.com",
    "https://replanejamento-escolar.web.app",
    "https://*.run.app",
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:8000",
    "http://127.0.0.1:8000",
    "http://127.0.0.1:8002",
]

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
EMAIL_BACKEND = config(
    "EMAIL_BACKEND", default="django.core.mail.backends.console.EmailBackend"
)

# -----------------------------------------------------------------------------
# Celery
# -----------------------------------------------------------------------------
CELERY_BROKER_URL = config("REDIS_URL", default="redis://127.0.0.1:6379/0")
CELERY_RESULT_BACKEND = config("REDIS_URL", default="redis://127.0.0.1:6379/0")
CELERY_ACCEPT_CONTENT = ["json"]
CELERY_TASK_SERIALIZER = "json"
CELERY_RESULT_SERIALIZER = "json"
CELERY_TIMEZONE = TIME_ZONE

X_FRAME_OPTIONS = "SAMEORIGIN"
