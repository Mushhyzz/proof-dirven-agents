#!/usr/bin/env bash
# Rebuild every diagram from docs/assets/src/*.typ (requires typst >= 0.13 and the Inter font).
set -euo pipefail
cd "$(dirname "$0")"
for name in loop layers adoption; do
  typst compile --root . --format svg "src/${name}.typ" "${name}.svg"
  typst compile --root . --format png --ppi 144 "src/${name}.typ" "${name}.png"
done
typst compile --root . --format png --ppi 144 src/overview.typ method-overview.png
typst compile --root . src/method.typ ../method.pdf
echo "diagrams rebuilt"
