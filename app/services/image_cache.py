"""Verkleinde/omgezette JPEG-kopieën in een aparte cachemap. Originelen worden alleen gelezen."""
import hashlib
import threading
from pathlib import Path

from PIL import Image, ImageOps
from pillow_heif import register_heif_opener

register_heif_opener()

CONVERT = {".heic", ".heif"}  # browsers tonen dit niet: altijd omzetten naar JPEG
# Verkleind serveren maakt de slideshow op de Pi veel lichter. GIF blijft origineel (animaties).
RESIZE = {".jpg", ".jpeg", ".png", ".webp", ".bmp"} | CONVERT


class ImageCache:
    def __init__(self, cache_dir: Path, max_size: int):
        self.cache_dir = cache_dir
        self.max_size = max_size
        self._lock = threading.Lock()
        self._busy: dict[str, threading.Lock] = {}

    @staticmethod
    def handles(path: Path) -> bool:
        return path.suffix.lower() in RESIZE

    @staticmethod
    def must_convert(path: Path) -> bool:
        return path.suffix.lower() in CONVERT

    def get(self, src: Path) -> Path:
        """Geef het pad naar de JPEG-kopie van src; maak hem eenmalig aan als hij nog niet bestaat."""
        st = src.stat()
        key = hashlib.sha1(f"{src}|{st.st_mtime_ns}|{st.st_size}|{self.max_size}".encode()).hexdigest()
        out = self.cache_dir / f"{key}.jpg"
        if out.exists():
            return out
        with self._lock:
            lock = self._busy.setdefault(key, threading.Lock())
        with lock:
            if not out.exists():
                self._convert(src, out)
        with self._lock:
            self._busy.pop(key, None)
        return out

    def _convert(self, src: Path, out: Path) -> None:
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        with Image.open(src) as im:
            im = ImageOps.exif_transpose(im).convert("RGB")  # rechtop volgens EXIF
            im.thumbnail((self.max_size, self.max_size))
            tmp = out.with_suffix(".tmp")
            im.save(tmp, "JPEG", quality=88, optimize=True)
            tmp.replace(out)
