# Super UI design system

The console style for Django's admin: one rail of sections, the section's pages beside it, a top
bar with ⌘K, dense tables, chips for filters, and dashboards drawn on the server. This file is the
reference for anyone building on it: the tokens, every component with its markup, the charts,
motion, accessibility and how to extend it.

Every class and token starts with `aui` ("admin UI"). Utilities from Tailwind carry the `tw:`
prefix. Nothing here resets Django's own widgets, so third-party admin widgets keep working.

---

## 1. Principles

1. **Drop-in.** No `ModelAdmin` changes and no widget swaps. Every admin page keeps its Django
   hooks (actions, `list_editable`, inlines, popups, date hierarchy). The theme changes the layout
   and the look, not how Django behaves.
2. **Dense, quiet, legible.** 13px text, 30–36px rows, hairline borders, one action colour. Colour
   carries meaning (state, series), never decoration.
3. **Numbers are monospaced.** Values, counts, money, ids and axes use the mono font with tabular
   figures, so columns line up and changes are easy to spot.
4. **Light, dark, or like the system.** Every colour is a token with a light and a dark value. The
   choice is stored where Django's own toggle stores it (`localStorage.theme`).
5. **Server-drawn.** Charts are SVG and CSS that Python computes. No chart library, no build step,
   no JavaScript needed to read a page. The one script (`super_ui.js`, 10 KB, no dependencies)
   only adds the palette, the drawer, popovers and entrances.
6. **Works without configuration.** With no settings at all you get one section per app, a home
   listing every page, and recent changes. Settings only refine it.

## 2. Anatomy

```
┌────┬──────────────┬──────────────────────────────────────────────────────────────┐
│ ▣  │ Section      │ Home › Orders            [ Go to a page or search… ⌘K ]  ◐☀☾ │ ← top bar (48px, sticky)
│    ├──────────────┼──────────────────────────────────────────────────────────────┤
│ ⌂  │ GROUP        │ Orders                                         [+ Add order] │ ← page head
│ ▤ ▌│ ▸ Orders  963│ 730 results                                                  │
│ ◇  │   Lines  2.1k│ ┌──────────────────────────────────────────────────────────┐ │
│ ◌  │ GROUP        │ │ [⌕ Search orders…]  (Status: Shipped ▾) (Created ▾) ✕    │ │ ← bar: search + chips
│    │   Customers  │ ├──────────────────────────────────────────────────────────┤ │
│    │              │ │ ☐  Order   Customer    Status    Total     Created at ↓  │ │ ← table
│    │              │ │ ☐  #963    Yuki B.     Shipped   111.00    Dec 2, 11:31  │ │
│ ◎  │              │ ├──────────────────────────────────────────────────────────┤ │
│ (A)│              │ │ 0 of 100 selected [action ▾] Run      ‹ 1 2 3 … ›  730   │ │ ← footer (sticky)
└────┴──────────────┴──────────────────────────────────────────────────────────────┘
 rail   panel          content (24px padding)
 52px   228px
```

- **Rail** (`.aui-rail`): the logo, one icon per section, the account menu at the bottom.
  Sections with `pin_bottom` sit at the bottom, above the account.
- **Panel** (`.aui-panel`): the current section's pages in groups, with rough row counts.
- **Top bar** (`.aui-top`): breadcrumbs, the ⌘K button, the theme switch.
- **Content** (`#content`): the page. 24px padding, 72px at the bottom so the sticky footers never
  cover the last row.

Breakpoints: below **1100px** the panel becomes a drawer opened from the ☰ button. Tapping a rail
icon shows that section's pages without leaving the page. Below **720px** the rail slides in too,
change forms put labels above fields, the save bar fits on two rows, filter menus open as a sheet
from the bottom, and the pager shows only previous / current / next with big targets.

## 3. Tokens

