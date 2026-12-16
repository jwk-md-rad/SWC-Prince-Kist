#!/usr/bin/env bash
# Versleutel de workshopwebsite en zet hem klaar in de root van deze repo.
#
#   SWC_PW='…' tools/publish.sh [bron-map]
#
# bron-map: map met index.html, ct/ en media/ (standaard de projectmap).
# Het wachtwoord komt alleen uit de omgeving (of wordt gevraagd) en wordt
# nergens opgeslagen. Daarna: git add index.html && git commit && git push.
set -euo pipefail
repo="$(cd "$(dirname "$0")/.." && pwd)"
src="${1:-/mnt/project-files/presentatie-website}"
tmp="$(mktemp -d)"; trap 'rm -rf "$tmp"' EXIT

if [ -z "${SWC_PW:-}" ]; then read -rsp "Wachtwoord: " SWC_PW; echo; fi

python3 "$repo/tools/bundle.py" "$src" "$tmp/index.html"

cd "$repo"
STATICRYPT_PASSWORD="$SWC_PW" npx --yes staticrypt@3.5.4 "$tmp/index.html" \
  -c .staticrypt.json -d "$tmp/enc" --short --remember 30 \
  --template-title "SWC Abdomen · Retroperitoneum" \
  --template-instructions "Workshop NVvR-SWC. Voer het wachtwoord in om de presentatie te openen." \
  --template-placeholder "Wachtwoord" \
  --template-button "Openen" \
  --template-remember "Onthoud mij (30 dagen)" \
  --template-error "Onjuist wachtwoord" \
  --template-color-primary "#2f6b4f" --template-color-secondary "#15171a"
cp "$tmp/enc/index.html" "$repo/index.html"
echo "Klaar: $repo/index.html ($(du -h "$repo/index.html" | cut -f1))"
