"""`super-ui init`: wires django-super-ui into a project.

It runs before the app is installed (a manage.py command could not), so it reads the project's
files instead of importing them. Every change is shown as a diff and confirmed; each edited file
keeps a .bak copy. When settings or URLs are not plain enough to edit safely (split settings,
`INSTALLED_APPS += ...`, computed lists), it changes nothing there and prints what to add.
"""
import argparse
import difflib
import os
import re
import sys
from pathlib import Path

try:
    import libcst as cst
except ImportError:  # pragma: no cover - libcst is a dependency, but say so plainly if it is missing
    cst = None

ADMIN_APP = "django.contrib.admin"
REQUEST_PROCESSOR = "django.template.context_processors.request"
SETTINGS_BLOCK = '''

# django-super-ui: every key is optional; see DESIGN.md and README.md for the full list.
SUPER_UI = {{
    "SITE_NAME": {name!r},
    # "SITE_TAG": "admin",
    # "THEME": {{"light": {{"primary": "#2563eb"}}}},
    # "NAV": [...],               # group pages into sections; without it, one section per app
    # "DASHBOARD": {{"periods": ["today", "7", "30", "90"]}},
    # "LOGIN": {{"image": "myproject/login.jpg"}},
    # "PWA": {{"enabled": True}},
}}
'''


class Change:
    def __init__(self, path, before, after, notes):
        self.path, self.before, self.after, self.notes = Path(path), before, after, notes

    @property
    def changed(self):
        return self.before != self.after

    def diff(self):
        return "".join(difflib.unified_diff(
            self.before.splitlines(True), self.after.splitlines(True), f"a/{self.path.name}", f"b/{self.path.name}"))


def _string(node):
    if isinstance(node, cst.SimpleString):
        return node.evaluated_value
    return None


def _string_like(value, sample):
    """A new string literal quoted like the list's others."""
    quote = '"'
    if sample is not None and isinstance(sample, cst.SimpleString) and sample.value.startswith("'"):
        quote = "'"
    return cst.SimpleString(f"{quote}{value}{quote}")


class _Settings(cst.CSTTransformer):
    def __init__(self):
        self.notes, self.manual = [], []
        self.saw_apps = self.saw_templates = self.has_super_ui_setting = False

    def leave_Assign(self, original, updated):
        if len(updated.targets) != 1 or not isinstance(updated.targets[0].target, cst.Name):
            return updated
        name = updated.targets[0].target.value
        if name == "INSTALLED_APPS":
            self.saw_apps = True
            return updated.with_changes(value=self._apps(updated.value))
        if name == "TEMPLATES":
            self.saw_templates = True
            return updated.with_changes(value=self._templates(updated.value))
        if name == "SUPER_UI":
            self.has_super_ui_setting = True
        return updated

    def _apps(self, value):
        if not isinstance(value, (cst.List, cst.Tuple)):
            self.manual.append(f'INSTALLED_APPS is not a plain list: put "super_ui" before "{ADMIN_APP}" yourself.')
            return value
        items = list(value.elements)
        names = [_string(element.value) for element in items]
        if "super_ui" in names:
            if ADMIN_APP in names and names.index("super_ui") > names.index(ADMIN_APP):
                items.pop(names.index("super_ui"))
                names.remove("super_ui")
            else:
                return value
        sample = items[0].value if items else None
        new = items[0].with_changes(value=_string_like("super_ui", sample)) if items else cst.Element(
            _string_like("super_ui", None), comma=cst.MaybeSentinel.DEFAULT)
        position = names.index(ADMIN_APP) if ADMIN_APP in names else 0
        if ADMIN_APP not in names:
            self.notes.append(f'"{ADMIN_APP}" is not in INSTALLED_APPS; added "super_ui" first.')
        comma = items[position].comma if position < len(items) else cst.MaybeSentinel.DEFAULT
        items.insert(position, new.with_changes(comma=comma))
        self.notes.append('INSTALLED_APPS: "super_ui" before the admin.')
        return value.with_changes(elements=items)

    def _templates(self, value):
        if not isinstance(value, (cst.List, cst.Tuple)) or not value.elements:
            self.manual.append(f'Add "{REQUEST_PROCESSOR}" to your template context processors.')
            return value
        engines = list(value.elements)
        first = engines[0].value
        if not isinstance(first, cst.Dict):
            self.manual.append(f'Add "{REQUEST_PROCESSOR}" to your template context processors.')
            return value
        changed_engine = self._engine(first)
        if changed_engine is None:
            return value
        engines[0] = engines[0].with_changes(value=changed_engine)
        return value.with_changes(elements=engines)

    def _engine(self, engine):
        for index, element in enumerate(engine.elements):
            if isinstance(element, cst.DictElement) and _string(element.key) == "OPTIONS" and isinstance(element.value, cst.Dict):
                options = element.value
                for o_index, option in enumerate(options.elements):
                    if isinstance(option, cst.DictElement) and _string(option.key) == "context_processors":
                        processors = option.value
                        if not isinstance(processors, (cst.List, cst.Tuple)):
                            break
                        names = [_string(e.value) for e in processors.elements]
                        if REQUEST_PROCESSOR in names:
                            return None
                        items = list(processors.elements)
                        sample = items[0].value if items else None
                        template = items[0] if items else cst.Element(_string_like(REQUEST_PROCESSOR, None))
                        new = template.with_changes(value=_string_like(REQUEST_PROCESSOR, sample))
                        items.insert(0, new.with_changes(comma=template.comma if items else cst.MaybeSentinel.DEFAULT))
                        self.notes.append("TEMPLATES: the request context processor.")
                        new_options = list(options.elements)
                        new_options[o_index] = option.with_changes(value=processors.with_changes(elements=items))
                        new_elements = list(engine.elements)
                        new_elements[index] = element.with_changes(value=options.with_changes(elements=new_options))
                        return engine.with_changes(elements=new_elements)
        self.manual.append(f'Add "{REQUEST_PROCESSOR}" to TEMPLATES[0]["OPTIONS"]["context_processors"].')
        return None


