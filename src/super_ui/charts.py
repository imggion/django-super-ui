"""Charts drawn on the server: SVG and CSS, no JavaScript library.

Build one in a view or a dashboard widget and print it in the template; it renders itself::

    from super_ui import charts
    spend = charts.bars(points, [charts.Series("billed", _("Billed")), charts.Series("ours", _("Ours"), "muted")])
    ...
    {{ spend }}

Every chart animates in with the rest of the page (bars grow, lines draw, rings turn) and follows
the theme. Tones are the theme's colours: primary, brand, muted, good, warn, bad, s1 … s8.
"""
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal
from typing import Any

from django.template.loader import render_to_string
from django.utils import formats, timezone
from django.utils.dateformat import format as date_format
from django.utils.translation import gettext_lazy as _

TONES = ("primary", "brand", "muted", "good", "warn", "bad", "s1", "s2", "s3", "s4", "s5", "s6", "s7", "s8")
SLOTS = ("s1", "s2", "s3", "s4", "s5", "s6", "s7", "s8")
DONUT_RADIUS = 54
DONUT_LENGTH = 2 * 3.141592653589793 * DONUT_RADIUS


def number(value, decimals=None):
    """A number as the active language writes it, grouped: 12,345 / 12.345 / 3.14."""
    if value is None:
        return "—"
    if decimals is None:
        decimals = 0 if float(value) == int(float(value)) else 2
    return formats.number_format(value, decimal_pos=decimals, use_l10n=True, force_grouping=True)


def _float(value):
    return float(value) if isinstance(value, (int, float, Decimal)) else float(value or 0)


def _local(value):
    if isinstance(value, datetime) and timezone.is_aware(value):
        from super_ui.periods import zone

        return value.astimezone(zone())
    return value


def default_title(point):
    """A tooltip heading from the point's "title", else its "day": a weekday and date, or an hour."""
    if point.get("title") is not None:
        return str(point["title"])
    day = _local(point.get("day"))
    if isinstance(day, datetime):
        return date_format(day, "H:i")
    if isinstance(day, date):
        return date_format(day, "l j F").capitalize()
    return ""


def default_axis(point):
    if point.get("axis") is not None:
        return str(point["axis"])
    day = _local(point.get("day"))
    if isinstance(day, datetime):
        return date_format(day, "H:i")
    if isinstance(day, date):
        return date_format(day, "j/m")
    return ""


class Chart:
    template = None

    def context(self):
        return {"chart": self}

    def __html__(self):
        return render_to_string(self.template, self.context())

    def __str__(self):
        return self.__html__()


@dataclass
class Series:
    key: str
    label: Any = ""
    tone: str = "primary"
    format: Callable | None = None

    def text(self, value):
        return self.format(value) if self.format else number(value)


def _series(items):
    out = []
    for item in items:
        if isinstance(item, Series):
            out.append(item)
        elif isinstance(item, (tuple, list)):
            out.append(Series(*item))
        else:
            out.append(Series(str(item)))
    return out


@dataclass
class Sparkline(Chart):
    points: str
    tone: str = "primary"
    label: Any = ""
    template = "super_ui/charts/sparkline.html"


def sparkline(values, tone="primary", label=""):
    """A 100×24 line of the values' shape, scaled to their maximum."""
    values = [_float(value) for value in values]
    top = max(values, default=0) or 1
    step = 100 / max(len(values) - 1, 1)
    points = " ".join(f"{index * step:.1f},{22 - value / top * 20:.1f}" for index, value in enumerate(values))
    return Sparkline(points=points, tone=tone, label=label)


@dataclass
class Bars(Chart):
    columns: list
    series: list
    axis: list
    ticks: list
    height: int
    label: Any
    gap: int | None
    legend: list = field(default_factory=list)
    template = "super_ui/charts/bars.html"

    @property
    def legend_chart(self):
        """The series as a legend, for the card's header: {{ chart.legend_chart }}."""
        return Legend(items=self.legend) if self.legend else ""


