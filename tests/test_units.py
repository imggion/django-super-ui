"""Menu, theme, charts, periods, widgets, the installable app and the system checks."""
from datetime import timedelta
from decimal import Decimal

import pytest
from django.contrib.auth.models import Permission
from django.core.checks import run_checks
from django.test import RequestFactory, override_settings
from django.utils import timezone

from super_ui import charts, dashboard, periods, theme
from super_ui.nav import build_nav, short_count

pytestmark = pytest.mark.django_db


def _apps(request):
    from django.contrib import admin

    return admin.site.get_app_list(request)


def _request(user, path="/admin/"):
    request = RequestFactory().get(path)
    request.user = user
    return request


# ------------------------------------------------------------------ menu
def test_configured_nav_places_pages_and_marks_the_current_one(admin_user):
    request = _request(admin_user, "/admin/shop/order/12/change/")
    nav = build_nav(_apps(request), request)
    keys = [s["key"] for s in nav["sections"]]
    assert keys[:5] == ["home", "sales", "catalog", "support", "people"]
    assert nav["current"]["key"] == "sales"
    active = [i["label"] for g in nav["current"]["groups"] for i in g["items"] if i.get("active")]
    assert active == ["Orders"]
    people = next(s for s in nav["sections"] if s["key"] == "people")
    assert people["spacer"] is True
    assert any(p["url"] == "/admin/reports/sales/" for p in nav["palette"])


def test_unplaced_models_land_in_other(admin_user):
    nav_setting = [{"key": "x", "label": "X", "groups": [{"label": "", "items": ["shop.order"]}]}]
    with override_settings(SUPER_UI={"NAV": nav_setting}):
        request = _request(admin_user)
        nav = build_nav(_apps(request), request)
    other = next(s for s in nav["sections"] if s["key"] == "other")
    labels = {i["label"] for g in other["groups"] for i in g["items"]}
    assert "Customers" in labels and "Orders" not in labels


def test_url_pages_respect_their_permission(staff_user):
    staff_user.user_permissions.add(Permission.objects.get(codename="view_order"))
    nav_setting = [{"key": "r", "label": "R", "groups": [{"label": "", "items": [
        {"url": "shop_sales_report", "label": "Report", "permission": "superuser"},
        {"url": "shop_sales_report", "label": "Report for viewers", "permission": "shop.view_order"},
        {"url": "no_such_url", "label": "Missing"},
    ]}]}]
    with override_settings(SUPER_UI={"NAV": nav_setting}):
        request = _request(staff_user.__class__.objects.get(pk=staff_user.pk))
        nav = build_nav(_apps(request), request)
    labels = [i["label"] for s in nav["sections"] for g in s["groups"] for i in g["items"]]
    assert "Report for viewers" in labels and "Report" not in labels and "Missing" not in labels


def test_automatic_nav_one_section_per_app(admin_user):
    with override_settings(SUPER_UI={}):
        request = _request(admin_user)
        nav = build_nav(_apps(request), request)
    keys = [s["key"] for s in nav["sections"]]
    assert keys[0] == "home" and "auth" in keys and "shop" in keys
    auth = next(s for s in nav["sections"] if s["key"] == "auth")
    assert auth["icon"] == "users"


def test_short_count():
    assert [short_count(v) for v in (None, 7, 1234, 45_000, 2_000_000, 1_250_000)] == ["", "7", "1.2k", "45k", "2M", "1.2M"]


# ------------------------------------------------------------------ theme
def test_theme_derives_from_primary_and_shares_it_with_dark():
    colors = theme.palettes({"light": {"primary": "#7c3aed"}})
    assert colors["light"]["tint"] == "color-mix(in srgb, #7c3aed 10%, transparent)"
    assert colors["dark"]["primary"] == "#7c3aed"
    own_dark = theme.palettes({"light": {"primary": "#7c3aed"}, "dark": {"primary": "#a78bfa"}})
    assert own_dark["dark"]["primary"] == "#a78bfa"


