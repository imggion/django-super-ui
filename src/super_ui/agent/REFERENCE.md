# django-super-ui — reference for coding agents

You are working in a Django project that uses (or is about to use) **django-super-ui**, a
console-style skin for Django's admin. This file is everything you need to install it, configure
it and build on it. It ships inside the package: `super-ui docs` prints it, and
`super-ui docs --design` prints the design system (tokens, every component's markup, motion,
accessibility).

Package `django-super-ui` · module `super_ui` · settings dict `SUPER_UI` · CLI `super-ui` ·
CSS/JS prefix `aui-` · Django 5.2, 6.0, 6.1 · Python ≥ 3.10.

---

## 1. Mental model

- It **only overrides admin templates** and adds one stylesheet and one small script. Your
  `ModelAdmin`s, actions, inlines, `list_editable`, `date_hierarchy`, autocomplete and widgets
  keep working untouched. Never change a `ModelAdmin` to change the look.
- `"super_ui"` must sit **before** `"django.contrib.admin"` in `INSTALLED_APPS` so its templates win.
- All configuration is **one optional dict**, `SUPER_UI`, in settings. Every key has a default;
  with `SUPER_UI = {}` you get one menu section per app, a home listing every page, and recent changes.
- The home page is made of **widgets**: Python functions decorated with `@widget` that return a
  template context. Charts are **Python objects** that render themselves (`{{ chart }}`), drawn
  as SVG/CSS on the server. No JavaScript chart library is involved.
- Pages of your own (reports, tools) use `AdminPageView` and the template `super_ui/page.html`,
  so they get the rail, the menu, ⌘K and the theme.
- Configuration mistakes surface as Django **system checks** (`super_ui.E00x` / `W00x`), so run
  `python manage.py check` (or `super_ui_doctor`) after every change.

## 2. Install

```bash
pip install "django-super-ui @ git+https://github.com/imggion/django-super-ui"
super-ui init --yes                 # run where manage.py is; edits settings.py and urls.py
python manage.py super_ui_doctor    # must end with "no problems"
python manage.py collectstatic --noinput   # only if the project serves collected static files
```

`super-ui init` is idempotent and keeps `.bak` copies (`--no-backup` to skip). Without `--yes`
it prints the diff and asks. If it cannot find the settings, pass `--settings my_project.settings`
or `--settings-file path/to/settings.py` (and `--urls-file path/to/urls.py`). `--name "Acme"`
sets `SITE_NAME`.

What it does, if you must do it by hand:

```python
# settings.py
INSTALLED_APPS = ["super_ui", "django.contrib.admin", ...]           # super_ui FIRST
TEMPLATES[0]["OPTIONS"]["context_processors"] += ["django.template.context_processors.request"]
SUPER_UI = {"SITE_NAME": "Acme"}

# urls.py — same prefix as the admin, BEFORE admin.site.urls
from django.urls import include, path
urlpatterns = [
    path("admin/", include("super_ui.urls")),   # web manifest + service worker (installable app)
    path("admin/", admin.site.urls),
]
```

Optional, only to force a language in the admin alone:
`SUPER_UI["LANGUAGE"] = "it"` plus `"super_ui.middleware.AdminLanguageMiddleware"` in
`MIDDLEWARE` **after** `django.middleware.locale.LocaleMiddleware`.

Remove another admin theme (unfold, jazzmin, grappelli, admin_interface, …) from
`INSTALLED_APPS` first: they fight over the same templates (`super_ui.W001`).

## 3. Rules for agents

1. Read the project's models and `admin.py` files before writing `NAV`: every `"app_label.model_name"`
   must exist and be registered in the admin (`super_ui.W007` otherwise).
2. Put labels in settings through `gettext_lazy as _` if the project is translated; plain strings otherwise.
3. Do not override `admin/base.html`, `base_site.html`, `index.html`, `change_list.html` or
   `login.html` in the project (`super_ui.W002`). Use settings, widgets, `EXTRA_HEAD`/`EXTRA_CSS`,
   or, as a last resort, `python manage.py super_ui_eject <template>`.
