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


class PhotoService:
    def __init__(self, photo_dir: Path, cache: ImageCache, rescan_minutes: int = 360):
        self.photo_dir = photo_dir.resolve()
        self.cache = cache
        self.rescan_seconds = rescan_minutes * 60
        self._lock = threading.Lock()
        self._files: list[str] = []
        self._last_scan = 0.0

    # --- ophalen ---------------------------------------------------------
    def scan(self) -> list[str]:
        """Doorzoek de fotomap (met submappen) en geef relatieve paden terug."""
        found = []
        for root, dirs, names in os.walk(self.photo_dir, followlinks=False):
            dirs[:] = [d for d in dirs if not d.startswith(SKIP_DIR_PREFIXES)]
            for name in names:
                if not name.startswith(".") and Path(name).suffix.lower() in EXTENSIONS:
                    found.append(os.path.relpath(os.path.join(root, name), self.photo_dir))
        return found

    def all_photos(self) -> list[str]:
        """Alle foto's, uit het geheugen; opnieuw scannen als de lijst te oud is."""
        with self._lock:
            if not self._files or time.time() - self._last_scan > self.rescan_seconds:
                self._files = self.scan()
                self._last_scan = time.time()
                print(f"{len(self._files)} foto's gevonden in {self.photo_dir}", flush=True)
            return self._files

    def pick_random(self, count: int) -> list[str]:
        """Kies willekeurig `count` verschillende foto's en zet ze op de achtergrond alvast klaar."""
        files = self.all_photos()
        chosen = random.sample(files, min(count, len(files)))
        threading.Thread(target=self.prepare, args=(chosen,), daemon=True).start()
        return chosen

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
