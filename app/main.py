"""Digitaal fotolijstje: FastAPI-routes. De fotologica zit in services/."""
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from config import Settings
from services import CountdownService, ImageCache, PhotoService
from services.photo_service import PhotoNotFound, series_minutes

STATIC_DIR = Path(__file__).parent / "static"

settings = Settings()
photo_service = PhotoService(
    photo_dir=settings.photo_dir,
    cache=ImageCache(settings.cache_dir, settings.max_size),
    rescan_minutes=settings.rescan_minutes,
)
countdown_service = CountdownService(settings.countdowns_file)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    photo_service.albums()  # fotomap direct bij het opstarten doorzoeken
    yield


app = FastAPI(title="Digitaal fotolijstje", docs_url=None, redoc_url=None, lifespan=lifespan)


@app.middleware("http")
async def no_cache_html(request, call_next):
    response = await call_next(request)
    if request.url.path == "/" or request.url.path.endswith((".html", ".css", ".js")):
        response.headers["Cache-Control"] = "no-cache"  # altijd de nieuwste versie van pagina en styling
    return response


@app.get("/api/photos")
def photos(exclude: str | None = None):
    """Nieuwe serie. `exclude`: huidige hoofdmap, zodat de knop "nieuwe set" echt iets anders geeft."""
    folder, chosen = photo_service.pick_series(settings.photo_count, exclude=exclude)
    return {
        "folder": folder,  # naam van de gekozen hoofdmap, voor de titelslide
        "photos": chosen,
        "slideSeconds": settings.slide_seconds,
        "refreshMinutes": series_minutes(len(chosen), settings.minutes_per_photo),  # daarna een nieuwe serie
        "transitionSeconds": settings.transition_seconds,
        "blurBackground": settings.blur_background,
        "countdowns": countdown_service.new_round(),  # met kleuren voor deze ronde
        "countdownEvery": settings.countdown_every,  # na elke N foto's een aftelklok
    }


@app.get("/health")
def health():
    return {"ok": True}


@app.get("/photo/{rel:path}")
def photo(rel: str):
    try:
        path = photo_service.display_file(rel)
    except PhotoNotFound:
        raise HTTPException(status_code=404)
    return FileResponse(path, headers={"Cache-Control": "max-age=86400"})


app.mount("/", StaticFiles(directory=STATIC_DIR, html=True), name="static")
