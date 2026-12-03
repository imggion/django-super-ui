---
name: django-super-ui
description: Install, configure and extend django-super-ui, the console-style skin for Django's admin (package super_ui, settings dict SUPER_UI, CLI super-ui). Use when the task touches the Django admin's look, its menu (SUPER_UI["NAV"]), the admin home dashboard and its widgets, charts in the admin (super_ui.charts), custom admin pages (AdminPageView), the admin theme or colours, the admin sign-in page, or super_ui system checks (super_ui.E00x / W00x).
---

# django-super-ui

The project's Django admin uses **django-super-ui**. Before writing code for the admin, read
[REFERENCE.md](REFERENCE.md) in this folder. It holds the whole API: settings, the menu grammar,
widgets, pages, charts, components, checks and recipes. For visual details (tokens, every
component's markup, motion, accessibility), read [DESIGN.md](DESIGN.md).

The essentials:

- Look and behaviour come from `SUPER_UI` in settings and from templates the package overrides.
  Do not edit `ModelAdmin`s to change the look. Do not override `admin/base.html`,
  `base_site.html`, `index.html`, `change_list.html` or `login.html` in the project.
- `"super_ui"` stays before `"django.contrib.admin"` in `INSTALLED_APPS`.
- Home widgets: functions decorated with `@super_ui.dashboard.widget(template, width=…)` that take
  `(request, period)` and return a dict or `None`, listed in `SUPER_UI["DASHBOARD"]["widgets"]`.
- Charts: `super_ui.charts.bars / donut / meters / split / sparkline`, printed as `{{ chart }}`.
  Colours are tones (`primary`, `muted`, `good`, `warn`, `bad`, `s1`…`s8`), never hex.
- Custom pages: `super_ui.views.AdminPageView` + `{% extends "super_ui/page.html" %}`, routed
  before `admin.site.urls`, listed in `NAV` as `{"url": "<url name>"}`.
- After every change, run `python manage.py check` (or `python manage.py super_ui_doctor`) and
  fix any `super_ui.*` message before you finish.

If this folder looks out of date compared with the installed package (`super-ui version`), run
`super-ui skill` again.
