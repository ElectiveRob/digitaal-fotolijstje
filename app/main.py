"""Digitaal fotolijstje: kiest willekeurig foto's uit een map en serveert een slideshow (FastAPI)."""
import os
import random
import threading
import time
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

PHOTO_DIR = Path(os.environ.get("PHOTO_DIR", "/photos")).resolve()
PHOTO_COUNT = int(os.environ.get("PHOTO_COUNT", "20"))
SLIDE_SECONDS = int(os.environ.get("SLIDE_SECONDS", "15"))
REFRESH_MINUTES = int(os.environ.get("REFRESH_MINUTES", "60"))
RESCAN_MINUTES = int(os.environ.get("RESCAN_MINUTES", "360"))
EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".gif", ".bmp"}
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


app = FastAPI(title="Digitaal fotolijstje", docs_url=None, redoc_url=None, lifespan=lifespan)


@app.get("/api/photos")
def photos():
    files = all_files()
    return {
        "photos": random.sample(files, min(PHOTO_COUNT, len(files))),
        "slideSeconds": SLIDE_SECONDS,
        "refreshMinutes": REFRESH_MINUTES,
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
    return FileResponse(target, headers={"Cache-Control": "max-age=86400"})


app.mount("/", StaticFiles(directory=STATIC_DIR, html=True), name="static")
