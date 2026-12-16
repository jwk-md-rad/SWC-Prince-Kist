# SWC-Prince-Kist

Workshopwebsite NVvR-SWC Abdomen, retroperitoneum. De site staat op GitHub Pages
en is met een wachtwoord versleuteld (StatiCrypt, AES-256 in de browser).

- `index.html` is de versleutelde presentatie; `assets/` bevat de scans en de film, apart versleuteld (AES-GCM, sleutel afgeleid van hetzelfde wachtwoord). Zo blijft elk bestand ver onder GitHub's grens van 100 MB.
- `tools/bundle.py` pakt de bron (index.html, ct/, media/) in tot één HTML-bestand.
- `tools/publish.sh` bundelt en versleutelt. Het wachtwoord staat nergens in deze repo.

Bijwerken:

    SWC_PW='…' tools/publish.sh /pad/naar/presentatie-website
    git add -A index.html assets && git commit -m "Werk website bij" && git push

Voor offline gebruik (laptop, file://) maakt `publish.sh` daarnaast één zelfstandig versleuteld bestand buiten de repo (tweede argument), met alles ingepakt, ook de lettertypen.
"Onthoud mij" staat standaard aan, zodat de sprekersweergave (toets S) zonder tweede wachtwoord opent.

`.staticrypt.json` bevat alleen het (niet-geheime) zout, zodat "Onthoud mij" na een update blijft werken.
