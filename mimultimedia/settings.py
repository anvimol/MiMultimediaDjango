"""
Configuración del proyecto MiMultimedia.

Gestor personal de películas, series, documentales y discos de
almacenamiento, con búsqueda de metadatos en TMDB (themoviedb.org).

Los valores sensibles se leen del archivo .env (ver .env.example).
"""

from pathlib import Path

import environ

BASE_DIR = Path(__file__).resolve().parent.parent

env = environ.Env(
    DEBUG=(bool, False),
    TMDB_API_KEY=(str, ""),
)
environ.Env.read_env(BASE_DIR / ".env")

SECRET_KEY = env("SECRET_KEY")
DEBUG = env("DEBUG")
ALLOWED_HOSTS = env.list("ALLOWED_HOSTS", default=["localhost", "127.0.0.1"])
if DEBUG:
    # Uso personal en red local: permite abrir la web desde cualquier equipo.
    ALLOWED_HOSTS = ["*"]

# Application definition

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    # Terceros
    "crispy_forms",
    "crispy_bootstrap5",
    # Aplicaciones propias
    "catalogo",
    "discos",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    # Estáticos (admin, etc.) servidos sin nginx; imprescindible en Render.
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "mimultimedia.urls"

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
            ],
        },
    },
]

WSGI_APPLICATION = "mimultimedia.wsgi.application"

# Database
# Base de datos personal: SQLite es más que suficiente y no requiere servidor.

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",
    }
}

# Password validation

AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.CommonPasswordValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.NumericPasswordValidator",
    },
]


# Internationalization

LANGUAGE_CODE = "es"

TIME_ZONE = "Europe/Madrid"

USE_I18N = True

USE_TZ = True


# Static files (CSS, JavaScript, Images)

STATIC_URL = "static/"
# Recibe los estáticos en `python manage.py collectstatic`.
STATIC_ROOT = BASE_DIR / "staticfiles"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# Media: carátulas descargadas de TMDB o subidas a mano.

MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"

# Formularios con estilo Bootstrap 5 (django-crispy-forms).

CRISPY_ALLOWED_TEMPLATE_PACKS = "bootstrap5"
CRISPY_TEMPLATE_PACK = "bootstrap5"

# TMDB (themoviedb.org)
# Clave gratuita: https://www.themoviedb.org/settings/api
# Mientras no haya clave, la aplicación funciona con alta manual.

TMDB_API_KEY = env("TMDB_API_KEY")
TMDB_LANGUAGE = "es-ES"

# ---------------------------------------------------------------- Producción
# Ajustes solo relevantes al desplegar (p. ej. Render) con DEBUG=False.

if not DEBUG:
    # Render sirve por HTTPS delante de un proxy: así lo detecta Django.
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

# Por si el proxy provoca errores CSRF al entrar en el admin:
# CSRF_TRUSTED_ORIGINS=https://tu-app.onrender.com
CSRF_TRUSTED_ORIGINS = env.list("CSRF_TRUSTED_ORIGINS", default=[])
