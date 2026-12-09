# Features – Digitaal fotolijstje

Overzicht van alles wat de app doet, als context voor ontwikkelaars en AI-agents.
**Werk dit bestand bij bij elke wijziging aan de functionaliteit.**

## Doel en omgeving
- Digitaal fotolijstje op een **Raspberry Pi** (3/4/5, **Raspberry Pi OS 64-bit**), in **Docker**.
- Toont een webpagina in **Chromium kioskmodus** (volledig scherm).
- Foto's komen van een **NAS** via een Docker-volume (SMB/CIFS of NFS), altijd **alleen-lezen** (`:ro`).
- Draait alleen in het **thuisnetwerk**: er is bewust geen authenticatie.
- Taal van UI, code-commentaar en documentatie: **Nederlands**.

## Fotoselectie
- Foto's worden gegroepeerd per **hoofdmap** (bovenste niveau, bijv. `2019/`), inclusief alle submappen (bijv. `2019/05/`).
- Elke ronde wordt willekeurig **één hoofdmap** gekozen; elke hoofdmap heeft **even veel kans**.
- Uit die map komen willekeurig `PHOTO_COUNT` (standaard 20) unieke foto's. Minder beschikbaar: allemaal tonen.
- **Losse foto's in de rootmap** en **lege hoofdmappen** worden overgeslagen.
- NAS-systeemmappen worden overgeslagen: namen die beginnen met `.`, `@` of `#` (`@eaDir`, `.@__thumb`, `#recycle`).
- Een serie blijft **aantal foto's × `MINUTES_PER_PHOTO`** (standaard 3) minuten staan, daarna een nieuwe ronde: 20 foto's = 1 uur, 5 foto's = 15 minuten (minimaal 1 minuut). De server rekent dit uit en stuurt het mee als `refreshMinutes`. `REFRESH_MINUTES` bestaat niet meer en wordt genegeerd. De bestandslijst wordt elke `RESCAN_MINUTES` (standaard 360) opnieuw gescand.
- Ondersteunde formaten: JPG, JPEG, PNG, WebP, GIF, BMP, HEIC, HEIF.

## Afbeeldingsverwerking (originelen worden nooit aangepast)
- Elke foto (behalve GIF, voor animaties) wordt eenmalig omgezet naar een **verkleinde JPEG-kopie** (langste zijde `MAX_SIZE`, standaard 1920) in `CACHE_DIR` (`/cache`, Docker-volume).
- **HEIC/HEIF** wordt zo omgezet naar JPEG (pillow-heif). **EXIF-oriëntatie** wordt toegepast (foto staat rechtop).
- Cache-sleutel: pad + mtime + grootte + `MAX_SIZE`; een gewijzigd origineel geeft een nieuwe kopie.
- De gekozen foto's worden op de achtergrond **alvast omgezet**.
- Beveiliging: de app weigert te starten als `CACHE_DIR` in de fotomap ligt; paden buiten de fotomap (path traversal) geven 404.
- Lukt verkleinen niet: het origineel wordt geserveerd (HEIC dan 404).

## Slideshow (UI)
- Volgorde van een serie: **titelslide** (naam van de hoofdmap, wit op zwart, geen speciale jaartal-logica) → foto's, met na elke `COUNTDOWN_EVERY` foto's een **aftelklok**. De serie herhaalt, inclusief titel en aftellers.
- Foto's: `object-fit: contain` op zwart. Optioneel vage achtergrond (`BLUR_BACKGROUND`, standaard uit, zwaar voor de Pi).
- Overgang: crossfade via alleen `opacity` op een GPU-laag, duur `TRANSITION_SECONDS` (standaard 1, `0` = direct). Foto's worden eerst volledig gedecodeerd (`img.decode()`).
- Elke slide staat `SLIDE_SECONDS` (standaard 15) in beeld.
- HTML, CSS en JS worden met `Cache-Control: no-cache` geserveerd (geen oude versie na een update).

## Controls (klik/tik op het scherm)
- Verschijnen bij klik/tik en verdwijnen na **5 seconden** zonder interactie.
- **Vorige/volgende**-knoppen links en rechts (bladert door alle slides, ook titel en aftellers; timer start opnieuw).
- **Nieuwe set**-knop (ververs-icoon ↻) in het midden: laadt direct een nieuwe serie uit een **andere hoofdmap** (als die er is), begint bij de titelslide en zet de seriestimer opnieuw.
- **Bestandsnaam** onderin het midden, met de map eronder. Bij titel/aftelklok: de titel.
- **Voortgangsbalk** helemaal onderin: leeg bij de eerste slide, vol bij de laatste; springt per slide, geen animatie of klikfunctie.
- Toetsenbord: ← vorige, → volgende, N nieuwe set.

