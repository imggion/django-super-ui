"""Settings: one ``SUPER_UI`` dict, every key optional.

``config()`` merges the project's dict over the defaults on every call (it is a few dict lookups),
so ``override_settings(SUPER_UI=...)`` works in tests without any cache to clear.
"""
from django.conf import settings
from django.utils.module_loading import import_string
from django.utils.translation import gettext_lazy as _

DEFAULTS = {
    # Identity. None = the admin site's own site_header / site_title.
    "SITE_NAME": None,
    "SITE_TAG": None,                  # small badge after the name in the wordmark, e.g. "admin"
    "LOGO_SVG": "super_ui/logo.svg",   # template inlined in the rail, the login and the wordmark
    "LOGO": None,                      # or a static image path, used instead of LOGO_SVG
    # Look.
    "THEME": {},                       # {"light": {...}, "dark": {...}, "radius": "10px", "font": ..., "mono_font": ...}
    "FONTS": "bundled",                # "bundled" | "google" | "system"
    "EXTRA_CSS": [],                   # static paths loaded after the theme
    "EXTRA_JS": [],                    # static paths loaded (deferred) after super_ui.js
    "EXTRA_HEAD": None,                # a template included at the end of <head>
    "CSS": "super_ui/super_ui.css",    # the stylesheet; `super_ui_build_css` writes a project copy
    # Menu.
    "NAV": None,                       # None = one section per app; a list (or dotted path to one) to group pages
    "APP_ICONS": {},                   # {"app_label": "icon"} for automatic sections
    "ITEM_ICONS": {},                  # {"app_label.model_name": "icon"} or {"url:<name>": "icon"}
    "ICONS": {},                       # extra icons: {"name": '<path d="..."/>'} (24x24, stroked)
    "ROW_COUNTS": True,                # rough row counts in the menu (Postgres planner estimates only)
    "PALETTE_SEARCH": None,            # None = search the user model; [] = no search rows
    # Home.
    "DASHBOARD": {},
    # Sign-in page.
    "LOGIN": {},
    # Installable app (web manifest + service worker).
    "PWA": {},
    # Time and language.
    "TIME_ZONE": None,                 # None = settings.TIME_ZONE (charts, "today", hours)
    "LANGUAGE": None,                  # force the admin's language (with super_ui.middleware.AdminLanguageMiddleware)
}

DASHBOARD_DEFAULTS = {
    "title": _("Overview"),
    "subtitle": None,
    "periods": None,                   # e.g. ["today", "7", "30", "90"]
    "default_period": "30",
    "widgets": None,                   # None = every @widget registered, then recent changes
    "directory": True,                 # the "All pages" cards under the widgets
}

LOGIN_DEFAULTS = {
    "video": [],                       # static paths, best format first (webm, then mp4)
    "image": None,                     # static path; a still picture instead of a video
    "poster": None,                    # static path shown while the video loads
    "title": None,                     # defaults to the site name
}

PWA_DEFAULTS = {
    "enabled": True,
    "name": None,                      # defaults to the site name
    "short_name": None,
    "description": "",
    "lang": None,                      # defaults to LANGUAGE or settings.LANGUAGE_CODE
    "background_color": "#f7f7f8",
    "theme_color": "#ffffff",
    "dark_theme_color": "#0b0b0c",
    "icons": {
        "favicon": "super_ui/icons/favicon-32.png",
        "apple_touch": "super_ui/icons/apple-touch-icon.png",
        "192": "super_ui/icons/icon-192.png",
        "512": "super_ui/icons/icon-512.png",
        "maskable_192": "super_ui/icons/maskable-192.png",
        "maskable_512": "super_ui/icons/maskable-512.png",
    },
    "shortcuts": [],                   # [(label, url name), ...]
    # Home-screen apps on iPhone/iPad never show the browser's HTTP-auth prompt. If the admin sits
    # behind HTTP basic auth, True makes iOS open the icon in Safari, where the prompt works.
    "ios_open_in_safari": False,
}


def config():
    user = getattr(settings, "SUPER_UI", None) or {}
    merged = {**DEFAULTS, **user}
    merged["DASHBOARD"] = {**DASHBOARD_DEFAULTS, **(user.get("DASHBOARD") or {})}
    merged["LOGIN"] = {**LOGIN_DEFAULTS, **(user.get("LOGIN") or {})}
    pwa = {**PWA_DEFAULTS, **(user.get("PWA") or {})}
    pwa["icons"] = {**PWA_DEFAULTS["icons"], **((user.get("PWA") or {}).get("icons") or {})}
    merged["PWA"] = pwa
    return merged


def get(key):
    return config()[key]


def resolve(value):
    """A dotted path to an object, or the object itself."""
    if isinstance(value, str):
        return import_string(value)
    return value
