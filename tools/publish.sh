#!/usr/bin/env bash
# Versleutel de workshopwebsite.
#
#   SWC_PW='…' tools/publish.sh [bron-map] [offline-uitvoer.html]
#
# - Website (repo-root): index.html (versleuteld, StatiCrypt) + assets/ (scans en
#   film, AES-GCM-versleuteld met een sleutel uit hetzelfde wachtwoord). Werkt via
#   GitHub Pages (http/https), niet via file://.
# - Offline-versie: één zelfstandig versleuteld HTML-bestand voor de laptop
#   (alles ingepakt, werkt via file://). Standaard naar
#   /mnt/project-files/publicatie/swc-workshop-versleuteld.html als die map bestaat.
# Het wachtwoord komt alleen uit de omgeving (of wordt gevraagd) en wordt nergens opgeslagen.
set -euo pipefail
repo="$(cd "$(dirname "$0")/.." && pwd)"
src="${1:-/mnt/project-files/presentatie-website}"
offline="${2:-/mnt/project-files/publicatie/swc-workshop-versleuteld.html}"
tmp="$(mktemp -d)"; trap 'rm -rf "$tmp"' EXIT

if [ -z "${SWC_PW:-}" ]; then read -rsp "Wachtwoord: " SWC_PW; echo; fi
export SWC_PW

encrypt() { # $1 = plain html, $2 = output html
  rm -rf "$tmp/enc"
  (cd "$repo" && STATICRYPT_PASSWORD="$SWC_PW" npx --yes staticrypt@3.5.4 "$1" \
    -c .staticrypt.json -d "$tmp/enc" --short --remember 30 \
    --template-title "SWC Abdomen · Retroperitoneum" \
    --template-instructions "Workshop NVvR-SWC. Voer het wachtwoord in om de presentatie te openen." \
    --template-placeholder "Wachtwoord" \
    --template-button "Openen" \
    --template-remember "Onthoud mij (30 dagen)" \
    --template-error "Onjuist wachtwoord" \
    --template-color-primary "#2f6b4f" --template-color-secondary "#15171a" >/dev/null)
  # "Onthoud mij" standaard aan: dan opent de sprekersweergave (toets S, tweede venster) zonder opnieuw het wachtwoord.
  python3 - "$tmp/enc/$(basename "$1")" "$2" <<'PY'
import sys
a=open(sys.argv[1],encoding="utf-8").read()
old='<input id="staticrypt-remember" type="checkbox" name="remember" />'
assert a.count(old)==1, "remember-checkbox niet gevonden"
open(sys.argv[2],"w",encoding="utf-8").write(a.replace(old,old[:-3]+' checked />'))
PY
}

# Website voor GitHub Pages
mkdir -p "$tmp/site"
python3 "$repo/tools/bundle.py" "$src" "$tmp/site/index.html" --split "$tmp/site"
encrypt "$tmp/site/index.html" "$repo/index.html"
rm -rf "$repo/assets" && mv "$tmp/site/assets" "$repo/assets"
echo "Website: $repo/index.html ($(du -h "$repo/index.html" | cut -f1)) + assets/ ($(du -sh "$repo/assets" | cut -f1))"

# Offline-versie voor de laptop
if [ -d "$(dirname "$offline")" ]; then
  mkdir -p "$tmp/off"
  python3 "$repo/tools/bundle.py" "$src" "$tmp/off/index.html"
  encrypt "$tmp/off/index.html" "$offline"
  echo "Offline: $offline ($(du -h "$offline" | cut -f1))"
fi