4. Colours: use **tones** (`primary`, `brand`, `muted`, `good`, `warn`, `bad`, `s1`…`s8`) for chart
   parts and `--aui-*` tokens in CSS. Never hard-code hex colours in templates; they break dark mode.
5. Widgets and pages return **plain data** (numbers, strings, chart objects). Format money and
   numbers in Python (`charts.number`, or a `format=` callable), never in the template.
6. Widget functions run on every home page load. Keep them to a few aggregate queries
   (`aggregate`, `annotate`, `periods.grouped`); never loop over rows in Python.
7. Custom pages: route them **before** `admin.site.urls`, give them a URL `name`, then list them in
   `NAV` as `{"url": "<name>"}`.
8. Tailwind utilities in project templates must use the `tw:` prefix (`tw:mt-4`) and need
   `python manage.py super_ui_build_css` plus `SUPER_UI["CSS"]` pointing at the built file (the
   command prints the value). Prefer the `aui-*` components below; they need no build.
9. After changes: `python manage.py check`, then open `/admin/` (and a change list, a change form)
   to confirm. The tests of a project usually do not cover templates.

## 4. `SUPER_UI` settings (every key optional)

| Key | Default | Meaning |
|---|---|---|
| `SITE_NAME` | `admin.site.site_header` | Wordmark, sign-in title, installed app name |
| `SITE_TAG` | `None` | Small badge after the name: `"admin"`, `"staging"` |
| `LOGO_SVG` | `"super_ui/logo.svg"` | A **template** path whose SVG is inlined (use `currentColor`; 24×24 viewBox) |
| `LOGO` | `None` | A **static** image path, used instead of `LOGO_SVG` |
| `THEME` | `{}` | `{"light": {token: value}, "dark": {...}, "radius", "font", "mono_font", "wordmark_font"}` (§11) |
| `FONTS` | `"bundled"` | `"bundled"` (Inter + Geist Mono shipped), `"google"`, `"system"` |
| `EXTRA_CSS` / `EXTRA_JS` | `[]` | Static paths loaded after the theme / after `super_ui.js` |
| `EXTRA_HEAD` | `None` | A template included at the end of `<head>` |
| `CSS` | `"super_ui/super_ui.css"` | The stylesheet (point it at the `super_ui_build_css` output) |
| `NAV` | `None` | The menu (§5). `None` = one section per app. May be a dotted path to a list |
| `APP_ICONS` | `{}` | `{"app_label": "icon"}` for automatic sections |
| `ITEM_ICONS` | `{}` | `{"app_label.model_name": "icon"}` or `{"url:<url name>": "icon"}` |
| `ICONS` | `{}` | Extra icons: `{"name": '<path d="…"/>'}` (24×24, stroked, Lucide style) |
| `ROW_COUNTS` | `True` | Approximate row counts in the menu (PostgreSQL only; free planner estimates) |
| `PALETTE_SEARCH` | user model | ⌘K search rows: `[{"model": "app.model", "label": "Search orders: “%s”", "section", "param": "q"}]`; `[]` = none |
| `DASHBOARD` | see below | The home page |
| `LOGIN` | see below | The sign-in page |
| `PWA` | see below | The installable app |
| `TIME_ZONE` | `settings.TIME_ZONE` | Zone for "today", hours and day buckets |
| `LANGUAGE` | `None` | Force the admin's language (needs `AdminLanguageMiddleware`) |

`DASHBOARD`:

| Key | Default | Meaning |
|---|---|---|
| `title` | `"Overview"` | Home title |
| `subtitle` | `None` | May contain `{since}` ("in the last 30 days") and `{label}` ("30 days") |
| `periods` | `None` | e.g. `["today", "7", "30", "90"]`: shows period tabs; widgets get the chosen one |
| `default_period` | `"30"` | |
| `widgets` | `None` | Dotted paths, in order. `None` = every registered widget by `order`, then recent changes |
| `directory` | `True` | The "all pages" cards under the widgets |

