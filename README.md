# django-super-ui

A console-style skin for Django's admin. It gives you a rail of sections and grouped pages, a ⌘K
palette, chip filters, a sticky action bar, light and dark themes, server-drawn charts, a widget
dashboard and an installable app. It adapts to your models with no changes to your `ModelAdmin`s.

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

- **Drop-in.** It overrides admin templates only. Actions, `list_editable`, inlines, popups,
  `date_hierarchy`, autocomplete and third-party widgets all keep working.
- **Works with zero settings.** By default you get one section per app, a home that lists every
  page, and your recent changes. One `SUPER_UI` dict refines the rest.
- **Charts without JavaScript.** Bars, sparklines, donuts, meters and split bars are computed in
  Python and drawn as SVG and CSS. Each one has tooltips, text alternatives, and entrance motion
  that respects reduced motion.
- **A design system**, documented in [DESIGN.md](DESIGN.md): tokens, components, charts, motion,
  accessibility.
- **No Node.** The stylesheet ships prebuilt. If your templates use the `tw:` utility classes,
  `manage.py super_ui_build_css` rebuilds the stylesheet with Tailwind's standalone binary.
- English and Italian. Fonts are bundled, so pages make no request to Google. Works under a strict
  Content Security Policy: every script and style carries Django's CSP nonce (6.0+). Supports Django
  5.2 LTS, 6.0 and 6.1 on Python 3.10+.

## Install

```bash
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

## Configure

Every key is optional.

```python
from django.utils.translation import gettext_lazy as _

SUPER_UI = {
    "SITE_NAME": "Northwind",              # default: admin.site.site_header
    "SITE_TAG": "admin",                   # small badge after the name
    "LOGO_SVG": "myapp/logo.svg",          # a template inlined in the rail and at sign-in
    "THEME": {"light": {"primary": "#7c3aed", "brand": "#0d9488"}, "dark": {"primary": "#a78bfa"}},

    "NAV": [                               # None = one section per app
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
    ],                                     # models you leave out land in "Other"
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
| `THEME` | `{}` | Tokens for `light` and `dark`, plus `radius`, `font`, `mono_font`, `wordmark_font`. Set `primary` alone and the rest is derived from it. See [DESIGN.md §3](DESIGN.md#3-tokens) |
| `FONTS` | `"bundled"` | `"bundled"`, `"google"` or `"system"` |
| `EXTRA_CSS` / `EXTRA_JS` / `EXTRA_HEAD` | none | Your own static files, or a template included in `<head>` |
| `CSS` | `"super_ui/super_ui.css"` | The stylesheet; `super_ui_build_css` writes a project copy |
| `NAV` | `None` | Sections → groups → items: `"app.model"`, `("app.model", label)`, or `{"url", "label", "icon", "permission", "args", "kwargs"}`. Accepts a dotted path to a list |
| `APP_ICONS` / `ITEM_ICONS` / `ICONS` | `{}` | Icons for automatic sections and for pages (`"app.model"` or `"url:name"`), plus your own SVG paths |
| `ROW_COUNTS` | `True` | Approximate row counts in the menu, on PostgreSQL only (they come from planner estimates and cost nothing) |
| `PALETTE_SEARCH` | the user model | Search rows in ⌘K: `[{"model", "label", "permission"}]`; `[]` for none |
| `DASHBOARD` | `{}` | `title`, `subtitle` (with `{since}` / `{label}`), `periods`, `default_period`, `widgets`, `directory` |
| `LOGIN` | `{}` | `video` (list), `image`, `poster`, `title` |
| `PWA` | enabled | `name`, `short_name`, `description`, `lang`, colours, `icons`, `shortcuts`, `ios_open_in_safari` |
| `TIME_ZONE` | `settings.TIME_ZONE` | The time zone for "today", hours and day buckets |
| `LANGUAGE` | `None` | Forces the admin's language. Needs `super_ui.middleware.AdminLanguageMiddleware`, after `LocaleMiddleware` |

`permission` (on pages, widgets and searches) takes `"staff"`, `"superuser"`, a permission like
`"shop.view_order"`, or a callable `user -> bool`.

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
module, for instance from `admin.py`. Charts, stats, watch lists, summaries and tables are covered in
[DESIGN.md §7–8](DESIGN.md#7-components).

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
the home page.

## Commands

| Command | What it does |
|---|---|
| `super-ui init` | Installs the app in a project (see above). Options: `--project`, `--settings`, `--settings-file`, `--urls-file`, `--name`, `--yes`, `--no-backup` |
| `manage.py super_ui_doctor` | Lists every problem with the setup, and how to fix it |
| `manage.py super_ui_build_css` | Rebuilds the stylesheet with the `tw:` classes your templates use. Downloads Tailwind's standalone binary once. Options: `--watch`, `--extra my.css`, `--output` |
| `manage.py super_ui_eject admin/login.html` | Copies a template into your project to edit, with a marker so the checks know about it. `--list` shows them all |

## Try the demo

```bash
git clone https://github.com/imggion/django-super-ui && cd django-super-ui
python -m venv .venv && .venv/bin/pip install -e ".[dev]"
cd example && ../.venv/bin/python manage.py migrate && ../.venv/bin/python manage.py seed_demo
../.venv/bin/python manage.py runserver      # http://127.0.0.1:8000/admin/ — admin / admin
```

`SUPER_UI_LANGUAGE=it` runs the demo admin in Italian.

## Develop

```bash
.venv/bin/pytest                         # pages, units, the installer
.venv/bin/ruff check .
scripts/build-css.sh                     # after editing src/super_ui/static_src/super_ui.css
python scripts/design_tokens.py          # refresh the token table in DESIGN.md
python scripts/screenshots.py            # docs/screenshots, from a running demo
```

Strings live in `src/super_ui/locale`. Run `django-admin makemessages -l it` from `src/super_ui`,
then `compilemessages`.

## Credits

Icons are from [Lucide](https://lucide.dev) (ISC licence). The bundled fonts are
[Inter](https://rsms.me/inter/) and [Geist Mono](https://vercel.com/font), both under the SIL Open
Font License 1.1; the licence files sit next to the fonts. The stylesheet is built with
[Tailwind CSS](https://tailwindcss.com).

## License

[MIT](LICENSE). The bundled fonts and icons keep their own licences (SIL OFL 1.1 and ISC), listed
above.
