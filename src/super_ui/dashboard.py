"""The home page's widgets.

A widget is a function that returns the context of its template, or None to stay hidden::

    from super_ui.dashboard import widget

    @widget(template="admin/dashboard/sales.html", width="half", permission="superuser", order=10)
    def sales(request, period):
        return {"chart": charts.bars(...)}

Register it by importing its module (an app's admin.py is imported by the admin already) or by
listing its dotted path in SUPER_UI["DASHBOARD"]["widgets"], which also sets the order. The
template gets the returned dict as ``data``, plus ``widget``, ``period`` and ``request``.
Widths: "full", "half", "third", "two-thirds".
"""
from collections.abc import Callable
from dataclasses import dataclass

from django.contrib.admin.models import ADDITION, CHANGE, DELETION, LogEntry
from django.utils.module_loading import import_string
from django.utils.translation import gettext_lazy as _

from super_ui import conf
from super_ui.nav import allowed

WIDTHS = ("full", "half", "third", "two-thirds")


@dataclass
class Widget:
    func: Callable
    template: str
    width: str = "full"
    permission: object = None
    order: int = 100
    name: str = ""

    @property
    def path(self):
        return f"{self.func.__module__}.{self.func.__qualname__}"


_registry = {}


def widget(template, *, width="full", permission=None, order=100, name=""):
    if width not in WIDTHS:
        raise ValueError(f"width must be one of {WIDTHS}, not {width!r}")

    def register(func):
        entry = Widget(func=func, template=template, width=width, permission=permission, order=order,
                       name=name or func.__name__)
        _registry[entry.path] = entry
        func.super_ui_widget = entry
        return func

    return register


def registered():
    return sorted(_registry.values(), key=lambda entry: (entry.order, entry.path))


def configured():
    """The widgets to show, in order: the setting's list, or everything registered then recent changes."""
    paths = conf.get("DASHBOARD")["widgets"]
    if paths is None:
        entries = registered()
        recent = recent_changes_widget.super_ui_widget
        return [entry for entry in entries if entry is not recent] + [recent]
    entries = []
    for path in paths:
        if isinstance(path, str) and path in _registry:
            entries.append(_registry[path])
            continue
        func = import_string(path) if isinstance(path, str) else path
        entry = getattr(func, "super_ui_widget", None)
        if entry is None:
            raise TypeError(f"{path} is not decorated with @super_ui.dashboard.widget")
        entries.append(entry)
    return entries


def render_context(request, period):
    """[{widget, data}] for the widgets this user may see that have something to show."""
    shown = []
    for entry in configured():
        if not allowed(entry.permission, request.user):
            continue
        data = entry.func(request, period)
        if data is None:
            continue
        shown.append({"widget": entry, "data": data, "template": entry.template, "width": entry.width})
    return shown


VERBS = {
    ADDITION: (_("Added"), "is-add"),
    CHANGE: (_("Changed"), "is-change"),
    DELETION: (_("Deleted"), "is-del"),
}


def recent_changes(user, limit=8):
    """The user's last changes, one row per object (repeated edits fold into a count)."""
    rows, seen = [], {}
    for entry in LogEntry.objects.filter(user=user).select_related("content_type").order_by("-action_time")[:80]:
        key = (entry.content_type_id, entry.object_id, entry.action_flag)
        if key in seen:
            seen[key]["count"] += 1
            continue
        verb, tone = VERBS.get(entry.action_flag, VERBS[CHANGE])
        row = {
            "label": entry.object_repr, "url": None if entry.is_deletion() else entry.get_admin_url(),
            "type": str(entry.content_type.name).capitalize() if entry.content_type else "", "verb": verb,
            "tone": tone, "time": entry.action_time, "count": 1,
        }
        seen[key] = row
        rows.append(row)
        if len(rows) == limit:
            break
    return rows


@widget("super_ui/widgets/recent.html", width="third", order=1000, name="recent")
def recent_changes_widget(request, period):
    return {"rows": recent_changes(request.user)}
