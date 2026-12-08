"""Instellingen, uit omgevingsvariabelen."""
import os
from dataclasses import dataclass, field
from pathlib import Path


def _bool(value: str) -> bool:
    return value.lower() in ("1", "true", "yes", "ja")


@dataclass(frozen=True)
class Settings:
    photo_dir: Path = field(default_factory=lambda: Path(os.environ.get("PHOTO_DIR", "/photos")).resolve())
    cache_dir: Path = field(default_factory=lambda: Path(os.environ.get("CACHE_DIR", "/cache")).resolve())
    photo_count: int = field(default_factory=lambda: int(os.environ.get("PHOTO_COUNT", "20")))
    slide_seconds: int = field(default_factory=lambda: int(os.environ.get("SLIDE_SECONDS", "15")))
    # Een serie blijft (aantal foto's × MINUTES_PER_PHOTO) minuten staan: 20 foto's = 1 uur, 5 foto's = 15 minuten.
    minutes_per_photo: float = field(default_factory=lambda: float(os.environ.get("MINUTES_PER_PHOTO", "3")))
    rescan_minutes: int = field(default_factory=lambda: int(os.environ.get("RESCAN_MINUTES", "360")))
    max_size: int = field(default_factory=lambda: int(os.environ.get("MAX_SIZE", "1920")))
    transition_seconds: float = field(default_factory=lambda: float(os.environ.get("TRANSITION_SECONDS", "1")))
    countdowns_file: Path = field(default_factory=lambda: Path(os.environ.get("COUNTDOWNS_FILE", "/config/countdowns.yml")))
    countdown_every: int = field(default_factory=lambda: int(os.environ.get("COUNTDOWN_EVERY", "5")))
    blur_background: bool = field(default_factory=lambda: _bool(os.environ.get("BLUR_BACKGROUND", "false")))

    def __post_init__(self):
        if self.cache_dir == self.photo_dir or self.photo_dir in self.cache_dir.parents:
            raise SystemExit("CACHE_DIR mag niet in de fotomap liggen: originele foto's worden nooit aangeraakt.")