def test_theme_refuses_unsafe_values_and_unknown_tokens():
    with override_settings(SUPER_UI={"THEME": {"light": {"primary": "red;}body{display:none", "line_strong": "#ccc"}}}):
        style = str(theme.style_tag())
        assert "display:none" not in style
        assert "--aui-line-strong:#ccc;" in style
    with override_settings(SUPER_UI={"THEME": {"light": {"primry": "#000"}}}):
        assert any(m.id == "super_ui.E003" for m in run_checks())


# ------------------------------------------------------------------ charts
def test_bars_stack_and_scale_to_the_tallest_column():
    points = [{"day": timezone.now().date(), "a": 30, "b": 10}, {"day": timezone.now().date(), "a": 10, "b": 0}]
    chart = charts.bars(points, [("a", "A"), ("b", "B", "muted")], ticks=True)
    first, second = chart.columns
    assert [s["height"] for s in first["segments"]] == ["75.00", "25.00"]
    assert [s["height"] for s in second["segments"]] == ["25.00", "0.00"]
    assert first["total"] == "40"
    assert [t["text"] for t in chart.ticks] == ["40", "", "0"]
    assert [item["tone"] for item in chart.legend] == ["primary", "muted"]
    html = str(chart)
    assert html.count('class="aui-tone-muted"') == 4  # two bars, two tooltip keys
    assert "aui-gridline" in html and "aui-axis" in html


def test_single_series_has_no_total_and_hourly_titles():
    hour = timezone.now().replace(hour=14, minute=0)
    chart = charts.bars([{"day": hour, "v": Decimal("2.50")}], [charts.Series("v", "Value")])
    assert chart.columns[0]["total"] is None
    assert chart.columns[0]["rows"][0]["text"] == "2.50"
    assert chart.legend == []


def test_sparkline_donut_meters_split():
    assert charts.sparkline([0, 5, 10]).points == "0.0,22.0 50.0,12.0 100.0,2.0"
    donut = charts.donut([{"label": "A", "value": 3}, {"label": "B", "value": 1}])
    assert [s["share"] for s in donut.slices] == ["75.0%", "25.0%"]
    assert donut.slices[1]["offset"] == f"{-0.75 * charts.DONUT_LENGTH:.2f}"
    assert donut.slices[0]["tone"] == "s1" and donut.total_text == "4"
    meters = charts.meters([{"label": "A", "value": 50}, {"label": "B", "value": 25}])
    assert [r["width"] for r in meters.rows] == ["100.00", "50.00"]
    assert [r["share"] for r in meters.rows] == ["67%", "33%"]
    split = charts.split([{"label": "Cost", "value": 1}, {"label": "Margin", "value": 3, "tone": "good"}])
    assert [p["width"] for p in split.parts] == ["25.00", "75.00"]
    for chart in (donut, meters, split, charts.legend([("A", "s1")])):
        assert str(chart).strip()


def test_number_uses_the_active_language():
    from django.utils import translation

    with translation.override("en"):
        assert charts.number(12345.5) == "12,345.50"
    with translation.override("it"):
        assert charts.number(12345) == "12.345"


# ------------------------------------------------------------------ periods
def test_periods_today_by_hour_and_days_by_day(shop):
    today = periods.window("today")
    assert today["hourly"] and len(today["buckets"]) == 24
    week = periods.window("7")
    assert len(week["buckets"]) == 7 and week["buckets"][-1] == timezone.localtime(timezone.now(), week["tz"]).date()
    assert periods.window("bogus")["key"] == "30"
    from django.db.models import Count

    from shop.models import Order

    rows = periods.grouped(Order.objects.all(), "created_at", week, n=Count("id"))
    series = periods.series(week, rows, n="n")
    assert len(series) == 7 and sum(p["n"] for p in series) == 3


def test_periods_respect_the_time_zone_setting():
    with override_settings(SUPER_UI={"TIME_ZONE": "America/New_York"}):
        start = periods.window("today")["start"]
    assert str(start.tzinfo) == "America/New_York"


