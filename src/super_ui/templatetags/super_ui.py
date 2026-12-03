import hashlib
import os

from django import template
from django.contrib.staticfiles import finders
from django.template.loader import select_template
from django.templatetags.static import static
from django.urls import NoReverseMatch, reverse
from django.utils import timezone
from django.utils.html import format_html
from django.utils.safestring import mark_safe
from django.utils.translation import gettext as _
from django.utils.translation import ngettext

from super_ui import charts, conf, icons, theme
from super_ui.nav import build_nav, palette_searches

register = template.Library()

_VERSIONS = {}


@register.simple_tag
def aui_static(path):
    """The static URL with ?v=<content hash>, so browsers fetch the new file after every change."""
    url = static(path)
    found = finders.find(path)
    if not found:
        return url
    mtime = os.path.getmtime(found)
    cached = _VERSIONS.get(found)
    if not cached or cached[0] != mtime:
        with open(found, "rb") as handle:
            cached = (mtime, hashlib.sha256(handle.read()).hexdigest()[:10])
        _VERSIONS[found] = cached
    return f"{url}{'&' if '?' in url else '?'}v={cached[1]}"


def _icon_markup(name):
    return conf.get("ICONS").get(name) or icons.ICONS.get(name) or icons.ICONS["grid"]


@register.simple_tag
def aui_icon(name, size=16):
    return format_html(
        '<svg class="aui-icon" width="{}" height="{}" viewBox="0 0 24 24" aria-hidden="true">{}</svg>',
        size, size, mark_safe(_icon_markup(name)),
    )


@register.simple_tag(takes_context=True)
def aui_nav(context):
    request = context.get("request")
    if request is None or not getattr(request, "user", None) or not request.user.is_staff:
        return None
    if "_aui_nav" not in context.render_context:
        context.render_context["_aui_nav"] = build_nav(context.get("available_apps"), request)
    return context.render_context["_aui_nav"]


@register.simple_tag(takes_context=True)
def aui_site(context):
    """Name, tag, title and logo for the shell, from SUPER_UI or the admin site's own header."""
    cfg = conf.config()
    header = context.get("site_header")
    name = cfg["SITE_NAME"] or (str(header) if header else _("Admin"))
    pwa = cfg["PWA"]
    try:
        manifest = reverse("super_ui_manifest") if pwa["enabled"] else None
        worker = reverse("super_ui_service_worker") if pwa["enabled"] else None
    except NoReverseMatch:
        manifest = worker = None
    return {
        "name": name,
        "tag": cfg["SITE_TAG"],
        "title": str(context.get("site_title") or name),
        "logo": cfg["LOGO"],
        "logo_svg": cfg["LOGO_SVG"],
        "fonts": cfg["FONTS"],
        "css": cfg["CSS"],
        "extra_css": cfg["EXTRA_CSS"],
        "extra_js": cfg["EXTRA_JS"],
        "extra_head": cfg["EXTRA_HEAD"],
        "manifest": manifest,
        "service_worker": worker,
        "pwa": pwa,
        "install_name": pwa["name"] or name,
        "login": cfg["LOGIN"],
    }


@register.simple_tag(takes_context=True)
def aui_theme_style(context):
    return theme.style_tag(nonce=context.get("csp_nonce"))


@register.simple_tag(takes_context=True)
def aui_nonce(context):
    """` nonce="…"` when the request has a CSP nonce (Django 6.0+ with the csp context processor), else nothing."""
    nonce = context.get("csp_nonce")
    return format_html(' nonce="{}"', nonce) if nonce is not None else ""


@register.simple_tag(takes_context=True)
def aui_media(context, media):
    """A form's Media with the CSP nonce on its tags, where Django can add it (6.1+)."""
    nonce = context.get("csp_nonce")
    if nonce is not None:
        try:
            return media.render(attrs={"nonce": nonce})
        except TypeError:  # Django < 6.1: Media.render takes no attributes
            pass
    return media.render()


