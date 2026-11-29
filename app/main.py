"""Digitaal fotolijstje: kiest willekeurig foto's uit een map en serveert een slideshow (FastAPI)."""
import hashlib
import os
import random
import threading
import time
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from PIL import Image, ImageOps
from pillow_heif import register_heif_opener

register_heif_opener()

PHOTO_DIR = Path(os.environ.get("PHOTO_DIR", "/photos")).resolve()
PHOTO_COUNT = int(os.environ.get("PHOTO_COUNT", "20"))
SLIDE_SECONDS = int(os.environ.get("SLIDE_SECONDS", "15"))
REFRESH_MINUTES = int(os.environ.get("REFRESH_MINUTES", "60"))
RESCAN_MINUTES = int(os.environ.get("RESCAN_MINUTES", "360"))
CACHE_DIR = Path(os.environ.get("CACHE_DIR", "/cache"))
MAX_SIZE = int(os.environ.get("MAX_SIZE", "1920"))  # langste zijde van verkleinde foto's (schermresolutie)
TRANSITION_SECONDS = float(os.environ.get("TRANSITION_SECONDS", "1"))  # 0 = geen overgang
BLUR_BACKGROUND = os.environ.get("BLUR_BACKGROUND", "false").lower() in ("1", "true", "yes", "ja")
if CACHE_DIR.resolve() == PHOTO_DIR or PHOTO_DIR in CACHE_DIR.resolve().parents:
    raise SystemExit("CACHE_DIR mag niet in de fotomap liggen: originele foto's worden nooit aangeraakt.")
CONVERT = {".heic", ".heif"}  # browsers tonen dit niet: server zet om naar JPEG
# Verkleind serveren (kopie in de cache) maakt de slideshow op de Pi veel lichter.
# GIF blijft origineel, zodat animaties werken.
RESIZE = {".jpg", ".jpeg", ".png", ".webp", ".bmp"} | CONVERT
EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".gif", ".bmp"} | CONVERT
STATIC_DIR = Path(__file__).parent / "static"

_lock = threading.Lock()
_files: list[str] = []
_last_scan = 0.0


def scan() -> list[str]:
    found = []
    for root, dirs, names in os.walk(PHOTO_DIR, followlinks=False):
        # Verborgen/systeemmappen van NAS'en overslaan (@eaDir, .@__thumb, #recycle)
        dirs[:] = [d for d in dirs if not d.startswith((".", "@", "#"))]
        for name in names:
            if not name.startswith(".") and Path(name).suffix.lower() in EXTENSIONS:
                found.append(os.path.relpath(os.path.join(root, name), PHOTO_DIR))
    return found


def all_files() -> list[str]:
    global _files, _last_scan
    with _lock:
        if not _files or time.time() - _last_scan > RESCAN_MINUTES * 60:
            _files = scan()
            _last_scan = time.time()
            print(f"{len(_files)} foto's gevonden in {PHOTO_DIR}", flush=True)
        return _files


@asynccontextmanager
async def lifespan(_app: FastAPI):
    all_files()  # fotomap direct bij het opstarten doorzoeken
    yield


_converting: dict[str, threading.Lock] = {}


def cached_jpeg(src: Path) -> Path:
    """Maak (eenmalig) een verkleinde JPEG-kopie in de cache, rechtop gedraaid volgens EXIF.
    Het origineel wordt alleen gelezen, nooit aangepast."""
    st = src.stat()
    key = hashlib.sha1(f"{src}|{st.st_mtime_ns}|{st.st_size}|{MAX_SIZE}".encode()).hexdigest()
    out = CACHE_DIR / f"{key}.jpg"
    if out.exists():
        return out
    with _lock:
        lock = _converting.setdefault(key, threading.Lock())
    with lock:
        if not out.exists():
            CACHE_DIR.mkdir(parents=True, exist_ok=True)
            with Image.open(src) as im:
                im = ImageOps.exif_transpose(im).convert("RGB")
                im.thumbnail((MAX_SIZE, MAX_SIZE))
                tmp = out.with_suffix(".tmp")
                im.save(tmp, "JPEG", quality=88, optimize=True)
                tmp.replace(out)
    with _lock:
        _converting.pop(key, None)
    return out


def preconvert(rels: list[str]) -> None:
    """Zet de gekozen foto's alvast om, zodat de slideshow niet hoeft te wachten."""
    for rel in rels:
        if Path(rel).suffix.lower() in RESIZE:
            try:
                cached_jpeg(PHOTO_DIR / rel)
            except Exception as e:  # kapotte foto: overslaan
                print(f"Kon {rel} niet omzetten: {e}", flush=True)


app = FastAPI(title="Digitaal fotolijstje", docs_url=None, redoc_url=None, lifespan=lifespan)


@app.middleware("http")
async def no_cache_html(request, call_next):
    response = await call_next(request)
    if request.url.path == "/" or request.url.path.endswith(".html"):
        response.headers["Cache-Control"] = "no-cache"  # altijd de nieuwste versie van de pagina
    return response


@app.get("/api/photos")
def photos():
    files = all_files()
    chosen = random.sample(files, min(PHOTO_COUNT, len(files)))
    threading.Thread(target=preconvert, args=(chosen,), daemon=True).start()
    return {
        "photos": chosen,
        "slideSeconds": SLIDE_SECONDS,
        "refreshMinutes": REFRESH_MINUTES,
        "transitionSeconds": TRANSITION_SECONDS,
        "blurBackground": BLUR_BACKGROUND,
    }


@app.get("/health")
def health():
    return {"ok": True}


@app.get("/photo/{rel:path}")
def photo(rel: str):
    target = (PHOTO_DIR / rel).resolve()
    if (PHOTO_DIR not in target.parents or not target.is_file()
            or target.suffix.lower() not in EXTENSIONS):
        raise HTTPException(status_code=404)
    if target.suffix.lower() in RESIZE:
        try:
            target = cached_jpeg(target)
        except Exception:
            if target.suffix.lower() in CONVERT:
                raise HTTPException(status_code=404)
            # verkleinen mislukt: dan maar het origineel
    return FileResponse(target, headers={"Cache-Control": "max-age=86400"})


app.mount("/", StaticFiles(directory=STATIC_DIR, html=True), name="static")