def bars(points, series, *, label="", title=None, axis="ends", axis_label=None, height=140, ticks=False,
         tick_format=None, total=None, total_label=_("Total"), gap=None, legend=None):
    """Columns, one per point, stacked when there are several series (the first at the bottom).

    points: dicts holding each series' value under its key, and "day" (date or datetime) or
    "title" for the tooltip heading. axis: "ends", "all" or None. ticks: gridlines with the top
    value written beside them.
    """
    series = _series(series)
    title = title or default_title
    axis_label = axis_label or default_axis
    totals = [sum(_float(point.get(s.key)) for s in series) for point in points]
    top = max(totals, default=0) or 1
    stacked = len(series) > 1
    show_total = stacked if total is None else total
    columns = []
    for point, column_total in zip(points, totals, strict=False):
        heading = title(point)
        segments, rows = [], []
        for s in series:
            value = point.get(s.key) or 0
            segments.append({"tone": s.tone, "height": f"{_float(value) / top * 100:.2f}"})
            rows.append({"tone": s.tone, "label": s.label, "text": s.text(value)})
        total_text = series[0].text(column_total) if show_total else None
        aria = ", ".join(f"{row['label']} {row['text']}" for row in rows)
        columns.append({"segments": segments, "title": heading, "rows": rows, "total": total_text,
                        "aria": f"{heading}: {aria}" if heading else aria})
    if axis == "all":
        axis_items = [axis_label(point) for point in points]
    elif axis == "ends" and points:
        axis_items = [axis_label(points[0]), axis_label(points[-1])]
    else:
        axis_items = []
    tick_items = []
    if ticks:
        fmt = tick_format or series[0].text
        tick_items = [{"top": "0", "text": fmt(top if totals and max(totals) else 0)},
                      {"top": "50", "text": ""}, {"top": "100", "text": fmt(0)}]
    legend_items = [] if legend is False else [{"label": s.label, "tone": s.tone} for s in series] if (legend or stacked) else []
    return Bars(columns=columns, series=series, axis=axis_items, ticks=tick_items, height=height, label=label,
                gap=gap, legend=legend_items)


@dataclass
class Donut(Chart):
    slices: list
    total_text: str
    total_label: Any
    label: Any
    legend: bool
    size: int
    template = "super_ui/charts/donut.html"


def donut(items, *, label="", total=None, total_label=_("Total"), format=None, legend=True, size=220):
    """A ring of shares. items: dicts with "label" and "value"; optional "tone", "url", "icon"."""
    fmt = format or number
    values = [_float(item.get("value")) for item in items]
    whole = sum(values) or 1
    offset, slices = 0.0, []
    for index, (item, value) in enumerate(zip(items, values, strict=False)):
        length = value / whole * DONUT_LENGTH
        tone = item.get("tone") or SLOTS[index % len(SLOTS)]
        slices.append({
            **item, "tone": tone, "text": fmt(item.get("value")), "share": f"{value / whole * 100:.1f}%",
            "dash": f"{length:.2f} {DONUT_LENGTH:.2f}", "offset": f"{-offset:.2f}",
        })
        offset += length
    total_value = sum(values) if total is None else total
    return Donut(slices=slices, total_text=fmt(total_value), total_label=total_label, label=label,
                 legend=legend, size=size)


@dataclass
class Meters(Chart):
    rows: list
    tone: str
    shares: bool
    template = "super_ui/charts/meters.html"


def meters(rows, *, tone="primary", format=None, shares=True):
    """Bar list: label, a track filled to the value (against the largest), the value, its share."""
    fmt = format or number
    values = [_float(row.get("value")) for row in rows]
    top = max(values, default=0) or 1
    whole = sum(values) or 1
    built = []
    for row, value in zip(rows, values, strict=False):
        built.append({**row, "width": f"{value / top * 100:.2f}", "text": fmt(row.get("value")),
                      "share": row.get("share") or f"{value / whole * 100:.0f}%", "tone": row.get("tone") or tone})
    return Meters(rows=built, tone=tone, shares=shares)


@dataclass
class Split(Chart):
    parts: list
    label: Any
    template = "super_ui/charts/split.html"


def split(parts, *, label="", format=None):
    """One bar split into parts by their share of the whole, with a legend."""
    fmt = format or number
    values = [max(_float(part.get("value")), 0) for part in parts]
    whole = sum(values) or 1
    built = [{**part, "width": f"{value / whole * 100:.2f}", "text": fmt(part.get("value")),
              "tone": part.get("tone") or SLOTS[index % len(SLOTS)]}
             for index, (part, value) in enumerate(zip(parts, values, strict=False))]
    return Split(parts=built, label=label)


@dataclass
class Legend(Chart):
    items: list
    template = "super_ui/charts/legend.html"


def legend(items):
    """items: [(label, tone)] or dicts with "label" and "tone"."""
    return Legend(items=[item if isinstance(item, dict) else {"label": item[0], "tone": item[1]} for item in items])