def _is_admin_urls(call):
    """path("admin/", admin.site.urls) — returns the prefix string node, or None."""
    if not isinstance(call, cst.Call) or not isinstance(call.func, cst.Name) or call.func.value not in ("path", "re_path"):
        return None
    if len(call.args) < 2:
        return None
    target = call.args[1].value
    if isinstance(target, cst.Attribute) and target.attr.value == "urls":
        code = cst.Module(body=[]).code_for_node(target)
        if code.endswith("site.urls"):
            return call.args[0].value
    return None


class _Urls(cst.CSTTransformer):
    def __init__(self):
        self.notes, self.manual = [], []
        self.saw_patterns = self.done = False
        self.need_include = False

    def leave_Assign(self, original, updated):
        if len(updated.targets) != 1 or not isinstance(updated.targets[0].target, cst.Name):
            return updated
        if updated.targets[0].target.value != "urlpatterns" or not isinstance(updated.value, cst.List):
            return updated
        self.saw_patterns = True
        items = list(updated.value.elements)
        code = cst.Module(body=[]).code_for_node(updated.value)
        if "super_ui.urls" in code:
            self.done = True
            return updated
        for index, element in enumerate(items):
            prefix = _is_admin_urls(element.value)
            if prefix is None:
                continue
            mount = cst.Call(func=cst.Name(element.value.func.value), args=[
                cst.Arg(prefix, comma=cst.Comma(whitespace_after=cst.SimpleWhitespace(" "))),
                cst.Arg(cst.Call(func=cst.Name("include"), args=[cst.Arg(_string_like("super_ui.urls", prefix))])),
            ])
            # The new line takes the list's own line break and indent (what precedes its first item).
            indent = updated.value.lbracket.whitespace_after
            items.insert(index, cst.Element(mount, comma=cst.Comma(whitespace_after=indent)))
            self.need_include = True
            self.done = True
            self.notes.append("urls: super_ui's URLs (app manifest, service worker) under the admin's prefix.")
            return updated.with_changes(value=updated.value.with_changes(elements=items))
        return updated



class _AddInclude(cst.CSTTransformer):
    """Adds include to `from django.urls import ...` (second pass: the import comes first in the file)."""

    def __init__(self):
        self.found = False

    def leave_ImportFrom(self, original, updated):
        if isinstance(updated.names, cst.ImportStar) or updated.module is None:
            return updated
        if cst.Module(body=[]).code_for_node(updated.module) != "django.urls":
            return updated
        self.found = True
        names = [alias.name.value for alias in updated.names]
        if "include" in names:
            return updated
        aliases = list(updated.names)
        aliases[-1] = aliases[-1].with_changes(comma=cst.Comma(whitespace_after=cst.SimpleWhitespace(" ")))
        aliases.append(cst.ImportAlias(name=cst.Name("include")))
        return updated.with_changes(names=aliases)