`LOGIN`: `video` (list of static paths, webm first), `image` (static path), `poster`, `title`.

`PWA`: `enabled` (True), `name`, `short_name`, `description`, `lang`, `background_color`,
`theme_color`, `dark_theme_color`, `icons` (`favicon`, `apple_touch`, `192`, `512`,
`maskable_192`, `maskable_512` static paths), `shortcuts` (`[(label, url name), …]`),
`ios_open_in_safari` (True only if the admin sits behind HTTP basic auth).

Unknown keys are warned about (`super_ui.W005`).

## 5. `NAV` — the menu

A list of **sections** (one icon each in the rail). Each section has **groups**; each group has
**items**. Models you do not place land in an automatic "Other" section, so nothing is ever lost.

```python
from django.utils.translation import gettext_lazy as _

SUPER_UI = {"NAV": [
    {"key": "sales", "label": _("Sales"), "icon": "cart", "groups": [
        {"label": _("Reports"), "items": [
            {"url": "sales_report", "label": _("Sales report"), "icon": "chart",
             "permission": "shop.view_order"},                 # any named URL
        ]},
        {"label": _("Orders"), "items": [
            "shop.order",                                      # a registered model
            ("shop.orderline", _("Order lines")),              # a model with its own label
        ]},
    ]},
    {"key": "team", "label": _("Team"), "icon": "users", "pin_bottom": True, "groups": [
        {"label": "", "items": ["auth.user", "auth.group"]},   # "" = no group heading
    ]},
]}
```

- Section keys: `key` and `label` (required; `key` unique, not `"home"` or `"other"`), `icon`,
  `groups`, `pin_bottom` (sits at the bottom of the rail, above the account).
- URL items: `url` (URL name), `label`, `icon`, `permission`, `args`, `kwargs`. Items whose URL
  does not resolve, or whose permission fails, are hidden.
- `permission` everywhere (items, widgets, searches, pages): `None`/`"staff"`, `"superuser"`,
  `"app.codename"`, or a callable `user -> bool`.
- Model items appear only if the user may view the model, exactly like Django's own app list.
- Structural mistakes are errors (`super_ui.E005`–`E007`); unknown icons are warnings (`W006`).

Icons (Lucide): `activity`, `arrow`, `at`, `bell`, `book`, `bot`, `box`, `building`, `calendar`,
`card`, `cart`, `chart`, `check`, `clock`, `cog`, `coins`, `copy`, `database`, `device`, `down`,
`download`, `ext`, `eye`, `file`, `flag`, `form`, `gift`, `globe`, `grid`, `history`, `home`,
`image`, `inbox`, `key`, `layers`, `layout`, `link`, `list`, `lock`, `mail`, `menu`, `message`,
`monitor`, `moon`, `music`, `out`, `percent`, `pie`, `plus`, `receipt`, `repeat`, `search`,
`send`, `share`, `shield`, `sliders`, `spark`, `star`, `sun`, `tag`, `ticket`, `truck`, `user`,
`users`, `wallet`, `x`, `zap`. Add your own with `SUPER_UI["ICONS"]`.

## 6. Dashboard widgets

