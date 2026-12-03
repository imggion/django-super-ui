"""Copies one of super_ui's templates into the project to change it freely.

    python manage.py super_ui_eject --list
    python manage.py super_ui_eject admin/login.html          # → <first TEMPLATES DIRS>/admin/login.html

The copy starts with a marker line, so the system check that warns about overridden templates
knows it was done on purpose. Diff it against the package's after upgrading.
"""
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

import super_ui

TEMPLATES = Path(super_ui.__file__).resolve().parent / "templates"
MARKER = "{# super_ui eject %s: copied from django-super-ui; compare after upgrades. #}\n"


def ejectable():
    return sorted(path.relative_to(TEMPLATES).as_posix() for path in TEMPLATES.rglob("*") if path.is_file())


class Command(BaseCommand):
    help = "Copy a super_ui template into the project's templates to customise it."

    def add_arguments(self, parser):
        parser.add_argument("templates", nargs="*")
        parser.add_argument("--list", action="store_true")
        parser.add_argument("--to", help="templates folder (default: the first TEMPLATES DIRS)")
        parser.add_argument("--force", action="store_true", help="overwrite an existing copy")

    def handle(self, *args, **options):
        if options["list"] or not options["templates"]:
            self.stdout.write("\n".join(ejectable()))
            return
        target_root = options["to"] or next((d for e in settings.TEMPLATES for d in e.get("DIRS", ())), None)
        if not target_root:
            raise CommandError("No TEMPLATES DIRS: pass --to.")
        for name in options["templates"]:
            source = TEMPLATES / name
            if not source.is_file():
                raise CommandError(f"{name} is not a super_ui template; see --list.")
            target = Path(target_root) / name
            if target.exists() and not options["force"]:
                raise CommandError(f"{target} exists; pass --force to overwrite it.")
            target.parent.mkdir(parents=True, exist_ok=True)
            text = source.read_text()
            if not name.endswith(".svg"):
                text = MARKER % super_ui.__version__ + text
            target.write_text(text)
            self.stdout.write(self.style.SUCCESS(f"Copied {name} → {target}"))
