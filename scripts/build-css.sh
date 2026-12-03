#!/usr/bin/env bash
# Builds the package's stylesheet with the Tailwind standalone CLI (no Node, no node_modules).
#   scripts/build-css.sh          build once, minified
#   scripts/build-css.sh --watch  rebuild on every change while you work
# The output, src/super_ui/static/super_ui/super_ui.css, ships in the package: projects only collect it.
# Projects that write their own `tw:` classes build their copy with `manage.py super_ui_build_css`.
set -euo pipefail
VERSION="v4.1.11"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
case "$(uname -s)-$(uname -m)" in
  Linux-x86_64) ASSET="tailwindcss-linux-x64" ;;
  Linux-aarch64) ASSET="tailwindcss-linux-arm64" ;;
  Darwin-arm64) ASSET="tailwindcss-macos-arm64" ;;
  Darwin-x86_64) ASSET="tailwindcss-macos-x64" ;;
  *) echo "Unsupported platform: $(uname -sm)" >&2; exit 1 ;;
esac
BIN="${XDG_CACHE_HOME:-$HOME/.cache}/super-ui/tailwindcss-$VERSION"
if [[ ! -x "$BIN" ]]; then
  mkdir -p "$(dirname "$BIN")"
  curl -fsSL "https://github.com/tailwindlabs/tailwindcss/releases/download/$VERSION/$ASSET" -o "$BIN.tmp"
  chmod +x "$BIN.tmp" && mv "$BIN.tmp" "$BIN"
fi
cd "$ROOT/src/super_ui/static_src"
exec "$BIN" -i super_ui.css -o ../static/super_ui/super_ui.css --minify "$@"
