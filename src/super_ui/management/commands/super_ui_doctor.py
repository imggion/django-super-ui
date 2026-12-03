"""Tells what super_ui sees in this project and what to fix: checks, menu, theme, widgets, files."""
import django
from django.apps import apps
from django.conf import settings
from django.contrib.staticfiles import finders
from django.core import checks
from django.core.management.base import BaseCommand
from django.urls import NoReverseMatch, reverse

import super_ui
from super_ui import conf, theme
from super_ui.dashboard import configured


class Command(BaseCommand):
    help = "Check django-super-ui's installation and print its configuration."

    def line(self, ok, text, hint=""):
        mark = self.style.SUCCESS("✓") if ok else self.style.WARNING("!")
        self.stdout.write(f"  {mark} {text}")
        if hint and not ok:
            self.stdout.write(f"      {hint}")

    def handle(self, *args, **options):
        cfg = conf.config()
        self.stdout.write(self.style.MIGRATE_HEADING(f"django-super-ui {super_ui.__version__} · Django {django.get_version()}"))
        names = [c.name for c in apps.get_app_configs()]
        before_admin = "django.contrib.admin" not in names or names.index("super_ui") < names.index("django.contrib.admin")
        self.line(before_admin, "super_ui comes before django.contrib.admin", 'Move "super_ui" up in INSTALLED_APPS.')
        try:
            reverse("super_ui_manifest")
            mounted = True
        except NoReverseMatch:
            mounted = False
        self.line(mounted or not cfg["PWA"]["enabled"], "super_ui URLs mounted (installable app)",
                  'path("admin/", include("super_ui.urls")) before admin.site.urls')
        css = finders.find(cfg["CSS"])
        self.line(bool(css), f"stylesheet {cfg['CSS']} → {css or 'not found'}")
        if css and "site-packages" not in str(css) and "super_ui/static" not in str(css).replace("\\", "/"):
            self.stdout.write("      (the project's own build, from super_ui_build_css)")

        self.stdout.write(self.style.MIGRATE_HEADING("Configuration"))
        nav = cfg["NAV"]
        self.stdout.write(f"  menu: {'automatic, one section per app' if nav is None else 'SUPER_UI[NAV]'}")
        colors = theme.palettes(cfg["THEME"])
        self.stdout.write(f"  theme: {len(colors['light'])} light / {len(colors['dark'])} dark tokens set · fonts {cfg['FONTS']}")
        try:
            widgets = [entry.path for entry in configured()]
        except Exception as error:  # noqa: BLE001 - show the import problem as it is
            widgets = [f"error: {error}"]
        self.stdout.write(f"  home widgets: {', '.join(widgets) or 'none'}")
        language = cfg["LANGUAGE"] or settings.LANGUAGE_CODE
        self.stdout.write(f"  language: {language} · time zone: {cfg['TIME_ZONE'] or settings.TIME_ZONE}")
        language_mw = "super_ui.middleware.AdminLanguageMiddleware" in settings.MIDDLEWARE
        if cfg["LANGUAGE"]:
            self.line(language_mw, "AdminLanguageMiddleware installed (LANGUAGE is set)",
                      'Add "super_ui.middleware.AdminLanguageMiddleware" after LocaleMiddleware.')

        self.stdout.write(self.style.MIGRATE_HEADING("System checks"))
        problems = [m for m in checks.run_checks(include_deployment_checks=False) if m.id and m.id.startswith("super_ui.")]
        if not problems:
            self.line(True, "no problems")
        for message in problems:
            self.line(False, f"{message.id}: {message.msg}", message.hint or "")