Colours are CSS custom properties on `:root`, redefined for dark under
`@media (prefers-color-scheme: dark) :root:not([data-theme="light"])` and `:root[data-theme="dark"]`.
Every Django admin variable (`--primary`, `--body-fg`, `--hairline-color`, …) points at one of them,
so pages written against Django's variables follow the theme too.

<!-- tokens:start -->
| Token | Light | Dark | Role |
|---|---|---|---|
| `--aui-bg` | `#f7f7f8` | `#0b0b0c` | Page background |
| `--aui-panel` | `#ffffff` | `#111113` | Cards, tables, inputs' surroundings |
| `--aui-side` | `#fbfbfb` | `#111113` | Section panel |
| `--aui-rail` | `#ffffff` | `#070708` | Icon rail |
| `--aui-top` | `#f7f7f8` | `#0b0b0c` | Top bar |
| `--aui-raise` | `#f2f2f4` | `#17171a` | Raised: hover rows, chips, menus, tracks |
| `--aui-hover` | `#ebebee` | `#1e1e22` | Hover on raised things, the selected palette row |
| `--aui-fg` | `#0a0a0a` | `#ededed` | Text |
| `--aui-medium` | `#3f3f46` | `#c9c9ce` | Secondary text |
| `--aui-quiet` | `#6b6b72` | `#8b8b91` | Labels, inactive links |
| `--aui-dim` | `#9b9ba3` | `#5f5f66` | Hints, axes, counts |
| `--aui-line` | `#e6e6ea` | `#232327` | Card and section borders |
| `--aui-line-strong` | `#d4d4da` | `#303036` | Input and menu borders |
| `--aui-row-line` | `#efeff2` | `#1b1b1e` | Lines between table rows |
| `--aui-primary` | `#2563eb` | `#3b82f6` | Action colour: default buttons, links, the first chart series |
| `--aui-primary-hover` | `#1d4ed8` | `#2f6fd8` | Primary on hover |
| `--aui-primary-fg` | `#ffffff` | `=` | Text on primary |
| `--aui-accent-fg` | `#1d4ed8` | `#bcd6ff` | Text on a tint |
| `--aui-tint` | `rgb(37 99 235 / 0.08)` | `rgb(59 130 246 / 0.12)` | Selected rows, a set filter chip |
| `--aui-tint-line` | `rgb(37 99 235 / 0.35)` | `rgb(59 130 246 / 0.4)` | Border of a tint, focus ring |
| `--aui-foot-selected` | `#eef4ff` | `#142036` | Change-list footer while rows are selected |
| `--aui-link` | `#2563eb` | `#7cb4ff` | Links |
| `--aui-link-hover` | `#1d4ed8` | `#a9ceff` | Links on hover |
| `--aui-brand` | `var(--aui-primary)` | `=` | Logo, current-section marker, wordmark badge |
| `--aui-wordmark` | `#3f3f46` | `#d4d4d8` | Wordmark text |
| `--aui-good` | `#16a34a` | `#22c55e` | Positive numbers, additions |
| `--aui-warn` | `#ca8a04` | `#eab308` | Things to keep an eye on |
| `--aui-bad` | `#dc2626` | `#f87171` | Errors, losses, deletions |
| `--aui-button` | `#ffffff` | `#26262b` | Secondary buttons |
| `--aui-button-fg` | `#0a0a0a` | `#ffffff` | Text on secondary buttons |
| `--aui-button-hover` | `#f2f2f4` | `#303036` | Secondary buttons on hover |
| `--aui-shadow` | `rgb(15 15 20 / 0.14)` | `rgb(0 0 0 / 0.7)` | Shadows of floating things |
| `--aui-muted-series` | `#d4d4d8` | `#3f3f46` | The quiet chart series (costs, the rest) |
| `--aui-series-1` | `#2a78d6` | `#3987e5` | Chart category 1 |
| `--aui-series-2` | `#eb6834` | `#d95926` | Chart category 2 |
| `--aui-series-3` | `#1baf7a` | `#199e70` | Chart category 3 |
| `--aui-series-4` | `#eda100` | `#c98500` | Chart category 4 |
| `--aui-series-5` | `#e87ba4` | `#d55181` | Chart category 5 |
| `--aui-series-6` | `#008300` | `#0ca30c` | Chart category 6 |
| `--aui-series-7` | `#6250d6` | `#9085e9` | Chart category 7 |
| `--aui-series-8` | `#e34948` | `#e66767` | Chart category 8 |
| `--aui-login-bg` | `var(--aui-bg)` | `=` | Sign-in page background |
| `--aui-radius` | `10px` | `=` | Corner of cards and panels |
| `--aui-ease-out` | `cubic-bezier(0.16, 1, 0.3, 1)` | `=` | The curve of every entrance |
| `--aui-wordmark-font` | `var(--font-family-primary)` | `=` | Font of the wordmark and the sign-in title |
<!-- tokens:end -->

