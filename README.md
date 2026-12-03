<div align="center">
  <img src="docs/assets/super-ui-logo.png" alt="django-super-ui logo" width="120">
  <h1>django-super-ui</h1>
  <p><strong>A beautiful Django Admin, Finally!</strong></p>
  <p>
    <img src="https://img.shields.io/badge/Django-5.2%20%C2%B7%206.0%20%C2%B7%206.1-0c4b33?style=flat-square&amp;logo=django&amp;logoColor=white" alt="Django 5.2, 6.0, 6.1">
    <img src="https://img.shields.io/badge/Python-3.10%2B-3776ab?style=flat-square&amp;logo=python&amp;logoColor=white" alt="Python 3.10+">
    <img src="https://img.shields.io/badge/Tailwind-v4%2C%20no%20Node-06b6d4?style=flat-square&amp;logo=tailwindcss&amp;logoColor=white" alt="Tailwind v4, no Node">
    <img src="https://img.shields.io/badge/CSP-nonce%20ready-6b7280?style=flat-square" alt="CSP nonce ready">
    <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-2563eb?style=flat-square" alt="MIT License"></a>
  </p>
  <p>
    A rail of sections and grouped pages, a ⌘K palette, chip filters, light and dark themes,<br>
    server-drawn charts, a widget dashboard and an installable app, for any Django admin.<br>
    It adapts to your models with no changes to your <code>ModelAdmin</code>s.
  </p>
</div>

## Contents

