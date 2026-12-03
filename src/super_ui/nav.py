"""The admin menu: sections in the rail, each with its pages grouped in the side panel.

Built from the admin's own ``available_apps``, so permissions and the models a project hides from
the index are respected as they are. Without ``SUPER_UI["NAV"]`` every app is a section; with it,
pages are placed by ``app_label.model_name`` and a registered model that no section names lands in
"Other", so a new admin never disappears from the menu.

A NAV section::

    {"key": "billing", "label": "Billing", "icon": "card", "pin_bottom": False, "groups": [
        {"label": "Customers", "items": [
            "billing.subscription",                         # a model admin, its own name
            ("billing.invoice", "Invoices"),                # a model admin, renamed
            {"url": "sales_report", "label": "Report",      # any named URL
             "icon": "chart", "permission": "superuser"},   # "staff" | "superuser" | "app.perm" | callable(user)
        ]},
    ]}
"""
from django.core.cache import cache
from django.db import connection
from django.urls import NoReverseMatch, reverse
from django.utils.translation import gettext as _

from super_ui import conf, icons

COUNT_CACHE_SECONDS = 300
CACHE_KEY = "super_ui:row_estimates"


def _row_estimates(tables):
    """Rows per table from Postgres' planner statistics: one cheap query, cached, never a COUNT."""
    estimates = cache.get(CACHE_KEY)
    if estimates is None:
        estimates = {}
        if connection.vendor == "postgresql":
            with connection.cursor() as cursor:
                cursor.execute(
                    "SELECT c.relname, c.reltuples FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace "
                    "WHERE c.relkind = 'r' AND n.nspname = current_schema()"
                )
                estimates = {name: int(rows) for name, rows in cursor.fetchall() if rows >= 0}
        cache.set(CACHE_KEY, estimates, COUNT_CACHE_SECONDS)
    return {table: estimates.get(table) for table in tables}


def short_count(value):
    if value is None:
        return ""
    if value >= 1_000_000:
        return f"{value / 1_000_000:.1f}M".replace(".0M", "M")
    if value >= 10_000:
        return f"{value / 1000:.0f}k"
    if value >= 1000:
        return f"{value / 1000:.1f}k".replace(".0k", "k")
    return str(value)


def allowed(permission, user):
    """Who sees a page: None/"staff" anyone in the admin, "superuser", a permission name, or a callable."""
    if not permission or permission == "staff":
        return True
    if permission == "superuser":
        return user.is_superuser
    if callable(permission):
        return bool(permission(user))
    return user.has_perm(permission)


def _url_entry(entry, user):
    if not allowed(entry.get("permission"), user):
        return None
    try:
        url = reverse(entry["url"], args=entry.get("args", ()), kwargs=entry.get("kwargs"))
    except NoReverseMatch:
        return None
    return {"label": str(entry.get("label") or entry["url"]), "url": url, "count": "", "icon": entry.get("icon")}


def add_counts(sections):
    """Puts a rough row count on every model page of the given sections (proxies share a table, so skip them)."""
    if not conf.get("ROW_COUNTS"):
        return
    items = [item for section in sections for group in section["groups"] for item in group["items"]
             if item.get("model") and not item["model"]._meta.proxy]
    counts = _row_estimates({item["model"]._meta.db_table for item in items}) if items else {}
    for item in items:
        item["count"] = short_count(counts.get(item["model"]._meta.db_table))


def _item_icon(ref, fallback):
    return conf.get("ITEM_ICONS").get(ref) or icons.ITEM_ICONS.get(ref) or fallback


def _app_icon(app_label):
    return conf.get("APP_ICONS").get(app_label) or icons.APP_ICONS.get(app_label) or "grid"


def _automatic(apps):
    """One section per app, in the admin's own order."""
    sections = []
    for app in apps:
        items = []
        for model in app["models"]:
            ref = f"{app['app_label']}.{model['object_name'].lower()}"
            url = model.get("admin_url") or model.get("add_url")
            if url:
                items.append({"ref": ref, "label": str(model["name"]), "url": url, "model": model.get("model")})
        if items:
            sections.append({"key": app["app_label"], "label": str(app["name"]), "icon": _app_icon(app["app_label"]),
                             "groups": [{"label": "", "items": items}]})
    return sections