The table is generated from the stylesheet by `scripts/design_tokens.py`. CI fails if it is out of date.

### Theming a project

Set tokens in `SUPER_UI["THEME"]`. Names are the token without `--aui-` (underscores or dashes):

```python
SUPER_UI = {
    "THEME": {
        "light": {"primary": "#7c3aed", "brand": "#0d9488"},
        "dark": {"primary": "#a78bfa"},
        "radius": "8px",
        "font": "'IBM Plex Sans', sans-serif",   # load it with EXTRA_HEAD or EXTRA_CSS
        "mono_font": "'IBM Plex Mono', monospace",
        "wordmark_font": "'Fredoka', sans-serif",
    },
}
```

- Setting `primary` alone also derives `primary-hover`, `tint`, `tint-line`, `accent-fg`,
  `foot-selected`, `link` and `link-hover` with `color-mix()`. Set any of them to override.
- `primary` and `brand` set for light are used in dark too, unless `dark` sets its own.
- `brand` defaults to `primary`. Give it its own colour when the logo has one.
- Unknown tokens are a system check error (`super_ui.E003`), so a typo never silently does nothing.
- Values with `; { } < > \` are ignored, so a theme cannot inject CSS.

## 4. Typography

| Use | Font | Size / weight | Notes |
|---|---|---|---|
| Body, tables, forms | Inter (`--font-family-primary`) | 13px / 400, line-height 1.5 | `font-feature-settings: "tnum", "cv11"` |
| Page title (`h1`) | Inter | 20px / 600, −0.015em | One per page, in `.aui-page-head` |
| Card title (`.aui-card > header h2`) | Inter | 13px / 500 | Sentence case, no capitals |
| Group labels (`.aui-group-label`) | Inter | 10.5px / 500, uppercase, +0.07em | The only uppercase text |
| Table headers | Inter | 11.5px / 500, `--aui-dim` | No uppercase |
| Hints, notes, meta | Inter | 11.5–12px, `--aui-dim` | |
| Numbers (stats, money, counts, axes, ids, kbd) | Geist Mono (`--font-family-monospace`) | 11–40px / 500 | Stat 22px, headline value 32px, big number 40px |
| Wordmark | `--aui-wordmark-font` | 19px / 600 (26px at sign-in) | The project's name |

Fonts ship with the package (Inter and Geist Mono, SIL OFL 1.1, latin and latin-ext subsets).
`FONTS: "google"` loads them from Google Fonts instead. `"system"` uses the platform's fonts.

## 5. Shape, space, lines, elevation

- **Radius:** `--aui-radius` (10px) for cards, modules, the save bar and the change list; 7px for
  inputs and buttons; 6px for chips, menu items, rows in lists; 999px for dots and the avatar.
- **Spacing:** a 4px base. Inside cards 14px; between cards 16px; page padding 24px (12px on
  phones). Rows: 30px in lists, 36px in the change list, 34px in donut legends.
- **Lines:** `--aui-line` around cards and between sections, `--aui-row-line` between table rows,
  `--aui-line-strong` around inputs, menus and floating things.
- **Elevation:** flat by default. Only floating things get a shadow
  (`0 16px 40px -10px var(--aui-shadow)`): menus, tooltips, the palette, the save bar.

## 6. Layout

| Class | What it does |
|---|---|
| `.aui-page-head` | Title (`h1`) and subtitle (`.aui-sub`) on the left, actions (`.aui-page-actions`, `ul.object-tools`, `.aui-periods`) on the right |
| `.aui-stack` | A column of blocks 16px apart |
| `.aui-grid` | Two even columns, 16px gap. Modifiers: `.is-3` (three), `.is-wide` (3fr / 2fr), `.is-hero` (2fr / 3fr), `.is-fixed` (cards of one height, `--aui-card-h`, lists scroll inside) |
| `.aui-widgets` / `.aui-widget.is-{full,half,third,two-thirds}` | The home's six-column grid. A lone widget takes the full row |
| `.aui-tabs` | Sticky tabs to the sections of a long page, under the top bar (see §7.6) |

Grids collapse at 1100px (three → two, wide/hero → one) and at 720px (everything → one).

## 7. Components

Each component lists its markup. Copy it as is: the JavaScript and the entrance animations find
components by these classes.

### 7.1 Shell (provided by `admin/base.html`)

- **Rail link** `.aui-rail-link` with `data-tip` (tooltip), `.is-current` on the current section
  (a 2px brand bar on its left). Icons are 18px.
- **Panel item** `.aui-item`, `.is-active` + `aria-current="page"` on the current page. Icon 15px,
  label truncated, count in `.aui-count` (mono, dim).
- **Account menu** `details.aui-me > summary` (the initial on a brand→primary gradient) and
  `.aui-menu.aui-menu-up`: view site, docs, install the app, change password, log out.
- **Theme switch** `.aui-theme` with three `button[data-aui-theme="auto|light|dark"]`.
- **Palette** `dialog.aui-palette`: opened with ⌘K / Ctrl+K or `[data-aui-palette-open]`. It
  lists every page of the menu, filtered as you type (accents ignored, every word must match).
  Searches (`PALETTE_SEARCH`) come last and open the model's change list with `?q=`. ↑↓ choose,
  ↵ open, esc close.

### 7.2 Page head

```html
<div class="aui-page-head">
  <div><h1>Orders</h1><p class="aui-sub">730 results</p></div>
  <div class="aui-page-actions"><a class="button" href="…">Export</a></div>