- [Why django-super-ui](#why-django-super-ui)
- [Preview](#preview)
- [Install](#install)
- [Quick start](#quick-start)
- [With an AI agent](#with-an-ai-agent)
- [Configuration](#configuration)
- [Menu](#menu)
- [Dashboard widgets](#dashboard-widgets)
- [Charts](#charts)
- [Your own pages](#your-own-pages)
- [Theming](#theming)
- [Commands](#commands)
- [Try the demo](#try-the-demo)
- [Contributing](#contributing)
- [Credits](#credits)
- [License](#license)

## Why django-super-ui

- **Drop-in.** It overrides admin templates only. Actions, `list_editable`, inlines, popups,
  `date_hierarchy`, autocomplete and third-party widgets all keep working.
- **Works with zero settings.** By default you get one section per app, a home that lists every
  page, and your recent changes. One `SUPER_UI` dict refines the rest.
- **Charts without JavaScript.** Bars, sparklines, donuts, meters and split bars are computed in
  Python and drawn as SVG and CSS. Each one has tooltips and text alternatives.
- **Motion included.** Cards, charts and lists build up as they scroll into view, the palette
  drops in. Nothing moves for people who ask their system for reduced motion.
- **A design system**, documented in [DESIGN.md](DESIGN.md): tokens, components, charts, motion,
  accessibility.
- **Agent-ready.** The package ships a reference for coding agents (`super-ui docs`) and installs
  it as a skill (`super-ui skill`), so Claude Code, Codex or Cursor build on it the right way.
- **No Node.** The stylesheet ships prebuilt. If your templates use the `tw:` utility classes,
  `manage.py super_ui_build_css` rebuilds it with Tailwind's standalone binary.
- **Private and strict.** Fonts are bundled, so pages make no request to Google. Every script and
  style carries Django's CSP nonce (6.0+). English and Italian included.

## Preview

![Home, light](docs/screenshots/home-light-desktop.png)

| | |
|---|---|
| ![Orders](docs/screenshots/orders-light-desktop.png) | ![Report, dark](docs/screenshots/report-dark-desktop.png) |
| ![Palette](docs/screenshots/palette-light-desktop.png) | ![Change form, dark](docs/screenshots/order-dark-desktop.png) |

<p align="center">
  <img src="docs/screenshots/home-light-phone.png" alt="Home on a phone" width="240">
  &nbsp;&nbsp;
  <img src="docs/screenshots/orders-dark-phone.png" alt="Orders on a phone, dark" width="240">
</p>

## Install

```sh
pip install "django-super-ui @ git+https://github.com/imggion/django-super-ui"
super-ui init            # in the folder with manage.py
python manage.py super_ui_doctor
python manage.py collectstatic
```

`super-ui init` makes three changes and shows you the diff before it writes anything. It keeps a
`.bak` copy of each file it edits, and running it again does nothing:

1. It puts `"super_ui"` in `INSTALLED_APPS`, before `django.contrib.admin`.
2. It adds the `request` context processor.
3. It adds a `SUPER_UI = {...}` block to your settings and
   `path("admin/", include("super_ui.urls"))` to your URLconf, just before `admin.site.urls`.

If you would rather do it by hand:

```python
INSTALLED_APPS = ["super_ui", "django.contrib.admin", ...]
TEMPLATES[0]["OPTIONS"]["context_processors"] += ["django.template.context_processors.request"]

# urls.py — same prefix as the admin, before it
urlpatterns = [
    path("admin/", include("super_ui.urls")),   # web manifest + service worker
    path("admin/", admin.site.urls),
]
```

`super_ui_doctor` and `manage.py check` explain anything that is off. Examples: the app listed
in the wrong order, another admin theme installed, a typo in a theme token, a model in `NAV` that
doesn't exist, or a template you override that hides the shell.

## Quick start

After `super-ui init`, the admin already wears the console look. Give it your name and colour:

```python
SUPER_UI = {
    "SITE_NAME": "Acme",
    "THEME": {"light": {"primary": "#7c3aed"}},
}
```

```sh
python manage.py runserver   # then open http://127.0.0.1:8000/admin/
```

You get one menu section per app, a home listing every page with your recent changes, ⌘K to jump
anywhere, and light, dark or system theme. From here, [group the menu](#menu), add
[widgets](#dashboard-widgets) to the home, or add [pages of your own](#your-own-pages).

## With an AI agent

Paste one of these into Claude Code, Codex, Cursor or any coding agent that works in your project.
Each prompt makes the agent read the package's reference first (`super-ui docs`), which ships
inside the package and covers every setting, API and component.

**Install it**

```text
Install django-super-ui in this Django project.
1. pip install "django-super-ui @ git+https://github.com/imggion/django-super-ui" (and add it to the
   project's requirements or pyproject the same way the other dependencies are declared).
2. Run `super-ui docs` and read it before going on.
3. If another admin theme is installed (unfold, jazzmin, grappelli, admin_interface…), tell me and
   wait before removing it.
4. Run `super-ui init --yes` from the folder that has manage.py.
5. Run `super-ui skill --agents-md` so future agents in this repo get the docs.
6. Run `python manage.py check` and `python manage.py super_ui_doctor`, and fix every super_ui.* message.
7. Show me the diff and tell me how to open the admin.
```

**Organise the menu**

```text
Using django-super-ui (read `super-ui docs`, section NAV), organise the admin menu of this project.
Read every admin.py and the models first. Group the registered models into 3 to 6 sections by what
people do with them, not by Django app, with a group heading where it helps, an icon per section
and per page, and settings-like models in a section pinned to the bottom. Add PALETTE_SEARCH for
the 1-3 models people look up most (only ones whose ModelAdmin has search_fields). Write it in
SUPER_UI["NAV"], then run `python manage.py check` until there are no super_ui.* messages.
```

**Build the dashboard**

```text
Using django-super-ui (read `super-ui docs`, sections "Dashboard widgets", "Charts", "Components"
and "Periods"), build the admin home of this project. Look at the models and propose 4-6 widgets:
a full-width strip of 3-5 key numbers with sparklines, one chart over time, one breakdown (donut
or meters) and one "needs a look" list linking to filtered change lists. Wait for my OK, then write
them in <app>/dashboard.py with their templates, list them in SUPER_UI["DASHBOARD"]["widgets"]
with periods ["today", "7", "30", "90"], keep queries to a few aggregates per widget, and check
the home page renders.
```

**Add a page of your own**

```text
Using django-super-ui (read `super-ui docs`, section "Pages of your own"), add an admin page
"<name>" that shows <what>. Use AdminPageView and a template extending super_ui/page.html, built
from aui-card / aui-grid / charts components only, with the permission <permission>. Route it
before admin.site.urls, add it to SUPER_UI["NAV"] with an icon, and check it renders.
```

**Match our brand**

```text
Using django-super-ui (read `super-ui docs`, section "Theme"), theme the admin with our brand:
primary colour <#hex>, brand colour <#hex>, site name "<name>", and this logo: <path to an SVG>.
Turn the logo into a template that uses currentColor and set LOGO_SVG to it. Check that light and
dark mode both read well.
```

**Fix what's wrong**

```text
The Django admin with django-super-ui doesn't look or behave right: <describe it>. Read
`super-ui docs` (section Troubleshooting), run `python manage.py super_ui_doctor`, find the cause
and fix it without overriding the admin's base templates.
```

### Give your agent the docs

```sh
super-ui docs              # the reference for agents: settings, APIs, components, recipes
super-ui docs --design     # the design system: tokens, every component's markup, motion
super-ui skill             # installs both as a skill in .claude/skills/django-super-ui/
super-ui skill --agents-md # …and adds a pointer for Codex, Cursor and others to AGENTS.md
```

The skill is picked up by Claude Code whenever a task touches the admin. Agents that read
`AGENTS.md` find the pointer there. Run `super-ui skill` again after upgrading.

## Configuration

Everything lives in one `SUPER_UI` dict in your settings, and every key is optional.

```python
from django.utils.translation import gettext_lazy as _

SUPER_UI = {
    "SITE_NAME": "Northwind",              # default: admin.site.site_header
    "SITE_TAG": "admin",                   # small badge after the name
    "LOGO_SVG": "myapp/logo.svg",          # a template inlined in the rail and at sign-in
    "THEME": {"light": {"primary": "#7c3aed", "brand": "#0d9488"}},
    "NAV": [...],                          # see Menu
    "ITEM_ICONS": {"shop.order": "receipt"},
    "PALETTE_SEARCH": [{"model": "shop.customer", "label": _("Search customers: “%s”")}],
    "DASHBOARD": {
        "subtitle": _("How the shop went {since}."),
        "periods": ["today", "7", "30", "90"],
        "widgets": ["shop.dashboard.numbers", "shop.dashboard.revenue",
                    "super_ui.dashboard.recent_changes_widget"],
    },
    "LOGIN": {"video": ["myapp/login.webm", "myapp/login.mp4"], "poster": "myapp/login.jpg"},
    "PWA": {"shortcuts": [(_("Orders"), "admin:shop_order_changelist")]},
}
```

| Key | Default | What it does |
|---|---|---|
| `SITE_NAME` | `admin.site.site_header` | The wordmark, the sign-in title and the app name |
| `SITE_TAG` | `None` | A badge after the name, e.g. `"admin"`, `"staging"` |
| `LOGO_SVG` / `LOGO` | a generic mark / `None` | An SVG template to inline, or a static image |
| `THEME` | `{}` | Tokens for `light` and `dark`, plus `radius`, `font`, `mono_font`, `wordmark_font` (see [Theming](#theming)) |
| `FONTS` | `"bundled"` | `"bundled"`, `"google"` or `"system"` |
| `EXTRA_CSS` / `EXTRA_JS` / `EXTRA_HEAD` | none | Your own static files, or a template included in `<head>` |
| `CSS` | `"super_ui/super_ui.css"` | The stylesheet; `super_ui_build_css` writes a project copy |
| `NAV` | `None` | The menu (see [Menu](#menu)). Accepts a dotted path to a list |
| `APP_ICONS` / `ITEM_ICONS` / `ICONS` | `{}` | Icons for automatic sections and for pages (`"app.model"` or `"url:name"`), plus your own SVG paths |
| `ROW_COUNTS` | `True` | Approximate row counts in the menu, on PostgreSQL only (they come from planner estimates and cost nothing) |
| `PALETTE_SEARCH` | the user model | Search rows in ⌘K: `[{"model", "label", "section", "param"}]`; `[]` for none |
| `DASHBOARD` | `{}` | `title`, `subtitle` (with `{since}` / `{label}`), `periods`, `default_period`, `widgets`, `directory` |
| `LOGIN` | `{}` | `video` (list), `image`, `poster`, `title` |
| `PWA` | enabled | `name`, `short_name`, `description`, `lang`, colours, `icons`, `shortcuts`, `ios_open_in_safari` |
| `TIME_ZONE` | `settings.TIME_ZONE` | The time zone for "today", hours and day buckets |
| `LANGUAGE` | `None` | Forces the admin's language. Needs `super_ui.middleware.AdminLanguageMiddleware`, after `LocaleMiddleware` |

`permission` (on pages, widgets and menu items) takes `"staff"`, `"superuser"`, a permission like
`"shop.view_order"`, or a callable `user -> bool`.

## Menu

Without `NAV` every app is a section. With it, you group pages by what people do:

```python
SUPER_UI["NAV"] = [
    {"key": "sales", "label": _("Sales"), "icon": "cart", "groups": [
        {"label": _("Orders"), "items": [
            "shop.order",                                   # a model
            ("shop.orderline", _("Order lines")),           # a model with its own label
            {"url": "sales_report", "label": _("Report"),   # any URL name
             "icon": "chart", "permission": "shop.view_order"},
        ]},
    ]},
    {"key": "team", "label": _("Team"), "icon": "users", "pin_bottom": True, "groups": [
        {"label": "", "items": ["auth.user", "auth.group"]},
    ]},
]
```

Each section is an icon in the rail; its groups and pages fill the panel beside it. Models you
leave out land in "Other", so nothing gets lost. Pages a user may not see are hidden, as in
Django's own app list. Every page also shows up in ⌘K and on the home page.

## Dashboard widgets

A widget is a function that returns its template's context, or `None` to stay hidden:

```python
# shop/dashboard.py
from super_ui import charts, periods
from super_ui.dashboard import widget

@widget("shop/widgets/revenue.html", width="two-thirds", permission="shop.view_order")
def revenue(request, period):
    rows = periods.grouped(Order.objects.all(), "created_at", period, total=Sum("total"))
    points = periods.series(period, rows, total="total")
    return {"chart": charts.bars(points, [charts.Series("total", "Revenue", "primary")], ticks=True)}
```

```django
{# shop/templates/shop/widgets/revenue.html #}
<section class="aui-card">
  <header><h2>Revenue</h2></header>
  {{ data.chart }}
</section>
```

Widths are `full`, `half`, `third` and `two-thirds`. `period` is the period picked at the top of
the home (`today`, `7`, `30`, `90`). You can list widgets in `DASHBOARD["widgets"]`, or import their
module, for instance from `admin.py`. Ready-made parts (stats strip, watch list, summary, tables)
are in [DESIGN.md §7](DESIGN.md#7-components).

## Charts

Charts are built in Python and printed in a template with `{{ chart }}`. They follow the theme,
show tooltips on hover and keyboard focus, and carry text alternatives.

| Call | Draws |
|---|---|
| `charts.sparkline(values)` | A small trend line, for the bottom of a number |
| `charts.bars(points, series, ticks=True)` | Columns over time, stacked when there are several series |
| `charts.donut(items)` | Shares of a whole, with a legend list |
| `charts.meters(rows)` | A ranked bar list with values and shares |
| `charts.split(parts)` | One bar shared out between parts |

Colours are tones, not hex: `primary`, `muted`, `good`, `warn`, `bad`, and `s1`…`s8` for
categories. `super_ui.periods` turns a queryset into hourly or daily points for the chosen period.
Every option is in [DESIGN.md §8](DESIGN.md#8-charts).

## Your own pages

```python
from super_ui.views import AdminPageView

class SalesReport(AdminPageView):
    template_name = "admin/shop/sales_report.html"   # {% extends "super_ui/page.html" %}
    title = "Sales report"
    permission = "shop.view_order"

urlpatterns = [path("admin/reports/sales/", SalesReport.as_view(), name="sales_report"), ...]  # before admin.site.urls
```

Then add `{"url": "sales_report"}` to `NAV`. The page shows up in the menu, in the palette and on
the home page, inside the same shell as the rest of the admin.

## Theming

```python
SUPER_UI["THEME"] = {
    "light": {"primary": "#7c3aed", "brand": "#0d9488"},  # primary alone derives hover, tint, links
    "dark": {"primary": "#a78bfa"},                         # optional
    "radius": "8px",
    "font": "'IBM Plex Sans', sans-serif",                  # load it with EXTRA_HEAD or EXTRA_CSS
}
```

Every colour is a `--aui-*` token with a light and a dark value, and Django's own admin variables
point at them, so third-party widgets follow the theme too. A typo in a token name is a system
check error. The full token table, typography, spacing and motion rules are in
[DESIGN.md](DESIGN.md).

## Commands

| Command | What it does |
|---|---|
| `super-ui init` | Installs the app in a project (see [Install](#install)). Options: `--project`, `--settings`, `--settings-file`, `--urls-file`, `--name`, `--yes`, `--no-backup` |
| `super-ui docs` | Prints the reference for coding agents (`--design` for the design system) |
| `super-ui skill` | Installs the reference as an agent skill in `.claude/skills/` (`--agents-md` adds a pointer to `AGENTS.md`) |
| `manage.py super_ui_doctor` | Lists every problem with the setup, and how to fix it |
| `manage.py super_ui_build_css` | Rebuilds the stylesheet with the `tw:` classes your templates use. Downloads Tailwind's standalone binary once. Options: `--watch`, `--extra my.css`, `--output` |
| `manage.py super_ui_eject admin/login.html` | Copies a template into your project to edit, with a marker so the checks know about it. `--list` shows them all |

## Try the demo

```sh
git clone https://github.com/imggion/django-super-ui && cd django-super-ui
python -m venv .venv && .venv/bin/pip install -e ".[dev]"
cd example && ../.venv/bin/python manage.py migrate && ../.venv/bin/python manage.py seed_demo
../.venv/bin/python manage.py runserver      # http://127.0.0.1:8000/admin/ — admin / admin
```

`SUPER_UI_LANGUAGE=it` runs the demo admin in Italian.

## Contributing

You need Python 3.10+. Install the package in editable mode with its dev tools, as in
[Try the demo](#try-the-demo), then:

| Command | Purpose |
| --- | --- |
| `.venv/bin/pytest` | Pages, units and the installer, against the demo project |
| `uvx ruff check .` | Lint |
| `scripts/build-css.sh` | Rebuild the stylesheet after editing `src/super_ui/static_src/super_ui.css` |
| `python scripts/design_tokens.py` | Refresh the token table in DESIGN.md (CI runs it with `--check`) |
| `python scripts/screenshots.py` | Refresh `docs/screenshots` from a running demo |

CI runs the tests on Django 5.2, 6.0 and 6.1. Strings live in `src/super_ui/locale`: run
`django-admin makemessages -l it` from `src/super_ui`, then `compilemessages`. Agents working on
this repository should read [AGENTS.md](AGENTS.md) first.

## Credits

Icons are from [Lucide](https://lucide.dev) (ISC licence). The bundled fonts are
[Inter](https://rsms.me/inter/) and [Geist Mono](https://vercel.com/font), both under the SIL Open
Font License 1.1; the licence files sit next to the fonts. The stylesheet is built with
[Tailwind CSS](https://tailwindcss.com).

## License

The project code is released under the MIT License. See [LICENSE](LICENSE). The bundled fonts and
icons keep their own licences (SIL OFL 1.1 and ISC), listed under [Credits](#credits).
