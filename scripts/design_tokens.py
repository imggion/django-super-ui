"""Rewrites the token table in DESIGN.md from the stylesheet, so the two never drift apart.

    python scripts/design_tokens.py          # update DESIGN.md
    python scripts/design_tokens.py --check  # exit 1 if DESIGN.md is out of date (CI)
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CSS = ROOT / "src" / "super_ui" / "static_src" / "super_ui.css"
DOC = ROOT / "DESIGN.md"
START, END = "<!-- tokens:start -->", "<!-- tokens:end -->"

ROLES = {
    "bg": "Page background", "panel": "Cards, tables, inputs' surroundings", "side": "Section panel",
    "rail": "Icon rail", "top": "Top bar", "raise": "Raised: hover rows, chips, menus, tracks",
    "hover": "Hover on raised things, the selected palette row", "fg": "Text", "medium": "Secondary text",
    "quiet": "Labels, inactive links", "dim": "Hints, axes, counts", "line": "Card and section borders",
    "line-strong": "Input and menu borders", "row-line": "Lines between table rows",
    "primary": "Action colour: default buttons, links, the first chart series",
    "primary-hover": "Primary on hover", "primary-fg": "Text on primary", "accent-fg": "Text on a tint",
    "tint": "Selected rows, a set filter chip", "tint-line": "Border of a tint, focus ring",
    "foot-selected": "Change-list footer while rows are selected", "link": "Links", "link-hover": "Links on hover",
    "brand": "Logo, current-section marker, wordmark badge", "wordmark": "Wordmark text",
    "good": "Positive numbers, additions", "warn": "Things to keep an eye on", "bad": "Errors, losses, deletions",
    "button": "Secondary buttons", "button-fg": "Text on secondary buttons", "button-hover": "Secondary buttons on hover",
    "shadow": "Shadows of floating things", "muted-series": "The quiet chart series (costs, the rest)",
    "series-1": "Chart category 1", "series-2": "Chart category 2", "series-3": "Chart category 3",
    "series-4": "Chart category 4", "series-5": "Chart category 5", "series-6": "Chart category 6",
    "series-7": "Chart category 7", "series-8": "Chart category 8", "login-bg": "Sign-in page background",
    "radius": "Corner of cards and panels", "ease-out": "The curve of every entrance",
    "wordmark-font": "Font of the wordmark and the sign-in title",
}


def tokens(block):
    return dict(re.findall(r"--aui-([\w-]+):\s*([^;]+);", block))


def table():
    css = CSS.read_text()
    light_block = css[css.index(":root {"):css.index("@media (prefers-color-scheme: dark)")]
    dark_start = css.index(':root[data-theme="dark"] {')
    dark_block = css[dark_start:css.index("}", dark_start)]
    light, dark = tokens(light_block), tokens(dark_block)
    rows = ["| Token | Light | Dark | Role |", "|---|---|---|---|"]
    for name, value in light.items():
        rows.append(f"| `--aui-{name}` | `{value.strip()}` | `{dark.get(name, '=').strip()}` | {ROLES.get(name, '')} |")
    return "\n".join(rows)


def main():
    doc = DOC.read_text()
    start, end = doc.index(START) + len(START), doc.index(END)
    updated = doc[:start] + "\n" + table() + "\n" + doc[end:]
    if "--check" in sys.argv:
        if updated != doc:
            print("DESIGN.md's token table is out of date: run python scripts/design_tokens.py")
            sys.exit(1)
        return
    DOC.write_text(updated)
    print("DESIGN.md updated")


if __name__ == "__main__":
    main()