</div>
```

### 7.3 Card

The basic surface. A header bar (42px) with a title on the left and meta, a legend or a link on the
right; then a body; optionally a footer.

```html
<section class="aui-card">
  <header><h2>Best sellers</h2><span class="aui-meta">revenue · share</span></header>
  <div class="aui-card-body">…</div>
  <footer class="aui-card-foot"><span>12 in stock</span><a href="…">All products →</a></footer>
</section>
```

- `.aui-note`: a dim explanatory line (12px). Inside a body, or directly in the card for a 14px inset.
- A header title may be a link: `<header><a href="…">{% aui_icon "chart" %}Sales</a></header>`.
- Django's `.module` (forms, inlines, tables) gets the same look.

### 7.4 Stats strip

Numbers worth a glance, each optionally linked and with a sparkline. Dividers are drawn so they
are right for any count and column number.

```django
{% include "super_ui/components/stats.html" with stats=stats %}
```

```python
stats = [{"label": "Revenue", "value": "€30,585", "note": "in the last 30 days", "url": "/admin/shop/order/",
          "spark": charts.sparkline(daily_revenue)},
         {"label": "Refunds", "value": "14", "tone": "bad"}]
```

`tone`: `good` or `bad` colours the value. Use it for meaning (a loss, errors), not emphasis.

### 7.5 Periods

```django
{% include "super_ui/components/periods.html" with choices=period_choices current=period.key param="period" %}
```

A segmented control of links (`?period=…`). The first label is in the text font ("Today"), the
others in mono ("7d", "30d", "90d"). `super_ui.periods` computes the period (§8.7).

### 7.6 Tabs

```html
<div class="aui-tabs" data-aui-tabs>
  <nav aria-label="Sections"><a href="#margin" class="is-on">Margin</a><a href="#customers">Customers</a></nav>
  <div class="aui-tabs-aside">{% include "super_ui/components/periods.html" with … %}</div>
