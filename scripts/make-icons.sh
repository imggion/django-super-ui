#!/usr/bin/env bash
# Draws the default app icons (favicon, Home-screen, maskable) from the default mark.
# Needs rsvg-convert (librsvg). Projects set their own with SUPER_UI["PWA"]["icons"].
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
OUT="$ROOT/src/super_ui/static/super_ui/icons"
COLOR="${1:-#2563eb}"
TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT
S='<path d="M20.6 10.4c-1.1-1.1-2.7-1.7-4.5-1.7-2.8 0-4.6 1.6-4.6 3.6 0 4.7 9.4 2.6 9.4 7.6 0 2.3-2 3.8-5 3.8-2 0-3.8-.7-5-2" fill="none" stroke="#fff" stroke-width="2.6" stroke-linecap="round"/>'
# "any": the rounded mark on transparent.
echo "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'><rect width='32' height='32' rx='9' fill='$COLOR'/>$S</svg>" > "$TMP/any.svg"
# Full-bleed square (iOS rounds it itself) and maskable (the mark inside the 80% safe zone).
echo "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'><rect width='32' height='32' fill='$COLOR'/>$S</svg>" > "$TMP/full.svg"
echo "<svg xmlns='http://www.w3.org/2000/svg' viewBox='-8 -8 48 48'><rect x='-8' y='-8' width='48' height='48' fill='$COLOR'/>$S</svg>" > "$TMP/mask.svg"
rsvg-convert -w 32 -h 32 "$TMP/any.svg" -o "$OUT/favicon-32.png"
rsvg-convert -w 192 -h 192 "$TMP/any.svg" -o "$OUT/icon-192.png"
rsvg-convert -w 512 -h 512 "$TMP/any.svg" -o "$OUT/icon-512.png"
rsvg-convert -w 180 -h 180 "$TMP/full.svg" -o "$OUT/apple-touch-icon.png"
rsvg-convert -w 192 -h 192 "$TMP/mask.svg" -o "$OUT/maskable-192.png"
rsvg-convert -w 512 -h 512 "$TMP/mask.svg" -o "$OUT/maskable-512.png"
echo "Icons written to $OUT"
