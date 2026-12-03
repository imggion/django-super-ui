# Changelog

## 0.1.0 — 2026-12-03

First release, extracted from the admin built for Avely and generalised so it works with any project.

- Console shell: icon rail, grouped section panel, top bar with breadcrumbs, ⌘K palette, theme
  switch (auto / light / dark), account menu. Drawer below 1100px, phone layout below 720px.
- Change list: chip filters, inline search, sticky footer with actions and pager, sort markers.
  Change forms: card fieldsets, sticky save bar. Sign-in page with an optional video or image.
- Menu built automatically (one section per app) or from `SUPER_UI["NAV"]`. URL pages have
  permissions, unplaced models land in "Other", rough row counts come from PostgreSQL.
- Theming through `--aui-*` tokens, with values derived from `primary` alone. Safe-value
  filtering. Bundled Inter and Geist Mono, or Google Fonts or system fonts.
- Server-drawn charts: sparkline, bars (stacked, ticks, tooltips), donut, meters, split, legend.
  Period helpers for hourly and daily series in a chosen time zone.
- Dashboard widgets with `@widget` (width, permission, order), the "All pages" directory and
  recent changes. `AdminPageView` and `super_ui/page.html` for your own pages.
- Installable app: web manifest, service worker with an offline page, install help for iOS.
- `super-ui init` installer (libcst, shows a diff, idempotent). `super_ui_doctor`,
  `super_ui_build_css` (Tailwind v4 standalone), `super_ui_eject`. System checks
  `super_ui.E001`–`E007` and `W001`–`W007`.
- English and Italian. `AdminLanguageMiddleware` sets a language just for the admin.
- Django 5.2, 6.0 and 6.1: the same look on all three, including 6.1's new breadcrumbs, page head
  and stacked form markup. CSP nonces on every script and style (`{% aui_nonce %}`, `{% aui_media %}`).
- DESIGN.md design system, the Northwind demo project, Playwright screenshots.
- Docs for coding agents: `super-ui docs` prints a reference that ships in the package, and
  `super-ui skill` installs it as a Claude Code skill (with `--agents-md`, a pointer in `AGENTS.md`).
  The README has ready-to-paste prompts.