</div>
```

Put it first in the page body: it sticks under the top bar and marks the section in view as you
scroll. Targets need an `id`; they get a scroll margin so the tabs never cover their title.

### 7.7 Buttons and object tools

- Primary: `input[type=submit].default`, `.button.default`, and `.object-tools a.addlink`
  (primary background with a white plus).
- Secondary: `.button`, `a.button`, `.object-tools a` (raised, strong border).
- Danger: Django's `.deletelink` (`--delete-button-bg`).
- Row action: `a.aui-row-action`, a small outlined button inside a table row (icon + label; the
  label hides on phones).

### 7.8 Forms

Fieldsets are cards, rows are separated by lines, labels are quiet, help is dim. The save bar
(`.submit-row`) sticks 12px above the bottom of the window with a shadow, so Save is always reachable.
Inputs: 7px radius, strong border, `--aui-bg` background, a 2px tint ring on focus.

### 7.9 Change list

The layout of every model list. All Django features keep working.

- **Bar** `.aui-cl-bar`: the search (`#toolbar.aui-search`, 300px, full width on phones) and the
  filters as chips.
- **Chip** `details.aui-chip[data-aui-chip]`: the filter's title, plus its value in `<b>` when set
  (`.is-set`, tinted). Its menu (`.aui-menu`) lists the choices with a ✓ on the selected one.
  Opening one closes the others; click outside or Esc closes it. `a.aui-chip-clear` resets every filter.
- **Table** `#result_list`: 36px rows, dim headers. The sorted column is in the text colour with ↑/↓
  and its priority when several columns are sorted. A cross appears on hover to stop sorting by it.
- **Footer** `.aui-cl-foot` (sticky): the actions (dimmed until a row is checked, then the footer
  is tinted) and the pager (`.aui-pages`, the current page filled with primary).
- `date_hierarchy` links sit under the bar as small raised pills.

### 7.10 Tables in cards

```html
<div class="aui-scroll is-tall"><table class="aui-table">
  <thead><tr><th>Customer</th><th class="is-num">Spent</th><th class="is-action"></th></tr></thead>
  <tbody><tr><td><a href="…">Ada Rossi</a></td><td class="is-num is-strong">€1,110</td>
             <td class="is-action">{% aui_id customer.uuid %}</td></tr></tbody>
</table></div>
```

Edge to edge in the card, sticky header. `.is-num` aligns right in mono; `.is-strong`, `.is-quiet`,
`.is-gain`, `.is-loss` colour a cell; `.is-hide-narrow` hides a column on phones. `.aui-scroll`
scrolls sideways; `.is-tall` also caps the height at 440px.

### 7.11 Small parts

| Part | Markup | Notes |
|---|---|---|
| Pill | `<span class="aui-pill">Pro</span>` | A plan, a country, a tag |
| Id | `{% aui_id value 8 %}` | Shows the first characters; a click shows the whole id, selects it and copies it ("Copied") |
| Watch list | `{% include "super_ui/components/watch.html" with items=items %}` | Things that need a look: a dot (`tone` warn/bad), label, hint, value |
| Summary | `{% include "super_ui/components/summary.html" with rows=rows total=total %}` | Label / value lines, mono values, a ruled total |
| Value | `<div class="aui-value is-good">€13,792<small>45% of revenue</small></div>` | A headline number (32px) |
| Big number | `<div class="aui-big"><strong>1,204</strong><span>visits today</span></div>` | Fills a card when a chart has nothing to show |
| Empty | `{% include "super_ui/components/empty.html" with text="No orders yet." big=True %}` | |
| kbd | `<kbd>⌘K</kbd>` | Mono, bordered |

