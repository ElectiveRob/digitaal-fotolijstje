"""Foto's vinden, willekeurig kiezen en klaarzetten om te tonen."""
import os
import random
import threading
import time
from pathlib import Path

from .image_cache import CONVERT, ImageCache

EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".gif", ".bmp"} | CONVERT
SKIP_DIR_PREFIXES = (".", "@", "#")  # NAS-systeemmappen: @eaDir, .@__thumb, #recycle


class PhotoNotFound(Exception):
    pass


def series_minutes(photo_count: int, minutes_per_photo: float) -> float:
    """Hoe lang een serie blijft staan voor er een nieuwe komt: aantal foto's × minuten per foto.
    Een korte serie (bijv. 5 foto's) staat zo korter in beeld dan een volle serie van 20.
    Minimaal 1 minuut, zodat een lege map of een instelling van 0 geen eindeloze herlaadlus geeft."""
    return max(1.0, photo_count * minutes_per_photo)


class PhotoService:
    def __init__(self, photo_dir: Path, cache: ImageCache, rescan_minutes: int = 360):
        self.photo_dir = photo_dir.resolve()
        self.cache = cache
        self.rescan_seconds = rescan_minutes * 60
        self._lock = threading.Lock()
        self._albums: dict[str, list[str]] = {}
        self._last_scan = 0.0

    # --- ophalen ---------------------------------------------------------
    def scan(self) -> dict[str, list[str]]:
        """Doorzoek de fotomap en groepeer de foto's per hoofdmap (bijv. per jaar).
        Foto's die los in de rootmap staan en lege hoofdmappen worden overgeslagen."""
        albums: dict[str, list[str]] = {}
        for root, dirs, names in os.walk(self.photo_dir, followlinks=False):
            dirs[:] = [d for d in dirs if not d.startswith(SKIP_DIR_PREFIXES)]
            rel_root = os.path.relpath(root, self.photo_dir)
            if rel_root == ".":
                continue  # losse foto's in de rootmap horen bij geen enkele hoofdmap
            top = Path(rel_root).parts[0]
            for name in names:
                if not name.startswith(".") and Path(name).suffix.lower() in EXTENSIONS:
                    albums.setdefault(top, []).append(os.path.join(rel_root, name))
        return albums

    def albums(self) -> dict[str, list[str]]:
        """Alle hoofdmappen met hun foto's, uit het geheugen; opnieuw scannen als dat te oud is."""
        with self._lock:
            if not self._albums or time.time() - self._last_scan > self.rescan_seconds:
                self._albums = self.scan()
                self._last_scan = time.time()
                total = sum(len(v) for v in self._albums.values())
                print(f"{total} foto's in {len(self._albums)} hoofdmappen gevonden in {self.photo_dir}", flush=True)
            return self._albums

    def pick_series(self, count: int, exclude: str | None = None) -> tuple[str | None, list[str]]:
        """Kies een willekeurige hoofdmap (elke map even veel kans) en daaruit willekeurig `count`
        foto's, inclusief submappen. Heeft de map er minder, dan komen ze allemaal mee.
        Met `exclude` wordt die map overgeslagen als er ook andere zijn (knop "nieuwe set").
        De gekozen foto's worden op de achtergrond alvast klaargezet."""
        albums = self.albums()
        if not albums:
            return None, []
        options = sorted(albums)
        if exclude in albums and len(options) > 1:
            options.remove(exclude)
        folder = random.choice(options)
        files = albums[folder]
        chosen = random.sample(files, min(count, len(files)))
        threading.Thread(target=self.prepare, args=(chosen,), daemon=True).start()
        return folder, chosen

    # --- tonen -----------------------------------------------------------
    def resolve(self, rel: str) -> Path:
        """Veilig pad binnen de fotomap; voorkomt toegang tot bestanden erbuiten."""
        target = (self.photo_dir / rel).resolve()
        if (self.photo_dir not in target.parents or not target.is_file()
                or target.suffix.lower() not in EXTENSIONS):
            raise PhotoNotFound(rel)
        return target

    def display_file(self, rel: str) -> Path:
        """Het bestand dat de browser krijgt: een verkleinde kopie uit de cache, of het origineel."""
        target = self.resolve(rel)
        if not self.cache.handles(target):
            return target
        try:
            return self.cache.get(target)
        except Exception:
            if self.cache.must_convert(target):
                raise PhotoNotFound(rel)
            return target  # verkleinen mislukt: dan maar het origineel

    def prepare(self, rels: list[str]) -> None:
        """Zet foto's alvast om, zodat de slideshow niet hoeft te wachten."""
        for rel in rels:
            try:
                self.display_file(rel)
            except Exception as e:
                print(f"Kon {rel} niet klaarzetten: {e}", flush=True)
