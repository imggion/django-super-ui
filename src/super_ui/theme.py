"""The page's own <style>: fonts, the project's colours over the defaults, and static URLs.

Colours come from SUPER_UI["THEME"]: ``{"light": {"primary": "#7c3aed"}, "dark": {...}}``. Keys are
token names without the ``--aui-`` prefix (underscores or dashes). Setting ``primary`` alone also
derives its hover, tints and links, and uses it in dark mode too unless ``dark`` sets its own.
"""
import re

from django.templatetags.static import static
from django.utils.html import format_html
from django.utils.safestring import mark_safe

from super_ui import conf

# Every token a theme may set, so a typo fails loudly (see checks.py) instead of doing nothing.
TOKENS = (
    "bg", "panel", "side", "rail", "top", "raise", "hover", "fg", "medium", "quiet", "dim", "line", "line-strong",
    "row-line", "primary", "primary-hover", "primary-fg", "accent-fg", "tint", "tint-line", "foot-selected",
    "brand", "wordmark", "good", "warn", "bad", "link", "link-hover", "button", "button-fg", "button-hover",
    "shadow", "muted-series", "series-1", "series-2", "series-3", "series-4", "series-5", "series-6",
    "series-7", "series-8", "login-bg",
)
SAFE_VALUE = re.compile(r"^[^;{}<>\\]+$")

MESSAGE_ICONS = ("debug", "info", "success", "warning", "error")
ICON_FILES = {"debug": "icon-debug", "info": "icon-info", "success": "icon-yes", "warning": "icon-alert", "error": "icon-no"}


def _norm(name):
    return str(name).replace("_", "-").lower()


def _derive(values):
    """Hover, tints and links from the primary colour, for the ones the theme leaves out."""
    primary = values.get("primary")
    if not primary:
        return values
    derived = {
        "primary-hover": f"color-mix(in srgb, {primary} 85%, black)",
        "tint": f"color-mix(in srgb, {primary} 10%, transparent)",
        "tint-line": f"color-mix(in srgb, {primary} 38%, transparent)",
        "accent-fg": f"color-mix(in srgb, {primary} 80%, var(--aui-fg))",
        "foot-selected": f"color-mix(in srgb, {primary} 9%, var(--aui-panel))",
        "link": primary,
        "link-hover": "var(--aui-primary-hover)",
    }
    return {**derived, **values}


def palettes(theme=None):
    """{"light": {token: value}, "dark": {token: value}} with derived tokens filled in."""
    theme = conf.get("THEME") if theme is None else theme
    light = {_norm(k): v for k, v in (theme.get("light") or {}).items()}
    dark = {_norm(k): v for k, v in (theme.get("dark") or {}).items()}
    for shared in ("primary", "brand"):
        if shared in light and shared not in dark:
            dark[shared] = light[shared]
    return {"light": _derive(light), "dark": _derive(dark)}


def unknown_tokens(theme=None):
    theme = conf.get("THEME") if theme is None else theme
    names = [_norm(k) for mode in ("light", "dark") for k in (theme.get(mode) or {})]
    return sorted({name for name in names if name not in TOKENS})


def _declarations(values):
    lines = []
    for name, value in values.items():
        if name in TOKENS and SAFE_VALUE.match(str(value)):
            lines.append(f"--aui-{name}:{value};")
    return "".join(lines)


def _font_faces():
    faces = []
    for family, file, weights, ranges in (
        ("Inter", "inter-latin-ext.woff2", "100 900",
         "U+0100-02BA, U+02BD-02C5, U+02C7-02CC, U+02CE-02D7, U+02DD-02FF, U+0304, U+0308, U+0329, U+1D00-1DBF, "
         "U+1E00-1E9F, U+1EF2-1EFF, U+2020, U+20A0-20AB, U+20AD-20C0, U+2113, U+2C60-2C7F, U+A720-A7FF"),
        ("Inter", "inter-latin.woff2", "100 900",
         "U+0000-00FF, U+0131, U+0152-0153, U+02BB-02BC, U+02C6, U+02DA, U+02DC, U+0304, U+0308, U+0329, "
         "U+2000-206F, U+20AC, U+2122, U+2191, U+2193, U+2212, U+2215, U+FEFF, U+FFFD"),
        ("Geist Mono", "geist-mono-latin.woff2", "100 900", None),
    ):
        rule = (f"@font-face{{font-family:'{family}';font-style:normal;font-display:swap;font-weight:{weights};"
                f"src:url('{static('super_ui/fonts/' + file)}') format('woff2');")
        if ranges:
            rule += f"unicode-range:{ranges};"
        faces.append(rule + "}")
    return "".join(faces)


def style_tag(nonce=None):
    """The <style> base.html puts after the stylesheet."""
    cfg = conf.config()
    theme = cfg["THEME"]
    colors = palettes(theme)
    parts = []
    if cfg["FONTS"] == "bundled":
        parts.append(_font_faces())

    root = [_declarations(colors["light"])]
    # Static URLs: Django's dark message icons and the add button's plus.
    root.append(f"--aui-add-icon:url('{static('admin/img/tooltag-add.svg')}');")
    if theme.get("radius") and SAFE_VALUE.match(str(theme["radius"])):
        root.append(f"--aui-radius:{theme['radius']};")
    fonts = {"font": "--font-family-primary", "mono_font": "--font-family-monospace", "wordmark_font": "--aui-wordmark-font"}
    for key, var in fonts.items():
        if theme.get(key) and SAFE_VALUE.match(str(theme[key])):
            root.append(f"{var}:{theme[key]};")
    if cfg["FONTS"] == "system":
        root.append('--font-family-primary:ui-sans-serif,system-ui,-apple-system,"Segoe UI",sans-serif;'
                    "--font-family-monospace:ui-monospace,SFMono-Regular,Menlo,monospace;")
    parts.append(":root{" + "".join(root) + "}")

    dark_icons = "".join(
        f"--message-{level}-icon:url('{static('admin/img/' + ICON_FILES[level] + '-dark.svg')}');" for level in MESSAGE_ICONS
    )
    dark = _declarations(colors["dark"]) + dark_icons
    parts.append('@media (prefers-color-scheme: dark){:root:not([data-theme="light"]){' + dark + "}}")
    parts.append(':root[data-theme="dark"]{' + dark + "}")
    if nonce is not None:
        return format_html('<style id="aui-theme" nonce="{}">{}</style>', nonce, mark_safe("".join(parts)))
    return format_html('<style id="aui-theme">{}</style>', mark_safe("".join(parts)))