def _settings_module(manage_py, given):
    if given:
        return given
    match = re.search(r"DJANGO_SETTINGS_MODULE['\"],\s*['\"]([\w.]+)['\"]", manage_py.read_text())
    return match.group(1) if match else os.environ.get("DJANGO_SETTINGS_MODULE")


def _module_file(root, module):
    base = root.joinpath(*module.split("."))
    for candidate in (base.with_suffix(".py"), base / "__init__.py"):
        if candidate.exists():
            return candidate
    return None


def plan(root, settings_module=None, settings_file=None, urls_file=None, site_name=None):
    """The changes init would make, and what it could not do by itself."""
    if cst is None:
        raise SystemExit("super-ui init needs libcst: pip install libcst")
    root = Path(root).resolve()
    manage_py = root / "manage.py"
    manual = []
    if settings_file:
        settings_path = Path(settings_file)
    else:
        if not manage_py.exists():
            raise SystemExit(f"No manage.py in {root}: run this from the project root or pass --project.")
        module = _settings_module(manage_py, settings_module)
        if not module:
            raise SystemExit("Could not find DJANGO_SETTINGS_MODULE: pass --settings my_project.settings.")
        settings_path = _module_file(root, module)
        if not settings_path:
            raise SystemExit(f"Could not find the file of {module}: pass --settings-file.")
    source = settings_path.read_text()
    tree = cst.parse_module(source)
    settings_t = _Settings()
    new_tree = tree.visit(settings_t)
    after = new_tree.code
    manual += settings_t.manual
    if not settings_t.saw_apps:
        manual.append(f'INSTALLED_APPS is not in {settings_path.name}: put "super_ui" before "{ADMIN_APP}" yourself.')
    if not settings_t.saw_templates:
        manual.append(f'TEMPLATES is not in {settings_path.name}: make sure "{REQUEST_PROCESSOR}" is a context processor.')
    notes = list(settings_t.notes)
    if not settings_t.has_super_ui_setting:
        after = after.rstrip("\n") + SETTINGS_BLOCK.format(name=site_name or root.name.replace("_", " ").title())
        notes.append("SUPER_UI: a starting block to fill in.")
    changes = [Change(settings_path, source, after, notes)]

    if urls_file:
        urls_path = Path(urls_file)
    else:
        match = re.search(r"^ROOT_URLCONF\s*=\s*['\"]([\w.]+)['\"]", source, re.M)
        urls_path = _module_file(root, match.group(1)) if match else None
    if urls_path and urls_path.exists():
        url_source = urls_path.read_text()
        urls_t = _Urls()
        url_tree = cst.parse_module(url_source).visit(urls_t)
        if urls_t.need_include:
            adder = _AddInclude()
            url_tree = url_tree.visit(adder)
            url_after = url_tree.code if adder.found else "from django.urls import include\n" + url_tree.code
        else:
            url_after = url_tree.code
        if not urls_t.done:
            manual.append('Add path("admin/", include("super_ui.urls")) before admin.site.urls in your URLconf.')
        changes.append(Change(urls_path, url_source, url_after, urls_t.notes))
    else:
        manual.append('Add path("admin/", include("super_ui.urls")) before admin.site.urls in your URLconf.')
    return changes, manual


def _ask(question):
    try:
        return input(f"{question} [y/N] ").strip().lower() in ("y", "yes", "s", "si", "sì")
    except EOFError:
        return False


def init(args):
    changes, manual = plan(args.project, args.settings, args.settings_file, args.urls_file, args.name)
    pending = [change for change in changes if change.changed]
    if not pending:
        print("Nothing to change: django-super-ui is already wired in.")
    for change in pending:
        print(f"\n── {change.path}")
        for note in change.notes:
            print(f"   + {note}")
        print(change.diff())
    if pending and (args.yes or _ask("Apply these changes?")):
        for change in pending:
            if not args.no_backup:
                change.path.with_suffix(change.path.suffix + ".bak").write_text(change.before)
            change.path.write_text(change.after)
            print(f"Wrote {change.path}")
    elif pending:
        print("Nothing written.")
    if manual:
        print("\nDo these by hand:")
        for line in manual:
            print(f"  • {line}")
    print("\nThen:\n  python manage.py super_ui_doctor\n  python manage.py collectstatic")
    return 0


