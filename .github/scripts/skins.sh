#!/usr/bin/env bash
# Refresh the GitSkins hero and galaxy for the profile README.
# GitSkins now paywalls these: when one comes back as a "Pro preview", keep the
# copy already in <out-dir> (the last good version) instead of failing.
# Usage: skins.sh <out-dir>
set -euo pipefail
out="${1:-dist}"
mkdir -p "$out"

A='avatar=https%3A%2F%2Favatars.githubusercontent.com%2Fu%2F128989083%3Fv%3D4'
B='https://www.gitskins.com/api/section'

fetch() { # name url
  tmp="$(mktemp)"
  # A fresh v= skips GitSkins' edge cache, which otherwise serves day-old data.
  if ! curl -fsSL --retry 3 "$2&v=$(date +%s)" -o "$tmp" || grep -q 'Pro preview' "$tmp"; then
    echo "::warning::$1.svg is unavailable or paywalled; keeping the last published copy"
    [ -f "$out/$1.svg" ] || { echo "no earlier $1.svg to keep" >&2; exit 1; }
    return
  fi
  # Drop the corner "gitskins.com" mark and rename the hero label.
  sed -i -E \
    -e 's#<text[^>]*>gitskins\.com</text>##g' \
    -e 's#GITSKINS / LIVING IDENTITY#MANVEER ANAND / LIVE#g' \
    "$tmp"
  ! grep -qi '>gitskins' "$tmp" || { echo "branding left in $1.svg" >&2; exit 1; }
  grep -q '<svg' "$tmp" || { echo "$1.svg is not an SVG" >&2; exit 1; }
  mv "$tmp" "$out/$1.svg"
}

fetch hero   "$B/hero?username=manveeranand&theme=midnight&$A&variant=living-identity&label=Manveer%20Anand&mode=dark"
fetch galaxy "$B/galaxy?username=manveeranand&theme=midnight&$A"
