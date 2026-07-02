import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = "django-insecure-3x@!t+ixf@0p#_6=7w$e&k-!i3v9n^z@*y8q1r4s5d6f7g8h9j0"

DEBUG = True

ALLOWED_HOSTS = ["*"]

INSTALLED_APPS = [
    "django.contrib.staticfiles",
    "builder",
]

MIDDLEWARE = [
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
]

ROOT_URLCONF = "pc.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {},
    },
]

WSGI_APPLICATION = "pc.wsgi.application"

STATIC_URL = "static/"
STATICFILES_DIRS = [
    BASE_DIR / "builder" / "static",
]

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