### 7.12 Sign-in

Centred form, no card. Inputs 46px high with centred text, a full-width primary button. With
`LOGIN["video"]` or `LOGIN["image"]` the page splits: the picture fills the right half at 116% of
the page height and fades in under the form; on phones it becomes a band above the form. With
reduced motion the video stays on its first frame.

### 7.13 Installable app

`super_ui.urls` serves a web manifest and a service worker scoped to the admin. The account menu
then offers "Install …" where the browser supports it. On iPhone and iPad, which have no prompt,
it explains Share → Add to Home Screen. The worker caches nothing: it only shows an offline page
when the network is gone.

## 8. Charts

Built in Python, rendered by printing them (`{{ chart }}`). All of them follow the theme, have
text alternatives, and build up as their card enters the screen.

**Tones** colour every chart part: `primary`, `brand`, `muted` (the quiet series), `good`,
`warn`, `bad`, and the eight categories `s1`…`s8`. An element takes its colour from `--aui-c`,
which an `aui-tone-*` class sets.

Rules:
- One series → primary. Two (what is charged / what we bear) → primary + muted. Categories →
  `s1`…`s8` in order, the same category always in the same slot across pages.
- Never more than eight categories: group the rest as "Other" in `muted`.
- Tooltips repeat the legend's colours, so a chart is readable without the legend.

### 8.1 Sparkline

```python
charts.sparkline(values, tone="primary")
```

A 100×24 line of the values' shape (scaled to their maximum), for the bottom of a stat.

### 8.2 Bars

```python
charts.bars(points, [charts.Series("paid", "Paid", "primary", money),
                     charts.Series("refunded", "Refunded", "muted", money)],
            label="Revenue per day", ticks=True, height=180)
```

One column per point, stacked bottom up in series order, scaled to the tallest column. Each column
has a tooltip (title, one line per series, and the total when stacked) shown on hover or keyboard
focus. `ticks=True` adds gridlines and the top value. The axis shows the first and last labels
(`axis="all"` for every one, e.g. months). Points carry `day` (a date gives "Monday 2 December",
a datetime gives "14:00") or their own `title` and `axis`. `{{ chart.legend_chart }}` prints the
legend for the card's header. `gap` (px) widens the space between few columns.

### 8.3 Meters

```python
charts.meters([{"label": "Coffee", "value": 8239, "note": "59 sold", "url": "…"}], format=money)
```

A bar list: label (and a small note), a track filled against the largest value, the value and its
share of the total (`shares=False` hides it). Rows with `url` are links. On phones the track hides.

### 8.4 Split

```python
charts.split([{"label": "Cost", "value": cost, "tone": "muted"},
              {"label": "Margin", "value": margin, "tone": "good"}], format=money)
```

One 10px bar shared out between parts, with a legend. Negative parts count as zero.

### 8.5 Donut

```python
charts.donut([{"label": "Coffee", "value": 8239, "icon": "tag", "url": "…"}, …],
             label="Spend by category", format=money, legend=True, size=220)
```

A ring of shares with the total in the middle, and beside it the list: icon or swatch, label,
amount, share, and a link on hover. Hovering a row or a slice dims the others. `legend=False`
draws the ring alone (use `charts.legend(...)` under it).

### 8.6 Legend and numbers

`charts.legend([("Paid", "primary"), ("Refunded", "muted")])` prints swatches.
`charts.number(value, decimals=None)` writes a number as the active language does (12,345 /
12.345), with two decimals only when needed. Pass your own `format` callable for money.

### 8.7 Periods

```python
period = periods.from_request(request)          # ?period=today|7|30|90 → a dict
rows = periods.grouped(Order.objects.all(), "created_at", period, total=Sum("total"))
points = periods.series(period, rows, total="total")   # one point per hour (today) or day, zeros filled
```

`period` holds `key`, `start`, `hourly`, `days`, `buckets`, `tz`, `label` ("30 days") and
`since` ("in the last 30 days"). Time zone: `SUPER_UI["TIME_ZONE"]` or the active one.

