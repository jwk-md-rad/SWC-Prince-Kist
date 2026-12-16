# SWC-Prince-Kist

Workshopwebsite NVvR-SWC Abdomen, retroperitoneum. De site staat op GitHub Pages
en is met een wachtwoord versleuteld (StatiCrypt, AES-256 in de browser).

- `index.html` is de versleutelde, zelfstandige presentatie (scans, beelden en film zitten erin).
- `tools/bundle.py` pakt de bron (index.html, ct/, media/) in tot één HTML-bestand.
- `tools/publish.sh` bundelt en versleutelt. Het wachtwoord staat nergens in deze repo.

Bijwerken:

    SWC_PW='…' tools/publish.sh /pad/naar/presentatie-website
    git add index.html && git commit -m "Werk website bij" && git push

Lettertypen zijn ook ingepakt, dus de site werkt volledig offline: download `index.html` en open hem in Chrome of Edge.
"Onthoud mij" staat standaard aan, zodat de sprekersweergave (toets S) zonder tweede wachtwoord opent.

`.staticrypt.json` bevat alleen het (niet-geheime) zout, zodat "Onthoud mij" na een update blijft werken.
