"""Periods for dashboards: today (by the hour) or the last N days (by the day), and series over them.

    period = periods.from_request(request)           # ?period=today|7|30|90, from SUPER_UI["DASHBOARD"]
    rows = periods.grouped(Order.objects.all(), "created_at", period, total=Sum("amount"))
    points = periods.series(period, rows, total="total")   # one point per bucket, zeros filled in
"""
from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

from django.db.models.functions import TruncDate, TruncHour
from django.utils import timezone
from django.utils.translation import gettext as _
from django.utils.translation import ngettext

from super_ui import conf

PARAM = "period"


def zone():
    name = conf.get("TIME_ZONE")
    return ZoneInfo(name) if name else timezone.get_current_timezone()


def choices():
    """[(key, label)] for the configured periods, e.g. [("today", "Today"), ("7", "7d"), ...]."""
    keys = conf.get("DASHBOARD")["periods"] or ()
    return [(key, _("Today") if key == "today" else _("%(days)sd") % {"days": key}) for key in keys]


def window(key=None):
    """The period's start, its buckets (hours for today, days otherwise) and how to truncate to them."""
    dashboard = conf.get("DASHBOARD")
    keys = [str(k) for k in (dashboard["periods"] or ("today", "7", "30", "90"))]
    key = str(key) if key is not None and str(key) in keys else str(dashboard["default_period"])
    tz = zone()
    today = timezone.localtime(timezone.now(), tz).replace(hour=0, minute=0, second=0, microsecond=0)
    if key == "today":
        return {"key": key, "start": today, "hourly": True, "trunc": TruncHour, "days": 1, "tz": tz,
                "buckets": [today + timedelta(hours=hour) for hour in range(24)],
                "label": _("today"), "since": _("since midnight")}
    days = int(key)
    first = today.date() - timedelta(days=days - 1)
    return {"key": key, "start": datetime.combine(first, time.min, tzinfo=tz), "hourly": False, "trunc": TruncDate,
            "days": days, "tz": tz, "buckets": [first + timedelta(days=offset) for offset in range(days)],
            "label": ngettext("%(days)s day", "%(days)s days", days) % {"days": days},
            "since": ngettext("in the last day", "in the last %(days)s days", days) % {"days": days}}


def from_request(request):
    return window(request.GET.get(PARAM))


def _bucket(value, period):
    if period["hourly"]:
        return value.astimezone(period["tz"]).replace(minute=0, second=0, microsecond=0)
    return value.date() if isinstance(value, datetime) else value


def grouped(queryset, field, period, **aggregates):
    """{bucket: row} for a queryset filtered to the period and grouped by hour or day."""
    rows = (queryset.filter(**{f"{field}__gte": period["start"]})
            .annotate(bucket=period["trunc"](field, tzinfo=period["tz"]))
            .values("bucket").annotate(**aggregates))
    return {_bucket(row["bucket"], period): row for row in rows}


def series(period, rows, **values):
    """One point per bucket: {"day": bucket, name: rows[bucket][column] or 0, ...}."""
    points = []
    for bucket in period["buckets"]:
        row = rows.get(bucket) or {}
        points.append({"day": bucket, **{name: row.get(column) or 0 for name, column in values.items()}})
    return points
