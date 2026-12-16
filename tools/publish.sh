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
# "Onthoud mij" standaard aan: dan opent de sprekersweergave (toets S, tweede venster) zonder opnieuw het wachtwoord.
python3 - "$tmp/enc/index.html" "$repo/index.html" <<'PY'
import sys
a=open(sys.argv[1],encoding="utf-8").read()
old='<input id="staticrypt-remember" type="checkbox" name="remember" />'
assert a.count(old)==1, "remember-checkbox niet gevonden"
open(sys.argv[2],"w",encoding="utf-8").write(a.replace(old,old[:-3]+' checked />'))
PY
echo "Klaar: $repo/index.html ($(du -h "$repo/index.html" | cut -f1))"