@register.simple_tag(takes_context=True)
def aui_logo(context, site):
    """The logo: the configured image, or the SVG template inlined so it takes the brand colour."""
    if site["logo"]:
        return format_html('<img class="aui-logo" src="{}" alt="">', static(site["logo"]))
    tpl = select_template([site["logo_svg"], "super_ui/logo.svg"])
    return mark_safe(tpl.render({}))


@register.simple_tag(takes_context=True)
def aui_palette(context):
    """What ⌘K needs: the searches it adds and its words."""
    request = context.get("request")
    return {
        "searches": palette_searches(request.user) if request else [],
        "i18n": {"empty": _("No pages"), "copied": _("Copied")},
    }


@register.filter
def aui_ago(value):
    """How long ago, short: "now", "12 min ago", "3 h ago", "yesterday", "5 d ago", "4 months ago"."""
    if not value:
        return ""
    seconds = max((timezone.now() - value).total_seconds(), 0)
    if seconds < 60:
        return _("now")
    if seconds < 3600:
        minutes = int(seconds // 60)
        return ngettext("%(n)s min ago", "%(n)s min ago", minutes) % {"n": minutes}
    if seconds < 86400:
        hours = int(seconds // 3600)
        return ngettext("%(n)s h ago", "%(n)s h ago", hours) % {"n": hours}
    days = int(seconds // 86400)
    if days == 1:
        return _("yesterday")
    if days < 60:
        return ngettext("%(n)s d ago", "%(n)s d ago", days) % {"n": days}
    months = days // 30
    return ngettext("%(n)s month ago", "%(n)s months ago", months) % {"n": months}


@register.simple_tag
def aui_page_links(cl):
    """Previous and next page URLs of a change list (None at either end)."""
    from django.contrib.admin.views.main import PAGE_VAR

    page, pages = cl.page_num, cl.paginator.num_pages
    return {
        "prev": cl.get_query_string({PAGE_VAR: page - 1}) if page > 1 else None,
        "next": cl.get_query_string({PAGE_VAR: page + 1}) if page < pages else None,
        "page": page, "pages": pages,
    }


@register.filter
def aui_active_choice(choices):
    """The label of a filter's chosen value, or "" while it shows everything (its first choice)."""
    for index, choice in enumerate(choices):
        if choice.get("selected") and index:
            return choice["display"]
    return ""


@register.filter
def aui_initial(user):
    name = (user.get_short_name() or user.get_username() or "?").strip()
    return name[:1].upper()


@register.simple_tag(takes_context=True)
def aui_dashboard(context):
    """The home page: its title, the period and the widgets this user may see."""
    from super_ui import periods
    from super_ui.dashboard import render_context

    request = context.get("request")
    cfg = conf.get("DASHBOARD")
    # Widgets always get a period; without DASHBOARD["periods"] it is the default one and no tabs show.
    period = periods.from_request(request) if (cfg["periods"] and request) else periods.window(None)
    subtitle = cfg["subtitle"]
    if subtitle and period:  # "How sales went {since}." → "How sales went in the last 30 days."
        subtitle = str(subtitle).replace("{since}", str(period["since"])).replace("{label}", str(period["label"]))
    return {
        "title": cfg["title"],
        "subtitle": subtitle,
        "period": period,
        "periods": periods.choices() if cfg["periods"] else [],
        "period_param": periods.PARAM,
        "widgets": render_context(request, period) if request else [],
        "directory": cfg["directory"],
    }


@register.simple_tag
def aui_directory(nav):
    """Every section with all its pages counted, for the home page's directory."""
    from super_ui.nav import add_counts

    sections = [section for section in nav["sections"] if section["groups"]]
    add_counts(sections)
    return sections


@register.simple_tag
def aui_sparkline(values, tone="primary"):
    return charts.sparkline(values, tone=tone)


@register.inclusion_tag("super_ui/components/id.html")
def aui_id(value, length=8):
    """A long id shown by its first characters; a click shows it whole and copies it."""
    text = str(value)
    return {"value": text, "short": text[:length], "folds": len(text) > length}