# ---------------------------------------------------------------- docs for agents
AGENT_DIR = Path(__file__).resolve().parent / "agent"
AGENTS_START, AGENTS_END = "<!-- django-super-ui:start -->", "<!-- django-super-ui:end -->"
AGENTS_BLOCK = f"""{AGENTS_START}
## Django admin: django-super-ui

The admin uses django-super-ui (`super_ui`, settings `SUPER_UI`). Before changing the admin's
look, menu, home widgets, charts or admin pages, read its reference: run `super-ui docs`
(design system: `super-ui docs --design`). After changes, run `python manage.py check` and fix
any `super_ui.*` message.
{AGENTS_END}"""


def doc_file(name):
    """A doc shipped with the package; DESIGN.md comes from the repository in a source checkout."""
    path = AGENT_DIR / name
    if not path.exists() and name == "DESIGN.md":
        path = AGENT_DIR.parents[2] / "DESIGN.md"
    return path


def docs(args):
    path = doc_file("DESIGN.md" if args.design else "REFERENCE.md")
    if not path.exists():
        print(f"{path.name} is not in this installation.", file=sys.stderr)
        return 1
    print(path if args.path else path.read_text(encoding="utf-8"), end="\n" if args.path else "")
    return 0


def skill(args):
    """Copies SKILL.md, REFERENCE.md and DESIGN.md into the project's skills folder."""
    target = Path(args.dir) / "django-super-ui"
    target.mkdir(parents=True, exist_ok=True)
    for name in ("SKILL.md", "REFERENCE.md", "DESIGN.md"):
        source = doc_file(name)
        if source.exists():
            (target / name).write_text(source.read_text(encoding="utf-8"), encoding="utf-8")
            print(f"Wrote {target / name}")
    if args.agents_md:
        agents = Path(args.agents_md_file)
        text = agents.read_text(encoding="utf-8") if agents.exists() else ""
        if AGENTS_START in text and AGENTS_END in text:
            head, rest = text.split(AGENTS_START, 1)
            text = head + AGENTS_BLOCK + rest.split(AGENTS_END, 1)[1]
        else:
            text = (text.rstrip() + "\n\n" if text.strip() else "") + AGENTS_BLOCK + "\n"
        agents.write_text(text, encoding="utf-8")
        print(f"Updated {agents}")
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(prog="super-ui", description="The console-style Django admin.")
    sub = parser.add_subparsers(dest="command", required=True)
    p_init = sub.add_parser("init", help="wire django-super-ui into a Django project")
    p_init.add_argument("--project", default=".", help="folder with manage.py (default: here)")
    p_init.add_argument("--settings", help="settings module, e.g. my_project.settings")
    p_init.add_argument("--settings-file", help="settings file, when the module cannot be found")
    p_init.add_argument("--urls-file", help="root URLconf file, when ROOT_URLCONF cannot be read")
    p_init.add_argument("--name", help="the admin's name (SITE_NAME); default: the folder's name")
    p_init.add_argument("--yes", "-y", action="store_true", help="apply without asking")
    p_init.add_argument("--no-backup", action="store_true", help="do not keep .bak copies")
    p_docs = sub.add_parser("docs", help="print the reference for coding agents")
    p_docs.add_argument("--design", action="store_true", help="the design system (tokens, components) instead")
    p_docs.add_argument("--path", action="store_true", help="print where the file is instead of its text")
    p_skill = sub.add_parser("skill", help="install the reference as an agent skill in this project")
    p_skill.add_argument("--dir", default=".claude/skills", help="skills folder (default: .claude/skills)")
    p_skill.add_argument("--agents-md", action="store_true", help="also add a pointer to AGENTS.md")
    p_skill.add_argument("--agents-md-file", default="AGENTS.md", help=argparse.SUPPRESS)
    sub.add_parser("version", help="print the version")
    args = parser.parse_args(argv)
    if args.command == "docs":
        return docs(args)
    if args.command == "skill":
        return skill(args)
    if args.command == "version":
        from super_ui import __version__

        print(__version__)
        return 0
    return init(args)


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
