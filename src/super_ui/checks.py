"""System checks: what would break the admin's look shows at `runserver`, not in production."""
from pathlib import Path

import django
from django.apps import apps
from django.conf import settings
from django.core.checks import Error, Tags, Warning, register
from django.urls import NoReverseMatch, reverse

from super_ui import conf, icons, theme

SUPPORTED_DJANGO = ((5, 2), (6, 0), (6, 1))
OTHER_THEMES = ("unfold", "jazzmin", "grappelli", "admin_interface", "baton", "simpleui", "jet", "suit")
OVERRIDDEN = ("base.html", "base_site.html", "index.html", "change_list.html", "login.html")


def _app_names():
    return [config.name for config in apps.get_app_configs()]


@register(Tags.templates)
def check_install(app_configs=None, **kwargs):
    problems = []
    names = _app_names()
    if "django.contrib.admin" in names and names.index("super_ui") > names.index("django.contrib.admin"):
        problems.append(Error(
            "super_ui must come before django.contrib.admin in INSTALLED_APPS.",
            hint='Move "super_ui" above "django.contrib.admin", or run `super-ui init`.', id="super_ui.E001"))
    other = [name for name in names if name.split(".")[0] in OTHER_THEMES]
    if other:
        problems.append(Warning(
            f"Another admin theme is installed ({', '.join(other)}); its templates and super_ui's will fight.",
            hint="Keep one admin theme.", id="super_ui.W001"))

    processors = [p for engine in settings.TEMPLATES for p in engine.get("OPTIONS", {}).get("context_processors", ())]
    if "django.template.context_processors.request" not in processors:
        problems.append(Error(
            "The request context processor is missing: the menu, ⌘K and the home need the request.",
            hint='Add "django.template.context_processors.request" to TEMPLATES[...]["OPTIONS"]["context_processors"].',
            id="super_ui.E002"))

    for engine in settings.TEMPLATES:
        for directory in engine.get("DIRS", ()):
            for name in OVERRIDDEN:
                path = Path(directory) / "admin" / name
                if path.exists() and "super_ui eject" not in path.read_text(errors="ignore")[:200]:
                    problems.append(Warning(
                        f"{Path(directory) / 'admin' / name} overrides super_ui's admin/{name}.",
                        hint="Delete it, or start it from super_ui's with `manage.py super_ui_eject` and keep it up to date.",
                        id="super_ui.W002"))

    if django.VERSION[:2] not in SUPPORTED_DJANGO:
        versions = ", ".join(".".join(map(str, v)) for v in SUPPORTED_DJANGO)
        problems.append(Warning(
            f"super_ui is tested on Django {versions}; this is {django.get_version()}.",
            hint="Admin templates change between versions: check the change list and forms.", id="super_ui.W003"))
    return problems


@register(Tags.urls)
def check_urls(app_configs=None, **kwargs):
    if not conf.get("PWA")["enabled"]:
        return []
    try:
        reverse("super_ui_manifest")
    except NoReverseMatch:
        return [Warning(
            "super_ui's URLs are not mounted, so the admin cannot be installed as an app.",
            hint='Add path("admin/", include("super_ui.urls")) before admin.site.urls, '
                 'or set SUPER_UI["PWA"] = {"enabled": False}.',
            id="super_ui.W004")]
    return []


@register()
def check_settings(app_configs=None, **kwargs):
    problems = []
    cfg = conf.config()
    unknown = sorted(set(getattr(settings, "SUPER_UI", None) or {}) - set(conf.DEFAULTS))
    if unknown:
        problems.append(Warning(f"Unknown SUPER_UI keys: {', '.join(unknown)}.", id="super_ui.W005"))
    bad_tokens = theme.unknown_tokens(cfg["THEME"])
    if bad_tokens:
        problems.append(Error(f"Unknown THEME tokens: {', '.join(bad_tokens)}.",
                              hint=f"Tokens: {', '.join(theme.TOKENS)}.", id="super_ui.E003"))
    if cfg["FONTS"] not in ("bundled", "google", "system"):
        problems.append(Error('FONTS must be "bundled", "google" or "system".', id="super_ui.E004"))

    known_icons = set(icons.ICONS) | set(cfg["ICONS"])
    named = list(cfg["APP_ICONS"].values()) + list(cfg["ITEM_ICONS"].values())
    nav = cfg["NAV"]
    if isinstance(nav, (list, tuple)):
        problems += _check_nav(nav, named)
    missing = sorted({name for name in named if name not in known_icons})
    if missing:
        problems.append(Warning(f"Unknown icons: {', '.join(missing)}; they show as a grid.",
                                hint="See super_ui.icons.ICONS, or add yours with SUPER_UI['ICONS'].",
                                id="super_ui.W006"))
    return problems


def _check_nav(nav, named):
    problems, keys = [], set()
    for section in nav:
        if not isinstance(section, dict) or "key" not in section or "label" not in section:
            problems.append(Error("Every NAV section needs a 'key' and a 'label'.", id="super_ui.E005"))
            continue
        if section["key"] in keys or section["key"] in ("home", "other"):
            problems.append(Error(f"NAV section key {section['key']!r} is used twice or reserved.", id="super_ui.E006"))
        keys.add(section["key"])
        named.append(section.get("icon", "grid"))
        for group in section.get("groups", ()):
            for entry in group.get("items", ()):
                if isinstance(entry, dict):
                    named.append(entry.get("icon") or "file")
                    if "url" not in entry:
                        problems.append(Error("A NAV page given as a dict needs a 'url' (a URL name).", id="super_ui.E007"))
                    continue
                ref = entry[0] if isinstance(entry, (tuple, list)) else entry
                try:
                    apps.get_model(ref)
                except (LookupError, ValueError):
                    problems.append(Warning(f"NAV names {ref!r}, which is not a model.",
                                            hint='Pages are "app_label.model_name".', id="super_ui.W007"))
    return problems