def _configured(nav, models, user, placed):
    sections = []
    for section in nav:
        built = []
        for group in section.get("groups", ()):
            items = []
            for entry in group.get("items", ()):
                if isinstance(entry, dict):
                    item = _url_entry(entry, user)
                    ref = f"url:{entry['url']}"
                else:
                    ref, label = entry if isinstance(entry, (tuple, list)) else (entry, None)
                    item = None
                    if ref in models:
                        placed.add(ref)
                        item = {**models[ref], "label": str(label or models[ref]["label"])}
                if item:
                    item["ref"] = ref
                    item["icon"] = item.get("icon") or _item_icon(ref, section.get("icon", "file"))
                    items.append(item)
            if items:
                built.append({"label": str(group.get("label") or ""), "items": items})
        if built:
            sections.append({"key": section["key"], "label": str(section["label"]), "icon": section.get("icon", "grid"),
                             "pin_bottom": section.get("pin_bottom", False), "groups": built})
    return sections


def build_nav(available_apps, request):
    """Sections for the rail and panel, the current one marked, and a flat list for the palette."""
    apps = list(available_apps or ())
    models = {}
    for app in apps:
        for model in app["models"]:
            url = model.get("admin_url") or model.get("add_url")
            if url:
                models[f"{app['app_label']}.{model['object_name'].lower()}"] = {
                    "label": str(model["name"]), "url": url, "model": model.get("model"),
                }

    nav = conf.resolve(conf.get("NAV"))
    if callable(nav):
        nav = nav(request)
    if nav is None:
        sections = _automatic(apps)
        for section in sections:
            for item in section["groups"][0]["items"]:
                item["icon"] = _item_icon(item["ref"], "file")
    else:
        placed = set()
        sections = _configured(nav, models, request.user, placed)
        leftovers = [{**models[ref], "ref": ref, "icon": _item_icon(ref, "file")}
                     for ref in sorted(models) if ref not in placed]
        if leftovers:
            sections.append({"key": "other", "label": _("Other"), "icon": "grid", "pin_bottom": False,
                             "groups": [{"label": "", "items": leftovers}]})

    index_url = reverse("admin:index")
    home = {"key": "home", "label": str(conf.get("DASHBOARD")["title"]), "icon": "home", "groups": [], "url": index_url}
    sections.insert(0, home)
    spacer_done = False
    for section in sections[1:]:
        section["url"] = section["groups"][0]["items"][0]["url"]
        section["spacer"] = bool(section.get("pin_bottom")) and not spacer_done
        spacer_done = spacer_done or section["spacer"]

    path = request.path
    current, best = home, 0
    for section in sections[1:]:
        for group in section["groups"]:
            for item in group["items"]:
                if path.startswith(item["url"]) and len(item["url"]) > best:
                    current, best = section, len(item["url"])
    for group in current["groups"]:
        for item in group["items"]:
            item["active"] = path.startswith(item["url"]) and len(item["url"]) == best

    add_counts(sections)
    palette = [
        {"label": item["label"], "section": section["label"], "url": item["url"]}
        for section in sections for group in section["groups"] for item in group["items"]
    ]
    return {"sections": sections, "current": current, "palette": palette}


def palette_searches(user):
    """The rows ⌘K adds for the typed text: a search in a model's change list the user may view."""
    from django.apps import apps
    from django.contrib.auth import get_user_model

    searches = conf.get("PALETTE_SEARCH")
    if searches is None:
        user_model = get_user_model()
        searches = [{"model": user_model._meta.label_lower, "label": _("Search users: “%s”"),
                     "section": str(user_model._meta.verbose_name_plural).capitalize()}]
    rows = []
    for search in searches:
        try:
            model = apps.get_model(search["model"])
            url = reverse(f"admin:{model._meta.app_label}_{model._meta.model_name}_changelist")
        except (LookupError, NoReverseMatch, ValueError):
            continue
        opts = model._meta
        if not (user.has_perm(f"{opts.app_label}.view_{opts.model_name}")
                or user.has_perm(f"{opts.app_label}.change_{opts.model_name}")):
            continue
        label = str(search.get("label") or _("Search %(name)s: “%%s”") % {"name": model._meta.verbose_name_plural})
        rows.append({"label": label, "section": str(search.get("section") or model._meta.verbose_name_plural).capitalize(),
                     "url": url, "param": search.get("param", "q")})
    return rows
