# Working on django-super-ui

This file is for agents changing **this repository**. To *use* the package in a project, read
[src/super_ui/agent/REFERENCE.md](src/super_ui/agent/REFERENCE.md) (`super-ui docs`).

## Layout

| Path | What |
|---|---|
| `src/super_ui/` | The package: `conf.py` (settings), `nav.py`, `theme.py`, `charts.py`, `periods.py`, `dashboard.py`, `views.py`, `checks.py`, `cli.py`, `templatetags/super_ui.py` |
| `src/super_ui/templates/admin/` | The admin template overrides (the shell is `base.html`) |
| `src/super_ui/templates/super_ui/` | Components, charts, widgets, `page.html` |
| `src/super_ui/static_src/super_ui.css` | The stylesheet source (Tailwind v4, `tw:` prefix, no preflight) |
| `src/super_ui/static/super_ui/` | Built CSS, the script, fonts, icons: what ships |
| `src/super_ui/agent/` | `REFERENCE.md` and `SKILL.md` for agents using the package |
| `DESIGN.md` | The design system; its token table is generated |
| `example/` | The Northwind demo project; `tests/` runs against it |

## Before you finish

```bash
.venv/bin/pytest -q                       # Django 5.2, 6.0 and 6.1 are all supported; CI runs each
uvx ruff check .
scripts/build-css.sh                      # after any change to static_src/super_ui.css
python scripts/design_tokens.py           # after changing tokens (CI runs it with --check)
```

## Rules

- Keep the admin's behaviour: override templates and style them, never fork Django's views or JS.
- Every template change must work on Django 5.2, 6.0 and 6.1. Their admin markup differs
  (6.1: `<ol>` breadcrumbs, `object-tools` outside `content`, stacked form rows); diff Django's
  templates between versions when in doubt.
- Colours only through `--aui-*` tokens, with a light and a dark value.
- User-facing strings through gettext; update `src/super_ui/locale/it` (`makemessages -l it`,
  then `compilemessages`).
- When an API, setting or component changes, update `REFERENCE.md`, `DESIGN.md` and `README.md`
  in the same change, and add a line to `CHANGELOG.md`.