```python
# myapp/dashboard.py
from django.db.models import Count, Sum
from django.urls import reverse
from django.utils.translation import gettext as _

from super_ui import charts, periods
from super_ui.dashboard import widget

from .models import Order


def money(value):
    return f"€{charts.number(value or 0, 0)}"


@widget("myapp/widgets/numbers.html", width="full", order=10)
def numbers(request, period):
    orders = Order.objects.filter(created_at__gte=period["start"])
    rows = periods.grouped(Order.objects.all(), "created_at", period, revenue=Sum("total"), n=Count("id"))
    points = periods.series(period, rows, revenue="revenue", n="n")
    revenue = orders.aggregate(v=Sum("total"))["v"] or 0
    return {"stats": [
        {"label": _("Revenue"), "value": money(revenue), "note": period["since"],
         "url": reverse("admin:myapp_order_changelist"),
         "spark": charts.sparkline([p["revenue"] for p in points])},
        {"label": _("Orders"), "value": charts.number(orders.count()),
         "spark": charts.sparkline([p["n"] for p in points], tone="s3")},
    ]}


@widget("myapp/widgets/revenue.html", width="two-thirds", order=20, permission="myapp.view_order")
def revenue(request, period):
    rows = periods.grouped(Order.objects.all(), "created_at", period, total=Sum("total"))
    points = periods.series(period, rows, total="total")
    if not any(p["total"] for p in points):
        return None                                   # None = the widget stays hidden
    return {"chart": charts.bars(points, [charts.Series("total", _("Revenue"), "primary", money)],
                                 label=_("Revenue per day"), ticks=True, height=180)}
```

```django
{# myapp/templates/myapp/widgets/numbers.html #}
{% include "super_ui/components/stats.html" with stats=data.stats %}

{# myapp/templates/myapp/widgets/revenue.html #}
{% load i18n %}<section class="aui-card">
  <header><h2>{% translate 'Revenue per day' %}</h2>{{ data.chart.legend_chart }}</header>
  {{ data.chart }}
</section>
```

- `@widget(template, *, width="full", permission=None, order=100, name="")`. Widths: `full`,
  `half`, `third`, `two-thirds` (a 6-column grid; a lone widget takes the full row).
- The function gets `(request, period)` and returns a dict (the template's `data`) or `None`.
- The template also gets `widget`, `period` and the whole request context.
- Register it by importing its module where Django loads it: list the dotted path in
  `SUPER_UI["DASHBOARD"]["widgets"]` (this also sets the order; recommended), or import the module
  from the app's `admin.py`. A path that is not decorated raises `TypeError` at startup.
- Add `"super_ui.dashboard.recent_changes_widget"` to the list to keep "Recent changes".
- Most widgets are one `aui-card` (§9). A full-width numbers strip is just the stats component.

## 7. Pages of your own

```python
# myapp/views.py
from super_ui import charts, periods
from super_ui.views import AdminPageView


class SalesReport(AdminPageView):
    template_name = "admin/myapp/sales_report.html"
    title = "Sales report"            # may be gettext_lazy
    subtitle = None
    permission = "myapp.view_order"   # "staff" (default) | "superuser" | perm | callable

    def get_context_data(self, **kwargs):
        period = periods.from_request(self.request)
        return {**super().get_context_data(**kwargs), "period": period,
                "period_choices": periods.choices(), "chart": charts.donut([...])}


# urls.py — before admin.site.urls
urlpatterns = [
    path("admin/reports/sales/", SalesReport.as_view(), name="sales_report"),
    path("admin/", include("super_ui.urls")),
    path("admin/", admin.site.urls),
]
```

```django
{# templates/admin/myapp/sales_report.html #}
{% extends "super_ui/page.html" %}
{% load i18n super_ui %}
{% block page_actions %}{% include "super_ui/components/periods.html" with choices=period_choices current=period.key param="period" %}{% endblock %}
{% block page_body %}
<div class="aui-stack">
  <div class="aui-grid is-wide">
    <section class="aui-card"><header><h2>{% translate 'By category' %}</h2></header>
      <div class="aui-card-body">{{ chart }}</div></section>
    <section class="aui-card">…</section>
  </div>
</div>
{% endblock %}
```

Blocks of `super_ui/page.html`: `page_head` (the whole head), `page_title`, `page_sub`,
`page_actions`, `page_body`, `page_crumbs` (extra breadcrumb steps, e.g.
`{% block page_crumbs %} › <a href="…">Reports</a>{% endblock %}`).
Non-staff users are sent to the admin login; staff without the permission get 403.
Then add `{"url": "sales_report", "label": …, "icon": "chart"}` to `NAV`. The page also appears
in ⌘K and on the home directory.

## 8. Charts — `from super_ui import charts`

All return objects you print in a template (`{{ chart }}`). Values may be `int`, `float`,
`Decimal` or `None` (= 0). `format` is a callable `value -> str` (default: `charts.number`).

| Call | Use |
|---|---|
| `charts.number(value, decimals=None)` | Localised number: `12,345` / `12.345`; two decimals only when needed |
| `charts.sparkline(values, tone="primary", label="")` | A 100×24 trend line for a stat |
| `charts.bars(points, series, *, label="", title=None, axis="ends", axis_label=None, height=140, ticks=False, tick_format=None, total=None, total_label="Total", gap=None, legend=None)` | Columns over time, stacked when several series. `chart.legend_chart` prints its legend |
| `charts.Series(key, label="", tone="primary", format=None)` | A series of `bars` (tuples `(key, label[, tone])` also work) |
| `charts.donut(items, *, label="", total=None, total_label="Total", format=None, legend=True, size=220)` | Shares of a whole with a legend list. Items: `label`, `value`, optional `tone`, `url`, `icon` |
| `charts.meters(rows, *, tone="primary", format=None, shares=True)` | Ranked bar list. Rows: `label`, `value`, optional `note`, `url` |
| `charts.split(parts, *, label="", format=None)` | One bar split into parts. Parts: `label`, `value`, optional `tone` |
| `charts.legend([(label, tone), …])` | Swatches, e.g. for a card header |

`bars` points are dicts with each series' key, plus `"day"` (a `date` gives "Monday 2 December",
a `datetime` gives "14:00") or your own `"title"` (tooltip) and `"axis"` (axis label).
`axis="all"` labels every column (months), `None` hides the axis.