# ------------------------------------------------------------------ widgets
def test_widgets_hide_on_none_and_on_permission(admin_user, staff_user):
    calls = []

    @dashboard.widget("super_ui/widgets/recent.html", width="half", permission="superuser")
    def secret(request, period):
        calls.append(period)
        return {"rows": []}

    @dashboard.widget("super_ui/widgets/recent.html")
    def empty(request, period):
        return None

    try:
        paths = [secret.super_ui_widget.path, empty.super_ui_widget.path]
        with override_settings(SUPER_UI={"DASHBOARD": {"widgets": paths}}):
            assert [w["width"] for w in dashboard.render_context(_request(admin_user), None)] == ["half"]
            assert dashboard.render_context(_request(staff_user), None) == []
    finally:
        dashboard._registry.pop(secret.super_ui_widget.path)
        dashboard._registry.pop(empty.super_ui_widget.path)


def test_widgets_must_be_decorated():
    with override_settings(SUPER_UI={"DASHBOARD": {"widgets": ["super_ui.charts.number"]}}):
        with pytest.raises(TypeError):
            dashboard.configured()


def test_recent_changes_fold_repeats(admin_user, shop):
    from django.contrib.admin.models import CHANGE, LogEntry
    from django.contrib.contenttypes.models import ContentType

    customer = shop["customer"]
    for _ in range(3):
        LogEntry.objects.log_actions(admin_user.pk, [customer], CHANGE, change_message="x", single_object=True)
    rows = dashboard.recent_changes(admin_user)
    assert len(rows) == 1 and rows[0]["count"] == 3
    assert ContentType.objects.get_for_model(customer).name in rows[0]["type"].lower()


# ------------------------------------------------------------------ installable app
def test_manifest_and_service_worker(client):
    data = client.get("/admin/manifest.webmanifest").json()
    assert data["name"] == "Northwind" and data["start_url"] == "/admin/" and data["display"] == "standalone"
    assert {s["url"] for s in data["shortcuts"]} == {"/admin/shop/order/", "/admin/reports/sales/"}
    ios = {"HTTP_USER_AGENT": "Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X)"}
    assert client.get("/admin/manifest.webmanifest", **ios).json()["display"] == "standalone"
    with override_settings(SUPER_UI={"PWA": {"ios_open_in_safari": True}}):
        assert client.get("/admin/manifest.webmanifest", **ios).json()["display"] == "browser"
    worker = client.get("/admin/sw.js")
    assert worker["Service-Worker-Allowed"] == "/admin/" and b"OFFLINE" in worker.content
    with override_settings(SUPER_UI={"PWA": {"enabled": False}}):
        assert client.get("/admin/manifest.webmanifest").status_code == 404


# ------------------------------------------------------------------ checks
def test_checks_catch_wrong_order_missing_processor_and_urls():
    from django.conf import settings

    apps = [a for a in settings.INSTALLED_APPS if a != "super_ui"]
    with override_settings(INSTALLED_APPS=[*apps, "super_ui"]):
        assert "super_ui.E001" in {m.id for m in run_checks()}
    templates = [{**settings.TEMPLATES[0], "OPTIONS": {"context_processors": [
        "django.contrib.auth.context_processors.auth", "django.contrib.messages.context_processors.messages"]}}]
    with override_settings(TEMPLATES=templates):
        assert "super_ui.E002" in {m.id for m in run_checks()}
    with override_settings(ROOT_URLCONF="tests.urls_plain"):
        assert "super_ui.W004" in {m.id for m in run_checks()}
    assert not [m for m in run_checks() if m.id and m.id.startswith("super_ui.")]


def test_nav_check_flags_unknown_models_and_icons():
    nav_setting = [{"key": "x", "label": "X", "icon": "nope", "groups": [{"label": "", "items": ["shop.nothing"]}]}]
    with override_settings(SUPER_UI={"NAV": nav_setting}):
        ids = {m.id for m in run_checks()}
    assert {"super_ui.W006", "super_ui.W007"} <= ids


def test_old_entries_survive_without_a_recent_time(admin_user):
    from super_ui.templatetags.super_ui import aui_ago

    assert aui_ago(timezone.now()) == "now"
    assert aui_ago(timezone.now() - timedelta(minutes=5)) == "5 min ago"
    assert aui_ago(timezone.now() - timedelta(days=1, hours=2)) == "yesterday"
    assert aui_ago(timezone.now() - timedelta(days=95)) == "3 months ago"