## Aftelklokken
- Ingesteld in `countdowns.yml` (naast `docker-compose.yml`, gekoppeld als `/config/countdowns.yml:ro`, pad via `COUNTDOWNS_FILE`).
- Per item `title` en `date` (`JJJJ-MM-DD`). Een lijst, of onder de sleutel `countdowns:`.
- Slide: titel, groot het **aantal dagen** en "nog N dagen" / "nog 1 dag"; op de dag zelf **"Vandaag!"**. Achtergrond: gradient, **per afteller een eigen kleur** (zie hieronder).
- **Datums in het verleden worden niet getoond** (gefilterd op de server én in de browser, op de lokale datum van de Pi).
- Na elke `COUNTDOWN_EVERY` foto's (standaard 5, `0` = uit) één afteller; ze rouleren binnen de serie, en elke serie begint bij de eerstvolgende datum.
- Heeft een serie minder foto's dan `COUNTDOWN_EVERY`, dan komt er toch één afteller aan het eind van de serie.
- **Kleuren:** een vast palet van 8 donkere gradients (`app/services/colors.py`), niet instelbaar in de YAML.
  - Elke nieuwe ronde (nieuwe serie of knop "nieuwe set") krijgt elke afteller (herkend aan zijn titel) een kleur; binnen de ronde blijft die gelijk.
  - Liefst elke afteller een eigen kleur; bij meer aftellers dan kleuren hergebruik, maar aftellers die na elkaar komen (ook laatste en eerste) nooit dezelfde kleur.
  - Elke ronde opnieuw gehusseld, waar mogelijk een andere kleur dan de vorige ronde.
  - Leesbaarheid: elke kleurstop heeft minstens 4.5:1 contrast met wit (WCAG AA); te lichte kleuren worden automatisch donkerder gemaakt.
  - De kleuren worden op de server bepaald en meegestuurd in `/api/photos` (`countdowns[].colors`).
- Het bestand wordt bij elke ronde opnieuw gelezen (geen herstart nodig). Ontbrekend/leeg/ongeldig bestand = geen aftellers, geen fout. Ongeldige items worden overgeslagen.

## API
| Route | Wat |
|---|---|
| `GET /` | De slideshow (`app/static/index.html`) |
| `GET /api/photos?exclude=<map>` | Nieuwe serie: `folder`, `photos` (relatieve paden), `countdowns` (`title`, `date`, `colors`), `countdownEvery`, `slideSeconds`, `refreshMinutes`, `transitionSeconds`, `blurBackground`. `exclude` = huidige map overslaan als er andere zijn |
| `GET /photo/<pad>` | De foto (verkleinde kopie uit de cache of origineel) |
| `GET /health` | `{"ok": true}` voor de Docker-healthcheck |

## Instellingen (omgevingsvariabelen)
`PHOTO_DIR`, `CACHE_DIR`, `PHOTO_COUNT`, `SLIDE_SECONDS`, `MINUTES_PER_PHOTO`, `RESCAN_MINUTES`, `MAX_SIZE`,
`TRANSITION_SECONDS`, `BLUR_BACKGROUND`, `COUNTDOWNS_FILE`, `COUNTDOWN_EVERY`, `PORT`. Zie `app/config.py` en de README.

## Code-opbouw
- `app/main.py`: alleen FastAPI-routes. `app/config.py`: `Settings` uit omgevingsvariabelen.
- `app/services/photo_service.py`: `PhotoService` (scannen per hoofdmap, serie kiezen, veilig pad, klaarzetten).
- `app/services/image_cache.py`: `ImageCache` (verkleinen/omzetten, HEIC, EXIF).
- `app/services/countdown_service.py`: `CountdownService` (YAML lezen, verleden weglaten, sorteren, kleuren per ronde).
- `app/services/colors.py`: kleurenpalet, contrastcontrole en kleurverdeling.
- `app/static/index.html`: UI-opbouw en JavaScript. `app/static/style.css`: alle styling. Geen build-stap.
- `tests/`: pytest-tests voor de services (`pip install -r requirements-dev.txt && pytest -q tests`).

## Deployment
- `Dockerfile`: `python:3.14-slim` met Debian-beveiligingsupdates; pip/setuptools worden na installatie verwijderd; draait als niet-root gebruiker, uvicorn op poort 8080, healthcheck.
- `docker-compose.yml`: Pi met NAS-volume (SMB standaard, NFS als alternatief), gegevens in `.env`. Gebruikt het image `ghcr.io/electiverob/digitaal-fotolijstje:latest` (geen `build:`) met `pull_policy: always`, zodat `docker compose up` steeds het nieuwste image ophaalt.
- `deploy/fotolijstje.service`: systemd-unit die bij het opstarten van de Pi `docker compose pull` (fout mag, dan het bestaande image) en `docker compose up -d` draait, zodat de container met een nieuw image opnieuw wordt aangemaakt. Geen Watchtower.
- `docker-compose.local.yml`: lokaal testen met een gewone map (`LOCAL_PHOTO_DIR`, standaard `./fotos`).
- GitHub Actions: tests en `pip-audit` (Python-kwetsbaarheden), Trivy-scan van het image (faalt bij HIGH/CRITICAL met een beschikbare fix), daarna multi-arch image (`linux/amd64`, `linux/arm64`) naar `ghcr.io/electiverob/digitaal-fotolijstje`. Geen armv7: pillow-heif heeft daar geen wheels.
- Dependabot (`.github/dependabot.yml`) opent wekelijks PR's voor updates van pip-pakketten, het base image en GitHub Actions.
- Versies staan vast in `requirements.txt` (inclusief `starlette`, de basis van FastAPI).