Tones: `primary` (the one series), `muted` (the quiet second series: refunds, costs, the rest),
`good` / `warn` / `bad` (meaning), `brand`, and `s1`…`s8` for categories (donut slices take
them in order). More than eight categories: group the tail as "Other" with tone `muted`.

## 9. Components (markup and includes)

Includes (pass data, get the console look):

```django
{% include "super_ui/components/stats.html" with stats=stats %}
  {# stats: [{label, value, note?, url?, tone?: "good"|"bad", spark?: charts.sparkline(...)}] #}
{% include "super_ui/components/watch.html" with items=items %}
  {# items: [{label, value, hint?, url?, tone?: "warn"|"bad"}] — things that need a look #}
{% include "super_ui/components/summary.html" with rows=rows total=total %}
  {# rows: [{label, value}], total: {label, value} or None #}
{% include "super_ui/components/periods.html" with choices=choices current=period.key param="period" %}
{% include "super_ui/components/tabs.html" with tabs=tabs aside=aside_html %}
  {# tabs: [(anchor, label)]; targets need id="anchor"; put it first in page_body #}
{% include "super_ui/components/empty.html" with text="No orders yet." big=True %}
{% aui_id obj.uuid 8 %}   {# long id: shows 8 chars, click shows all and copies #}
{% aui_icon "chart" 16 %} {# inline SVG icon #}
```

Markup (classes to use directly):

```html
<div class="aui-stack">                         <!-- vertical rhythm, 16px -->
  <div class="aui-grid">…</div>                 <!-- 2 columns; .is-3, .is-wide (3/2), .is-hero (2/3), .is-fixed -->
  <section class="aui-card">
    <header><h2>Title</h2><span class="aui-meta">meta</span></header>
    <div class="aui-card-body">…</div>
    <p class="aui-note">A dim explanatory line.</p>
    <footer class="aui-card-foot"><span>12 in stock</span><a href="…">All products →</a></footer>
  </section>
</div>

<div class="aui-scroll is-tall"><table class="aui-table">
  <thead><tr><th>Customer</th><th class="is-num">Spent</th></tr></thead>
  <tbody><tr><td><a href="…">Ada</a></td><td class="is-num is-strong">€1,110</td></tr></tbody>
</table></div>
<!-- cell modifiers: is-num, is-strong, is-quiet, is-gain, is-loss, is-hide-narrow, is-action -->

<span class="aui-pill">Pro</span>
<div class="aui-value is-good">€13,792<small>45% of revenue</small></div>
<div class="aui-big"><strong>1,204</strong><span>visits today</span></div>
<a class="button" href="…">Secondary</a> <a class="button default" href="…">Primary</a>
<a class="aui-row-action" href="…">{% load super_ui %}{% aui_icon "eye" 14 %}<span>Open</span></a>
<kbd>⌘K</kbd>
```