## 9. Motion

- **Entrances:** cards rise 24px and settle (900ms, `--aui-ease-out` =
  `cubic-bezier(0.16, 1, 0.3, 1)`), 80ms apart in reading order, as they scroll into view. Inside
  them bars grow from the baseline in a ~0.5s sweep, sparklines and splits wipe in, tracks fill,
  donuts turn in, and rows rise one after another (35ms apart, at most 12).
- **Palette:** drops in (260ms), its rows follow (22ms apart); closing plays it backwards (150ms).
- **Small state changes** (hover, chips, tooltips): 120ms, colour and opacity only.
- **Reduced motion:** with `prefers-reduced-motion: reduce` nothing moves. Entrances are off, the
  palette appears at once, the sign-in video stays on its first frame. If the script never runs,
  hidden cards show after 2.5s anyway.
- Something focused is shown at once, without waiting for its entrance.

## 10. Accessibility

- Text tokens meet WCAG AA on their surfaces in both themes (`--aui-dim` is for non-essential
  hints only). Chart categories are told apart by colour-blind readers in adjacent pairs, and
  tooltips and legends always name the series.
- Every page has the skip link, landmarks (`aside` rail and panel, `header`, `main`, `nav` for
  breadcrumbs, pages and periods), `aria-current` on the current section, page and period.
- Charts have `role="img"` and a label; every bar is focusable with a text alternative
  (`aria-label`) and shows its tooltip on focus. Decorative SVG is `aria-hidden`.
- Popovers are native `<details>`, the palette and install help are native `<dialog>`, so focus and
  Esc work everywhere. Tap targets are at least 36px on phones.

## 11. Icons

Lucide outline icons (ISC licence), 24×24 viewBox drawn in `currentColor` with a 1.8 stroke:
`{% aui_icon "chart" 16 %}`. Sizes: 18 in the rail, 15 in panels and lists, 14 in the top bar and
small buttons, 12 in chips. The set is in `super_ui/icons.py`. Add your own with
`SUPER_UI["ICONS"] = {"rocket": '<path d="…"/>'}`. Pages get icons from `ITEM_ICONS`, then
built-in defaults (`auth.user` → user, …), then their section's icon. Automatic sections use
`APP_ICONS`, then defaults, then `grid`. Unknown names are a system check warning.

## 12. Writing

- Sentence case everywhere ("Best sellers", not "Best Sellers"); no full stops in titles.
- Say what a number is and over which period ("in the last 30 days", "per paid order").
- Hints explain, they do not repeat the label ("waiting for an answer").
- Buttons say what happens ("Run", "Install Northwind", "Clear filters").
- The UI ships in English and Italian; everything else follows Django's own translations.

## 13. Extending

| Need | How |
|---|---|
| A number, chart or list on the home | A widget: `@widget("template.html", width="half")` on a `(request, period)` function, listed in `DASHBOARD["widgets"]` |
| A page of your own in the shell | `super_ui.views.AdminPageView` + a template extending `super_ui/page.html` (blocks `page_title`, `page_sub`, `page_actions`, `page_body`); route it before `admin.site.urls`, list it in `NAV` as `{"url": "name"}` |
| `tw:` utilities in your templates | `python manage.py super_ui_build_css` builds a project copy of the stylesheet that includes them |
| Your own CSS rules | `--extra my.css` on the build (Tailwind syntax allowed), or `SUPER_UI["EXTRA_CSS"]` |
| Change a template deeply | `python manage.py super_ui_eject admin/login.html`, then compare after upgrades |
| Scripts and styles in your templates under a CSP | `<script{% aui_nonce %}>` adds Django's CSP nonce when there is one; `{% aui_media form.media %}` does the same for a form's media (6.1+) |
| Another language for the admin only | `SUPER_UI["LANGUAGE"] = "it"` + `super_ui.middleware.AdminLanguageMiddleware` |
