from pathlib import Path
import os
import dj_database_url

BASE_DIR = Path(__file__).resolve().parent.parent
SECRET_KEY = os.environ.get(
    "SECRET_KEY",
    "django-insecure-local-development-key"
)

DEBUG = os.environ.get("DEBUG", "False") == "True"

ALLOWED_HOSTS = [
    host.strip()
    for host in os.environ.get(
        "ALLOWED_HOSTS",
        "localhost,127.0.0.1,.onrender.com",
    ).split(",")
    if host.strip()
]

# Render sets this automatically; include it even if ALLOWED_HOSTS is custom.
if os.environ.get("RENDER_EXTERNAL_HOSTNAME"):
    ALLOWED_HOSTS.append(os.environ["RENDER_EXTERNAL_HOSTNAME"])
CSRF_TRUSTED_ORIGINS = [
    origin.strip()
    for origin in os.environ.get(
        "CSRF_TRUSTED_ORIGINS",
        "https://*.onrender.com",
    ).split(",")
    if origin.strip()
]
INSTALLED_APPS = [
    'jazzmin',

    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',

    'core',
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
ROOT_URLCONF = "solar_site.urls"
TEMPLATES = [{
    "BACKEND": "django.template.backends.django.DjangoTemplates",
    "DIRS": [],
    "APP_DIRS": True,
    "OPTIONS": {"context_processors": [
        "django.template.context_processors.debug",
        "django.template.context_processors.request",
        "django.contrib.auth.context_processors.auth",
        "django.contrib.messages.context_processors.messages",
    ]},
}]
WSGI_APPLICATION = "solar_site.wsgi.application"
DATABASES = {
    "default": dj_database_url.config(
        default=f"sqlite:///{BASE_DIR / 'db.sqlite3'}",
        conn_max_age=600,
        conn_health_checks=True,
    )
}

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]
LANGUAGE_CODE = "en-us"
TIME_ZONE = "Asia/Kolkata"
USE_I18N = True
USE_TZ = True
STATIC_URL = "/static/"

STATIC_ROOT = BASE_DIR / "staticfiles"

MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"

# Quotation defaults can be overridden without changing code.
DEFAULT_COST_PER_KW = os.environ.get("DEFAULT_COST_PER_KW", "45000")
DEFAULT_ELECTRICITY_RATE = os.environ.get("DEFAULT_ELECTRICITY_RATE", "12")

# The `core` app is in INSTALLED_APPS, so Django already finds
# core/static/. Listing it again here duplicates every static file.
STATICFILES_DIRS = []

STORAGES = {
    "default": {
        "BACKEND": "django.core.files.storage.FileSystemStorage",
    },
    "staticfiles": {
        "BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage",
    },
}
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

JAZZMIN_SETTINGS = {


    "welcome_sign": "Welcome to AR PHOTOVOLTAIC Dashboard",
     "site_logo": "core/images/ar-logo.webp",
    "site_icon": "core/images/ar-logo.webp",
    "site_logo_classes": "img-circle",

    "copyright": "AR PHOTOVOLTAIC",
    "show_sidebar": True,
    "navigation_expanded": True,

    "order_with_respect_to": [
        "core",
        "auth",
    ],

    "icons": {
        "core.Product": "fas fa-solar-panel",
        "core.Enquiry": "fas fa-envelope",
        "core.Quotation": "fas fa-file-invoice-dollar",
        "core.CustomerPayment": "fas fa-money-bill-wave",
        "core.LabourWorker": "fas fa-hard-hat",
        "auth.User": "fas fa-user",
        "auth.Group": "fas fa-users",
    },

    # Show one combined Labour page instead of two separate menu items.
    "hide_models": [
        "core.LabourAttendance",
        "core.LabourPayment",
    ],
    "custom_links": {
        "core": [
            {
                "name": "Labour (Attendance & Payment)",
                "url": "admin:core_labour",
                "icon": "fas fa-user-check",
                "permissions": ["core.view_labourattendance", "core.view_labourpayment"],
            }
        ]
    },
}

JAZZMIN_UI_SETTINGS = {
    "theme": "flatly",
    "dark_mode_theme": "darkly",
}
if not DEBUG:
    SECURE_PROXY_SSL_HEADER = (
        "HTTP_X_FORWARDED_PROTO",
        "https"
    )

    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True

    # Enable only on a HTTPS-only host (Render sets this env var in render.yaml).
    if os.environ.get("ENABLE_HTTPS_SETTINGS", "False") == "True":
        SECURE_SSL_REDIRECT = True
        SECURE_HSTS_SECONDS = 31536000
        SECURE_HSTS_INCLUDE_SUBDOMAINS = True
        SECURE_HSTS_PRELOAD = True
        SECURE_CONTENT_TYPE_NOSNIFF = True
        SESSION_COOKIE_HTTPONLY = True
        CSRF_COOKIE_HTTPONLY = True