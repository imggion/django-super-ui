"""The installable app (web manifest + service worker) and a base view for custom admin pages."""
import json
import re

from django.conf import settings
from django.contrib import admin
from django.contrib.auth.views import redirect_to_login
from django.core.exceptions import PermissionDenied
from django.http import Http404, HttpResponse, JsonResponse
from django.templatetags.static import static
from django.urls import NoReverseMatch, reverse
from django.utils.translation import gettext as _
from django.views.decorators.cache import cache_control
from django.views.decorators.http import require_GET
from django.views.decorators.vary import vary_on_headers
from django.views.generic import TemplateView

from super_ui import conf
from super_ui.nav import allowed

APPLE_MOBILE = re.compile(r"iPhone|iPad|iPod")


def _name():
    cfg = conf.config()
    return cfg["PWA"]["name"] or cfg["SITE_NAME"] or str(admin.site.site_header)


def _shortcuts(items):
    found = []
    for label, name in items:
        try:
            found.append({"name": str(label), "url": reverse(name)})
        except NoReverseMatch:
            continue
    return found


@require_GET
@cache_control(public=True, max_age=3600)
@vary_on_headers("User-Agent")
def manifest(request):
    pwa = conf.get("PWA")
    if not pwa["enabled"]:
        raise Http404
    start = reverse("admin:index")
    icons = pwa["icons"]

    def icon(key, size, purpose):
        return {"src": static(icons[key]), "sizes": f"{size}x{size}", "type": "image/png", "purpose": purpose}

    # iPhone and iPad: a Home-screen app opened standalone never shows the browser's password
    # prompt, so an admin behind HTTP auth answers 401. "browser" makes iOS open it in Safari.
    ios_browser = pwa["ios_open_in_safari"] and APPLE_MOBILE.search(request.headers.get("User-Agent", ""))
    name = _name()
    data = {
        "id": start,
        "name": name,
        "short_name": pwa["short_name"] or name,
        "description": str(pwa["description"] or ""),
        "lang": pwa["lang"] or conf.get("LANGUAGE") or settings.LANGUAGE_CODE,
        "start_url": start,
        "scope": start,
        "display": "browser" if ios_browser else "standalone",
        "background_color": pwa["background_color"],
        "theme_color": pwa["theme_color"],
        "icons": [
            icon("192", 192, "any"), icon("512", 512, "any"),
            icon("maskable_192", 192, "maskable"), icon("maskable_512", 512, "maskable"),
        ],
        "shortcuts": _shortcuts(pwa["shortcuts"]),
    }
    return JsonResponse(data, content_type="application/manifest+json", json_dumps_params={"ensure_ascii": False})


OFFLINE_PAGE = """<!doctype html><html lang="{lang}"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>{title}</title>
<style>body{{margin:0;min-height:100vh;display:grid;place-content:center;gap:8px;padding:24px;text-align:center;
font:15px/1.5 system-ui,sans-serif;background:#f7f7f8;color:#18181b}}p{{margin:0;color:#71717a}}
button{{margin-top:12px;padding:9px 16px;border:0;border-radius:8px;background:#2563eb;color:#fff;font:inherit;cursor:pointer}}
@media (prefers-color-scheme:dark){{body{{background:#0b0b0c;color:#f4f4f5}}p{{color:#a1a1aa}}}}</style>
<strong>{heading}</strong><p>{text}</p>
<button onclick="location.reload()">{retry}</button></html>"""

SERVICE_WORKER = """// Makes the admin installable. It never stores admin pages or data;
// it only answers with an offline notice when a page cannot be reached.
const OFFLINE = %s;
self.addEventListener('install', () => self.skipWaiting());
self.addEventListener('activate', (event) => event.waitUntil(self.clients.claim()));
self.addEventListener('fetch', (event) => {
  if (event.request.mode !== 'navigate') return;
  event.respondWith(fetch(event.request).catch(() =>
    new Response(OFFLINE, { headers: { 'Content-Type': 'text/html; charset=utf-8' } })));
});
"""


@require_GET
@cache_control(no_cache=True)
def service_worker(request):
    if not conf.get("PWA")["enabled"]:
        raise Http404
    from django.utils.html import escape
    from django.utils.translation import get_language

    page = OFFLINE_PAGE.format(
        lang=escape(get_language() or "en"), title=escape(f"{_name()} · {_('offline')}"),
        heading=escape(_("You are offline")), text=escape(_("The admin needs the network: try again when you are back online.")),
        retry=escape(_("Try again")),
    )
    response = HttpResponse(SERVICE_WORKER % json.dumps(page), content_type="text/javascript")
    response["Service-Worker-Allowed"] = reverse("admin:index")
    return response


class AdminPageView(TemplateView):
    """A page of your own inside the admin shell: rail, panel, top bar, ⌘K and theme included.

        class SalesReport(AdminPageView):
            template_name = "admin/sales/report.html"   # {% extends "super_ui/page.html" %}
            title = "Sales"
            permission = "sales.view_order"            # "staff" (default) | "superuser" | perm | callable

            def get_context_data(self, **kwargs):
                return {**super().get_context_data(**kwargs), "chart": charts.bars(...)}

    Route it before the admin's own URLs and name it, then list it in NAV as {"url": "<name>"}.
    """

    site = admin.site
    title = ""
    subtitle = None
    permission = "staff"

    def dispatch(self, request, *args, **kwargs):
        user = request.user
        if not (user.is_active and user.is_staff):
            return redirect_to_login(request.get_full_path(), reverse("admin:login", current_app=self.site.name))
        if not allowed(self.permission, user):
            raise PermissionDenied
        return super().dispatch(request, *args, **kwargs)

    def get_title(self):
        return self.title

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(self.site.each_context(self.request))
        context.setdefault("title", self.get_title())
        context.setdefault("subtitle", self.subtitle)
        return context
