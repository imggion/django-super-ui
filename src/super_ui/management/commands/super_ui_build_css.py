"""Builds the project's copy of the stylesheet, so `tw:` classes in its own templates work.

The package's stylesheet only holds the utilities its own templates use. A project that writes
`tw:` classes in its templates (custom pages, widgets) runs this once after changing them:

    python manage.py super_ui_build_css            # → <first STATICFILES_DIRS>/super_ui/super_ui.css
    python manage.py super_ui_build_css --watch
    python manage.py super_ui_build_css --extra myproject/admin.css   # your own rules, @apply included

The file lands at the same static path as the package's, and STATICFILES_DIRS is searched before
the apps, so the project's copy wins without any setting. It uses the Tailwind standalone CLI (no
Node), downloaded once into ~/.cache/super-ui.
"""
import os
import platform
import stat
import subprocess
import tempfile
import urllib.request
from pathlib import Path

from django.apps import apps
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

import super_ui

TAILWIND_VERSION = "v4.1.11"
ASSETS = {
    ("Linux", "x86_64"): "tailwindcss-linux-x64", ("Linux", "aarch64"): "tailwindcss-linux-arm64",
    ("Darwin", "arm64"): "tailwindcss-macos-arm64", ("Darwin", "x86_64"): "tailwindcss-macos-x64",
    ("Windows", "AMD64"): "tailwindcss-windows-x64.exe",
}
PACKAGE = Path(super_ui.__file__).resolve().parent


def tailwind_binary(explicit=None):
    if explicit:
        return Path(explicit)
    if os.environ.get("SUPER_UI_TAILWIND"):
        return Path(os.environ["SUPER_UI_TAILWIND"])
    asset = ASSETS.get((platform.system(), platform.machine()))
    if not asset:
        raise CommandError(f"No Tailwind build for {platform.system()} {platform.machine()}: pass --tailwind PATH.")
    cache = Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache") / "super-ui"
    binary = cache / f"tailwindcss-{TAILWIND_VERSION}{'.exe' if asset.endswith('.exe') else ''}"
    if not binary.exists():
        cache.mkdir(parents=True, exist_ok=True)
        url = f"https://github.com/tailwindlabs/tailwindcss/releases/download/{TAILWIND_VERSION}/{asset}"
        partial = binary.with_suffix(".part")
        with urllib.request.urlopen(url, timeout=120) as response, open(partial, "wb") as out:  # noqa: S310
            out.write(response.read())
        partial.chmod(partial.stat().st_mode | stat.S_IEXEC)
        partial.rename(binary)
    return binary


def project_template_dirs():
    """The template folders whose `tw:` classes the build should see: the project's, not Django's."""
    dirs = [Path(d) for engine in settings.TEMPLATES for d in engine.get("DIRS", ())]
    for config in apps.get_app_configs():
        if config.name.startswith("django.") or config.name == "super_ui":
            continue
        candidate = Path(config.path) / "templates"
        if candidate.is_dir() and "site-packages" not in candidate.parts:
            dirs.append(candidate)
    return [d.resolve() for d in dirs if d.is_dir()]


def build_input(extra_sources=(), extra_css=None):
    source = (PACKAGE / "static_src" / "super_ui.css").read_text()
    source = source.replace('@source "../templates";', f'@source "{(PACKAGE / "templates").as_posix()}";')
    source = source.replace('@source "../static/super_ui/super_ui.js";',
                            f'@source "{(PACKAGE / "static" / "super_ui" / "super_ui.js").as_posix()}";')
    lines = [f'@source "{Path(d).as_posix()}";' for d in [*project_template_dirs(), *extra_sources]]
    marker = "/* @source-project:"
    index = source.index(marker)
    source = source[:index] + "\n".join(lines) + "\n" + source[index:]
    if extra_css:
        source += "\n/* ---------------------------------------------------------- project */\n" + Path(extra_css).read_text()
    return source


class Command(BaseCommand):
    help = "Build the project's copy of super_ui.css with the utilities its own templates use."

    def add_arguments(self, parser):
        parser.add_argument("--output", help="the CSS file to write (default: <first STATICFILES_DIRS>/super_ui/super_ui.css)")
        parser.add_argument("--source", action="append", default=[], help="another folder to scan for classes")
        parser.add_argument("--extra", help="a CSS file of your own appended to the build (Tailwind syntax allowed)")
        parser.add_argument("--tailwind", help="path to a Tailwind v4 standalone binary")
        parser.add_argument("--watch", action="store_true", help="rebuild on every change")
        parser.add_argument("--no-minify", action="store_true")
        parser.add_argument("--print-input", action="store_true", help="print the generated input and stop")

    def handle(self, *args, **options):
        source = build_input(options["source"], options["extra"])
        if options["print_input"]:
            self.stdout.write(source)
            return
        output = options["output"]
        if not output:
            dirs = list(getattr(settings, "STATICFILES_DIRS", ()))
            if not dirs:
                raise CommandError("Set STATICFILES_DIRS or pass --output.")
            first = dirs[0][1] if isinstance(dirs[0], (tuple, list)) else dirs[0]
            output = Path(first) / "super_ui" / "super_ui.css"
        output = Path(output).resolve()
        output.parent.mkdir(parents=True, exist_ok=True)
        binary = tailwind_binary(options["tailwind"])
        with tempfile.TemporaryDirectory() as tmp:
            entry = Path(tmp) / "super_ui.css"
            entry.write_text(source)
            command = [str(binary), "-i", str(entry), "-o", str(output)]
            if not options["no_minify"]:
                command.append("--minify")
            if options["watch"]:
                command.append("--watch")
            result = subprocess.run(command, check=False)  # noqa: S603
        if result.returncode:
            raise CommandError(f"Tailwind exited with {result.returncode}.")
        self.stdout.write(self.style.SUCCESS(f"Wrote {output}"))
        static_path = "super_ui/super_ui.css"
        if not output.as_posix().endswith(static_path):
            self.stdout.write(f'Point SUPER_UI["CSS"] at its static path, since it is not {static_path}.')
