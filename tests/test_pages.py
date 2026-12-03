"""The admin's pages render in the console shell, with and without configuration."""
import json
import re

import pytest
from django.test import override_settings
from django.urls import reverse

pytestmark = pytest.mark.django_db


def _palette_config(html):
    match = re.search(r'<script id="aui-palette-config"[^>]*>(.*?)</script>', html, re.S)
    return json.loads(match.group(1))


def test_home_with_the_demo_widgets(admin_client, shop):
    for period in ("today", "7", "30", "90", "nonsense"):
        response = admin_client.get("/admin/", {"period": period})
        assert response.status_code == 200
        html = response.content.decode()
        assert 'class="aui-rail"' in html
        assert "aui-widgets" in html
        assert "Revenue per day" in html
        assert "aui-bars" in html and "aui-donut" in html and "aui-meters" in html
        assert "My latest changes" in html
        assert "All pages" in html


def test_home_without_any_configuration(admin_client, shop):
    with override_settings(SUPER_UI={}):
        response = admin_client.get("/admin/")
    html = response.content.decode()
    assert response.status_code == 200
    # One section per app, every registered widget (the demo's are imported), no period tabs.
    assert 'data-aui-section="shop"' in html
    assert 'data-aui-section="auth"' in html
    assert "aui-periods" not in html
    assert "My latest changes" in html
    assert "Django administration" in html  # the admin site's own header names it


def test_change_list_with_chips_search_and_pagination(admin_client, shop):
    response = admin_client.get("/admin/shop/order/", {"status__exact": "paid"})
    html = response.content.decode()
    assert response.status_code == 200
    assert 'class="aui-chip is-set"' in html
    assert "aui-chip-clear" in html
    assert 'id="searchbar"' in html
    assert "aui-cl-foot" in html
    assert "1 result" in html


def test_change_list_editable_and_change_form(admin_client, shop):
    assert admin_client.get("/admin/shop/product/").status_code == 200
    order = shop["customer"].orders.first()
    response = admin_client.get(f"/admin/shop/order/{order.pk}/change/")
    assert response.status_code == 200
    assert "submit-row" in response.content.decode()


def test_app_index_and_password_change(admin_client):
    assert "aui-app-models" in admin_client.get("/admin/shop/").content.decode()
    assert admin_client.get("/admin/password_change/").status_code == 200


def test_login_page_plain_and_with_a_picture(client, db):
    html = client.get("/admin/login/").content.decode()
    assert 'class="aui-login"' in html and "aui-login-media" not in html
    with override_settings(SUPER_UI={"LOGIN": {"image": "super_ui/icons/icon-512.png"}}):
        html = client.get("/admin/login/").content.decode()
    assert "aui-login has-media" in html and "icon-512.png" in html
    with override_settings(SUPER_UI={"LOGIN": {"video": ["a.webm", "a.mp4"], "poster": "p.jpg"}}):
        html = client.get("/admin/login/").content.decode()
    assert 'type="video/webm"' in html and 'type="video/mp4"' in html and "p.jpg" in html


def test_palette_data_and_searches(admin_client, shop):
    html = admin_client.get("/admin/").content.decode()
    assert 'id="aui-palette-data"' in html
    config = _palette_config(html)
    assert [s["url"] for s in config["searches"]] == ["/admin/shop/customer/", "/admin/shop/order/"]
    assert config["i18n"]["copied"] == "Copied"


def test_palette_search_needs_view_permission(client, staff_user):
    client.force_login(staff_user)
    with override_settings(SUPER_UI={}):
        html = client.get("/admin/").content.decode()
    assert _palette_config(html)["searches"] == []


def test_staff_without_permissions_sees_an_empty_admin(client, staff_user):
    client.force_login(staff_user)
    response = client.get("/admin/")
    assert response.status_code == 200
    assert "Needs a look" not in response.content.decode()  # the widget asks for shop.view_ticket


def test_theme_style_and_static_urls(admin_client):
    with override_settings(SUPER_UI={"THEME": {"light": {"primary": "#7c3aed"}, "radius": "6px"}}):
        html = admin_client.get("/admin/").content.decode()
    assert "--aui-primary:#7c3aed;" in html
    assert "--aui-primary-hover:color-mix(in srgb, #7c3aed 85%, black);" in html
    assert "--aui-radius:6px;" in html
    assert "/static/admin/img/icon-yes-dark.svg" in html
    assert "/static/super_ui/fonts/inter-latin.woff2" in html


def test_italian_admin_with_the_language_middleware(admin_client):
    with override_settings(SUPER_UI={"LANGUAGE": "it"}):
        html = admin_client.get("/admin/").content.decode()
    assert "Vai a una pagina o cerca…" in html
    assert "Tutte le pagine" in html
    assert 'lang="it"' in html


def test_custom_page_view(admin_client, client, staff_user, shop):
    url = reverse("shop_sales_report")
    response = admin_client.get(url, {"period": "7"})
    html = response.content.decode()
    assert response.status_code == 200
    assert 'class="aui-rail"' in html and "Sales report" in html
    assert "aui-split" in html and "aui-donut" in html and "aui-table" in html
    assert 'class="aui-item is-active"' in html  # the report is marked in the panel
    client.force_login(staff_user)
    assert client.get(url).status_code == 403
    client.logout()
    assert client.get(url).status_code == 302


def test_ids_fold_and_copy(admin_client, shop):
    html = admin_client.get(reverse("shop_sales_report")).content.decode()
    assert 'data-aui-id="ada@example.com"' in html and 'data-aui-short="ada@ex"' in html


@pytest.mark.skipif(__import__("django").VERSION < (6, 0), reason="CSP nonces arrived in Django 6.0")
def test_every_script_and_style_carries_the_csp_nonce(admin_client, shop):
    from django.conf import settings
    from django.utils.csp import CSP

    templates = [{**settings.TEMPLATES[0], "OPTIONS": {**settings.TEMPLATES[0]["OPTIONS"], "context_processors": [
        *settings.TEMPLATES[0]["OPTIONS"]["context_processors"], "django.template.context_processors.csp"]}}]
    with override_settings(
        MIDDLEWARE=[*settings.MIDDLEWARE, "django.middleware.csp.ContentSecurityPolicyMiddleware"],
        TEMPLATES=templates,
        SECURE_CSP={"default-src": [CSP.SELF], "script-src": [CSP.SELF, CSP.NONCE], "style-src": [CSP.SELF, CSP.NONCE]},
    ):
        from shop.models import Order

        change = f"/admin/shop/order/{Order.objects.first().pk}/change/"
        for url in ("/admin/", "/admin/shop/order/", change, "/admin/reports/sales/"):
            response = admin_client.get(url)
            nonce = re.search(r"'nonce-([^']+)'", response["Content-Security-Policy"]).group(1)
            html = response.content.decode()
            tags = re.findall(r"<(?:script|style)\b[^>]*>", html)
            executable = [t for t in tags if 'type="application/json"' not in t]
            assert executable, url
            missing = [t for t in executable if f'nonce="{nonce}"' not in t]
            if __import__("django").VERSION < (6, 1):
                # Django 6.0's own templates (its scripts and form media) have no nonces yet: check ours.
                missing = [t for t in missing if "/static/admin/" not in t and "/admin/jsi18n/" not in t]
            assert not missing, (url, missing)
