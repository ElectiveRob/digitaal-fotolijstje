# Digitaal fotolijstje

> Een volledig overzicht van alle features staat in [FEATURES.md](FEATURES.md).

Een eenvoudig digitaal fotolijstje voor de Raspberry Pi. Een kleine webapp ([FastAPI](https://fastapi.tiangolo.com/)) in Docker toont foto's van je NAS als slideshow.
De Pi laat de pagina zien in een browser in kioskmodus (volledig scherm, geen knoppen).

**Zo wordt er gekozen:** steeds kiest het lijstje willekeurig één **hoofdmap**, bijvoorbeeld
een jaartal, waarbij elke hoofdmap even veel kans heeft. Daaruit komen willekeurig `PHOTO_COUNT` foto's (standaard 20),
inclusief alle submappen zoals maanden. Heeft de map minder foto's, dan worden ze allemaal getoond.
De serie begint met een **titelslide** met de naam van de hoofdmap. Die komt bij elke herhaling terug.
Een serie blijft **3 minuten per foto** staan (`MINUTES_PER_PHOTO`): 20 foto's = 1 uur, een korte serie van 5 foto's = 15 minuten.
Daarna komt er een nieuwe hoofdmap met nieuwe foto's.

```
fotos/            <- deze map koppel je
  2019/           <- hoofdmap = titel "2019"
    01/ 02/ ...   <- submappen worden meegenomen
  2020/
  Vakantie/       <- elke naam werkt, ook geen jaartal
```

Foto's die los in de bovenste map staan, en lege hoofdmappen, worden overgeslagen.

- Tussen de foto's verschijnen **aftelklokken** uit `countdowns.yml` (zie hieronder).
- Klik of tik op het scherm voor de controls (ze verdwijnen na 5 seconden): vorige/volgende, een **ververs-knop** in het midden
  voor direct een nieuwe set uit een andere map, de bestandsnaam (met map) en een voortgangsbalk door de serie.
  Met een toetsenbord: ← en → om te bladeren, N voor een nieuwe set.
- Systeemmappen van NAS'en (`@eaDir`, `.@__thumb`, `#recycle`) worden overgeslagen.
- Ondersteund: JPG, PNG, WebP, GIF, BMP en **HEIC/HEIF** (iPhone).
- Voor een soepele slideshow op de Pi maakt de server van elke foto eenmalig een verkleinde JPEG-kopie
  (rechtop gedraaid, maximaal `MAX_SIZE` pixels) in het `cache`-volume. HEIC wordt zo ook omgezet. De gekozen
  foto's worden alvast op de achtergrond verwerkt. **Je originele foto's worden alleen gelezen, nooit aangepast.**
- De NAS wordt alleen-lezen gekoppeld: het lijstje kan nooit foto's wijzigen of verwijderen.

## Instellingen

| Variabele | Standaard | Betekenis |
|---|---|---|
| `PHOTO_COUNT` | `20` | Aantal willekeurige foto's uit de gekozen hoofdmap |
| `SLIDE_SECONDS` | `15` | Seconden per foto |
| `MINUTES_PER_PHOTO` | `3` | Een serie blijft aantal foto's × zoveel minuten staan, daarna een nieuwe hoofdmap en nieuwe foto's |
| `RESCAN_MINUTES` | `360` | Hoe vaak de fotomap opnieuw wordt doorzocht |
| `PHOTO_DIR` | `/photos` | Fotomap in de container |
| `TRANSITION_SECONDS` | `1` | Duur van de overgang in seconden, `0` = direct wisselen |
| `BLUR_BACKGROUND` | `false` | Vage foto als achtergrond (mooi, maar zwaar voor de Pi) |
| `COUNTDOWN_EVERY` | `5` | Na elke zoveel foto's een aftelklok, `0` = uit |
| `MAX_SIZE` | `1920` | Langste zijde (pixels) van de verkleinde kopieën, stem af op je scherm |
| `CACHE_DIR` | `/cache` | Map voor verkleinde/omgezette kopieën |

## Aftelklokken

Zet je aftelklokken in `countdowns.yml`, naast `docker-compose.yml`:

```yaml
- title: Disneyland
  date: 2027-04-18

- title: Wintersport
  date: 2027-02-13
```

- Na elke `COUNTDOWN_EVERY` foto's (standaard 5) komt er een aftelklok, steeds de volgende uit de lijst.
  Elke serie begint opnieuw bij de eerstvolgende datum; is die voorbij, dan schuift de volgende vanzelf op.
  Heeft de gekozen map minder foto's, dan komt er één aftelklok aan het eind van de serie.
- De slide toont de titel en het aantal dagen ("nog 12 dagen"). Op de dag zelf staat er "Vandaag!".
- Elke aftelklok krijgt een eigen kleurverloop. Die kleur blijft de hele serie hetzelfde en wisselt bij de volgende ronde.
  Alle kleuren zijn donker genoeg voor goed leesbare witte tekst.
- Datums in het verleden worden niet meer getoond.
- Je kunt het bestand aanpassen terwijl het lijstje draait. Bij de volgende serie wordt het opgepikt.
- Geen `countdowns.yml`, of een lege lijst, betekent gewoon geen aftelklokken.

## Installatie op de Raspberry Pi

Gebruik een Raspberry Pi 3, 4 of 5 met **Raspberry Pi OS 64-bit** (de 32-bit versie wordt niet ondersteund,
omdat de HEIC-bibliotheek daar niet voor bestaat).

1. Installeer Docker:
   ```bash
   curl -fsSL https://get.docker.com | sh
   sudo usermod -aG docker $USER   # daarna opnieuw inloggen
   ```
2. Haal de code op en maak je instellingen (de Pi bouwt zelf niets, maar heeft wel
   `docker-compose.yml`, `.env` en `countdowns.yml` nodig):
   ```bash
   git clone https://github.com/electiverob/digitaal-fotolijstje.git
   cd digitaal-fotolijstje
   cp .env.example .env
   nano .env        # NAS-adres, share en inloggegevens invullen
   ```
3. Kies in `docker-compose.yml` het volume voor **SMB/CIFS** (standaard) of **NFS** (zie hieronder).
4. Start (haalt het kant-en-klare image op, zie hieronder):
   ```bash
   docker compose up -d
   ```
5. Controleer op een andere computer: `http://<ip-van-de-pi>:8080`
6. Laat de Pi bij elke start het nieuwste image ophalen, zie
   [Automatisch bijwerken bij het opstarten](#automatisch-bijwerken-bij-het-opstarten).

### SMB/CIFS (Synology, QNAP, Windows)

Standaard in `docker-compose.yml`. Vul in `.env` `NAS_HOST`, `NAS_SHARE`, `NAS_USER` en
`NAS_PASSWORD` in. Tip: maak op de NAS een aparte gebruiker met alleen leesrechten op de fotomap.
Op de Pi is `cifs-utils` nodig: `sudo apt install cifs-utils`.

### NFS

Zet in `docker-compose.yml` het SMB-blok in commentaar en activeer het NFS-blok. Vul
`NAS_HOST` en `NAS_NFS_PATH` (bijv. `/volume1/photo`) in `.env` in. Geef op de NAS het IP-adres
van de Pi leesrechten op de NFS-share. Op de Pi is `nfs-common` nodig: `sudo apt install nfs-common`.

## Kioskmodus op de Pi

Gebruik Raspberry Pi OS **met desktop**. Installeer Chromium en zet de muiscursor uit:

```bash
sudo apt install chromium-browser unclutter
```

Maak een autostart-bestand zodat het lijstje na het opstarten meteen verschijnt.

**Raspberry Pi OS Bookworm (Wayland/labwc)** – voeg toe aan `~/.config/labwc/autostart`:
```bash
chromium-browser --kiosk --noerrdialogs --disable-infobars --incognito \
  --check-for-update-interval=31536000 http://localhost:8080 &
```

**Oudere versies (X11/LXDE)** – voeg toe aan `~/.config/lxsession/LXDE-pi/autostart`:
```
@xset s off
@xset -dpms
@xset s noblank
@unclutter -idle 3
@chromium-browser --kiosk --noerrdialogs --disable-infobars --incognito http://localhost:8080
```

Zet in `raspi-config` → *System Options* → *Boot / Auto Login* automatisch inloggen op de desktop aan,
en schakel onder *Display Options* het schermbeveiliging/blanking uit.

## Kant-en-klaar image en automatisch bijwerken

Bij elke push naar `main` bouwt GitHub Actions een multi-arch image (amd64 en arm64) en zet het in
`ghcr.io/electiverob/digitaal-fotolijstje:latest`. `docker-compose.yml` gebruikt dat image, dus de Pi
hoeft niet zelf te bouwen. Het image is openbaar, inloggen bij `ghcr.io` is niet nodig.

In `docker-compose.yml` staat `pull_policy: always`. Zonder die regel haalt `docker compose up` geen
nieuwer image op zolang er al een lokaal staat. Met de regel kijkt elke `docker compose up -d` of er een
nieuwe versie is en maakt de container dan opnieuw aan.

### Automatisch bijwerken bij het opstarten

`restart: unless-stopped` alleen is niet genoeg: Docker start na een reboot dan gewoon de **oude**
container, zonder naar een nieuw image te kijken. Daarom staat er een systemd-unit in
[`deploy/fotolijstje.service`](deploy/fotolijstje.service) die bij elke start `docker compose pull` en
`docker compose up -d` draait. Lukt het ophalen niet (bijv. geen internet), dan start het lijstje gewoon
met het image dat er al is.

Controleer in het bestand `User=` en `WorkingDirectory=` (standaard gebruiker `pi` en
`/home/pi/digitaal-fotolijstje`) en installeer het:

```bash
sudo cp deploy/fotolijstje.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now fotolijstje.service
```

Handig:

- Status bekijken: `systemctl status fotolijstje` en `docker compose logs -f`
- Nu meteen bijwerken zonder reboot: `sudo systemctl restart fotolijstje` (of `docker compose up -d`)
- Oude images opruimen: `docker image prune -f`

Een wijziging in `docker-compose.yml`, `.env` of `countdowns.yml` op GitHub komt niet vanzelf op de Pi;
haal die op met `git pull`.

## Lokaal testen met Docker (bijv. op je Mac)

Met `docker-compose.local.yml` koppel je een gewone map op je computer in plaats van de NAS.
Je hebt alleen [Docker Desktop](https://www.docker.com/products/docker-desktop/) nodig.

```bash
mkdir -p fotos/2024 fotos/2025   # zet in elke submap een paar foto's
docker compose -f docker-compose.local.yml up --build
# open http://localhost:8080
```

Een andere map gebruiken, bijvoorbeeld je Afbeeldingen-map:

```bash
LOCAL_PHOTO_DIR=~/Pictures docker compose -f docker-compose.local.yml up --build
```

Je kunt `LOCAL_PHOTO_DIR=...` ook in `.env` zetten. Stoppen doe je met `Ctrl+C`, of met
`docker compose -f docker-compose.local.yml down`. De map `fotos/` gaat niet mee naar git.

## Lokaal testen zonder Docker

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cd app && PHOTO_DIR=~/Pictures CACHE_DIR=/tmp/fotolijstje-cache uvicorn main:app --reload --port 8080
# open http://localhost:8080
```

## Opbouw van de code

```
app/
  main.py                    FastAPI-routes (alleen HTTP)
  config.py                  instellingen uit omgevingsvariabelen
  services/
    photo_service.py         foto's per hoofdmap zoeken, serie kiezen, veilig pad bepalen
    image_cache.py           verkleinde/omgezette JPEG-kopieën in de cache (HEIC, EXIF)
    countdown_service.py     aftelklokken uit countdowns.yml
    colors.py                kleurenpalet en kleurverdeling voor de aftelklokken
  static/index.html          de slideshow in de browser (HTML + JavaScript)
  static/style.css           de styling
tests/                       pytest-tests voor de services
```

Tests draaien:

```bash
pip install -r requirements-dev.txt
pytest -q tests
```
