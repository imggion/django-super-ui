"""The demo shop: every part of django-super-ui on a small store with made-up data.

    cd example && python manage.py migrate && python manage.py seed_demo && python manage.py runserver
    → http://127.0.0.1:8000/admin/  (admin / admin)
"""
import os
from pathlib import Path

from django.utils.translation import gettext_lazy as _

BASE_DIR = Path(__file__).resolve().parent.parent
SECRET_KEY = "demo-only-not-secret"
DEBUG = True
ALLOWED_HOSTS = ["*"]

INSTALLED_APPS = [
    "super_ui",
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "shop",
]
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.locale.LocaleMiddleware",
    "super_ui.middleware.AdminLanguageMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
]
ROOT_URLCONF = "example_project.urls"
TEMPLATES = [{
    "BACKEND": "django.template.backends.django.DjangoTemplates",
    "DIRS": [BASE_DIR / "templates"],
    "APP_DIRS": True,
    "OPTIONS": {"context_processors": [
        "django.template.context_processors.request",
        "django.contrib.auth.context_processors.auth",
        "django.contrib.messages.context_processors.messages",
    ]},
}]
DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": BASE_DIR / "demo.sqlite3"}}
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
LANGUAGE_CODE = "en"
LANGUAGES = [("en", "English"), ("it", "Italiano")]
TIME_ZONE = "Europe/Rome"
USE_TZ = True
STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"

SUPER_UI = {
    "SITE_NAME": "Northwind",
    "SITE_TAG": "admin",
    "LANGUAGE": os.environ.get("SUPER_UI_LANGUAGE") or None,  # SUPER_UI_LANGUAGE=it for the Italian admin
    "THEME": {"light": {"brand": "#0d9488"}},
    "NAV": [
        {"key": "sales", "label": _("Sales"), "icon": "cart", "groups": [
            {"label": _("Reports"), "items": [
                {"url": "shop_sales_report", "label": _("Sales report"), "icon": "chart"},
            ]},
            {"label": _("Orders"), "items": ["shop.order", ("shop.orderline", _("Order lines"))]},
            {"label": _("Customers"), "items": ["shop.customer"]},
        ]},
        {"key": "catalog", "label": _("Catalog"), "icon": "box", "groups": [
            {"label": _("Products"), "items": ["shop.product", "shop.category"]},
        ]},
        {"key": "support", "label": _("Support"), "icon": "message", "groups": [
            {"label": _("Inbox"), "items": ["shop.ticket"]},
        ]},
        {"key": "people", "label": _("Team"), "icon": "users", "pin_bottom": True, "groups": [
            {"label": _("Accounts"), "items": ["auth.user", "auth.group"]},
        ]},
    ],
    "ITEM_ICONS": {"shop.order": "receipt", "shop.orderline": "list", "shop.customer": "user",
                   "shop.product": "tag", "shop.category": "layers", "shop.ticket": "inbox"},
    "PALETTE_SEARCH": [
        {"model": "shop.customer", "label": _("Search customers: “%s”")},
        {"model": "shop.order", "label": _("Search orders: “%s”")},
    ],
    "DASHBOARD": {
        "title": _("Overview"),
        "subtitle": _("How the shop went {since}."),
        "periods": ["today", "7", "30", "90"],
        "widgets": [
            "shop.dashboard.numbers",
            "shop.dashboard.revenue",
            "shop.dashboard.by_category",
            "shop.dashboard.top_products",
            "shop.dashboard.attention",
            "super_ui.dashboard.recent_changes_widget",
        ],
    },
    "PWA": {"shortcuts": [(_("Orders"), "admin:shop_order_changelist"), (_("Sales report"), "shop_sales_report")]},
}