The full catalogue, with every state, is in DESIGN.md (`super-ui docs --design`).

## 10. Template tags and filters (`{% load super_ui %}`)

| Tag / filter | Does |
|---|---|
| `{% aui_icon name size %}` | Inline SVG icon |
| `{% aui_id value length %}` | Folding, copyable id |
| `{% aui_static path %}` | Static URL with a content hash (cache-busting) |
| `{% aui_sparkline values tone %}` | A sparkline from a list |
| `{% aui_nonce %}` | ` nonce="…"` when the request has a CSP nonce: `<script{% aui_nonce %}>` |
| `{% aui_media form.media %}` | A form's media with the CSP nonce (Django 6.1+) |
| `{{ dt\|aui_ago }}` | "5 min ago", "yesterday", "3 months ago" |

## 11. Theme

```python
SUPER_UI = {"THEME": {
    "light": {"primary": "#7c3aed", "brand": "#0d9488"},   # primary alone derives tint, hover, links…
    "dark": {"primary": "#a78bfa"},                          # optional; otherwise light's primary/brand
    "radius": "8px",
    "font": "'IBM Plex Sans', sans-serif",                   # load it with EXTRA_HEAD / EXTRA_CSS
    "mono_font": "'IBM Plex Mono', monospace",
    "wordmark_font": "'Fredoka', sans-serif",
}}
```

