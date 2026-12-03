"""Screenshots of the demo admin in light and dark, desktop and phone, for the docs.

Desktop is a 15-inch MacBook screen, 1440×900 at 2x (2880×1800, 16:10): what fits without
scrolling, never the whole page. Phone is 390×844 at 2x.

    cd example && python manage.py runserver 8077      # with the demo data (seed_demo)
    python scripts/screenshots.py --base http://127.0.0.1:8077 --out docs/screenshots

Needs Playwright (pip install playwright) and a Chromium (`playwright install chromium`, or
--chromium /usr/bin/chromium). It also prints the console errors of every page.
"""
import argparse
from pathlib import Path

from playwright.sync_api import sync_playwright

PAGES = [
    ("home", "/admin/"),
    ("home-today", "/admin/?period=today"),
    ("orders", "/admin/shop/order/?status__exact=shipped"),
    ("order", None),  # the first order's change form, found from the list
    ("products", "/admin/shop/product/"),
    ("report", "/admin/reports/sales/"),
    ("app", "/admin/shop/"),
]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", default="http://127.0.0.1:8077")
    parser.add_argument("--out", default="docs/screenshots")
    parser.add_argument("--chromium", default=None)
    parser.add_argument("--only", nargs="*")
    parser.add_argument("--user", default="admin")
    parser.add_argument("--password", default="admin")
    args = parser.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    errors = []
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=args.chromium) if args.chromium else p.chromium.launch()
        for scheme in ("light", "dark"):
            for device, viewport in (("desktop", {"width": 1440, "height": 900}), ("phone", {"width": 390, "height": 844})):
                context = browser.new_context(viewport=viewport, color_scheme=scheme, reduced_motion="reduce",
                                              device_scale_factor=2)
                page = context.new_page()
                def console(message, page=page):
                    # Django's own admin JS trips Chrome's unload policy; that is not ours.
                    if message.type == "error" and "unload is not allowed" not in message.text:
                        errors.append(f"{page.url}: {message.text}")

                page.on("console", console)
                page.on("pageerror", lambda error, page=page: errors.append(f"{page.url}: {error}"))
                page.goto(f"{args.base}/admin/login/")
                if scheme == "light" and device == "desktop":
                    page.screenshot(path=out / "login-light-desktop.png")
                page.fill("#id_username", args.user)
                page.fill("#id_password", args.password)
                page.click("button[type=submit]")
                page.wait_for_load_state("networkidle")
                for name, path in PAGES:
                    if args.only and name not in args.only:
                        continue
                    if path is None:
                        page.goto(f"{args.base}/admin/shop/order/")
                        href = page.locator("#result_list tbody th a").first.get_attribute("href")
                        path = href
                    page.goto(f"{args.base}{path}")
                    page.wait_for_load_state("networkidle")
                    page.mouse.move(viewport["width"] - 1, viewport["height"] - 1)  # no hover, no tooltip
                    page.screenshot(path=out / f"{name}-{scheme}-{device}.png")
                if device == "desktop" and (not args.only or "palette" in args.only):
                    page.goto(f"{args.base}/admin/")
                    page.keyboard.press("Control+k")
                    page.keyboard.type("ord")
                    page.wait_for_timeout(300)
                    page.screenshot(path=out / f"palette-{scheme}-desktop.png")
                context.close()
        browser.close()
    for line in errors:
        print("console:", line)
    print(f"Screenshots in {out}")


if __name__ == "__main__":
    main()