Token names are the CSS variables without `--aui-` (dashes or underscores): `bg`, `panel`,
`side`, `rail`, `top`, `raise`, `hover`, `fg`, `medium`, `quiet`, `dim`, `line`, `line-strong`,
`row-line`, `primary`, `primary-hover`, `primary-fg`, `accent-fg`, `tint`, `tint-line`,
`foot-selected`, `link`, `link-hover`, `brand`, `wordmark`, `good`, `warn`, `bad`, `button`,
`button-fg`, `button-hover`, `shadow`, `muted-series`, `series-1`…`series-8`, `login-bg`.
Unknown names are an error (`super_ui.E003`); values containing `; { } < > \` are ignored.
In CSS of your own, use `var(--aui-…)` so light and dark both work.

## 12. Commands

| Command | Does |
|---|---|
| `super-ui init [--yes] [--settings M] [--settings-file F] [--urls-file F] [--name N] [--no-backup]` | Installs into a project |
| `super-ui docs [--design] [--path]` | Prints this reference (or the design system, or where the file is) |
| `super-ui skill [--dir D] [--agents-md]` | Installs this reference as an agent skill in the project (see below) |
| `super-ui version` | Version |
| `python manage.py super_ui_doctor` | Lists every setup problem with its fix |
| `python manage.py super_ui_build_css [--watch] [--extra my.css] [--output PATH]` | Rebuilds the stylesheet with the project's `tw:` classes (downloads Tailwind's standalone binary once) |
| `python manage.py super_ui_eject [--list] [--to DIR] [--force] <template>…` | Copies a template into the project to edit, with a marker so checks know |

`super-ui skill` writes `.claude/skills/django-super-ui/` (`SKILL.md`, `REFERENCE.md`,
`DESIGN.md`). `--dir` chooses another skills folder; `--agents-md` also adds a short section to
the project's `AGENTS.md` pointing agents at `super-ui docs`. Run it again after upgrading.

## 13. System checks

| ID | Meaning → fix |
|---|---|
| `super_ui.E001` | `super_ui` is after `django.contrib.admin` → move it before |
| `super_ui.E002` | `request` context processor missing → add it |
| `super_ui.E003` | Unknown `THEME` token → see §11 |
| `super_ui.E004` | Bad `FONTS` value → `"bundled"`, `"google"` or `"system"` |
| `super_ui.E005` | A `NAV` section without `key` or `label` |
| `super_ui.E006` | A section `key` used twice, or `"home"`/`"other"` (reserved) |
| `super_ui.E007` | A `NAV` item given as a dict without `url` |
| `super_ui.W001` | Another admin theme installed → remove it |
| `super_ui.W002` | The project overrides a template the shell needs → delete it, or eject properly |
| `super_ui.W003` | Untested Django version → check change lists and forms by eye |
| `super_ui.W004` | `super_ui.urls` not mounted while `PWA` is on → add the URL, or `PWA: {"enabled": False}` |
| `super_ui.W005` | Unknown `SUPER_UI` key → typo |
| `super_ui.W006` | Unknown icon → see §5 or add it to `ICONS` |
| `super_ui.W007` | `NAV` names a model that does not exist or is not registered |

## 14. Recipes

- **Group the menu by job, not by app**: read every `admin.site.register` / `@admin.register`,
  group models into 3–6 sections by what people do (Sales, Catalogue, Support, Team…), put
  settings-like models in a `pin_bottom` section, give each section an icon, then `check`.
- **KPI strip**: one `width="full"` widget returning `stats` (§6), 3–5 numbers, each with
  `note=period["since"]` and a `spark`.
- **Revenue over time**: `periods.grouped` + `periods.series` + `charts.bars` (§6). Two series
  (paid `primary`, refunded `muted`) stack.
- **Breakdown**: `charts.donut` for ≤ 8 categories, `charts.meters` for a ranked list.
- **Needs attention**: `watch.html` items with counts, `tone="warn"`/`"bad"`, and `url` to the
  filtered change list (`reverse("admin:app_model_changelist") + "?status__exact=open"`).
- **Brand**: `THEME["light"]["primary"]` (actions, charts) and `["brand"]` (logo, marker); a logo
  SVG template with `fill="currentColor"` or `stroke="currentColor"` in `LOGO_SVG`.
- **Search from ⌘K**: `PALETTE_SEARCH` entries for the 1–3 models people look up most (the model
  admin needs `search_fields`).

## 15. Periods — `from super_ui import periods`

| Call | Returns |
|---|---|
| `periods.from_request(request)` | The period chosen with `?period=` (falls back to `default_period`) |
| `periods.window(key)` | Same, from a key: `"today"`, `"7"`, `"30"`, `"90"`, … |
| `periods.choices()` | `[(key, label)]` for the period tabs |
| `periods.grouped(qs, "datetime_field", period, **aggregates)` | `{bucket: row}`: filtered to the period, grouped by hour (today) or day |
| `periods.series(period, rows, **{name: column})` | One point per bucket, zeros filled: `[{"day": bucket, name: value}]` |

A period is a dict: `key`, `start` (aware datetime), `hourly`, `days`, `buckets`, `tz`,
`label` ("30 days"), `since` ("in the last 30 days").

## 16. Troubleshooting

| Symptom | Cause |
|---|---|
| The admin looks like stock Django | `super_ui` after `django.contrib.admin`, or static files not collected/served |
| Menu empty or missing models | The user lacks view permission, or `NAV` keys are wrong (`check`) |
| A widget does not show | Not in `DASHBOARD["widgets"]`, returned `None`, or its `permission` failed |
| `TypeError: … is not decorated` at startup | A path in `DASHBOARD["widgets"]` points to a plain function |
| Custom page 404 or wrong shell | Its URL is after `admin.site.urls`, or the template does not extend `super_ui/page.html` |
| `tw:` classes have no effect | Run `super_ui_build_css` and set `SUPER_UI["CSS"]` to its output |
| Install button never appears | `super_ui.urls` not mounted (W004), or the site is not on HTTPS |
