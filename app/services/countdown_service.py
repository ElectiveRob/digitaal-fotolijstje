"""Aftelklokken uit een YAML-bestand."""
import datetime as dt
import threading
from pathlib import Path

import yaml

from .colors import PALETTE, assign_colors


class CountdownService:
    def __init__(self, path: Path):
        self.path = path
        self._lock = threading.Lock()
        self._colors: dict[str, int] = {}  # kleur per afteller-titel in de huidige ronde

    def load(self) -> list[dict]:
        """Lees het bestand opnieuw (aanpassingen werken zonder herstart).
        Ontbreekt het bestand of is het ongeldig, dan zijn er gewoon geen aftellers."""
        if not self.path.is_file():
            return []
        try:
            data = yaml.safe_load(self.path.read_text(encoding="utf-8")) or []
        except (OSError, yaml.YAMLError) as e:
            print(f"Kon {self.path} niet lezen: {e}", flush=True)
            return []
        if isinstance(data, dict):  # ook toegestaan: "countdowns:" als hoofdsleutel
            data = data.get("countdowns") or []
        items = []
        for entry in data if isinstance(data, list) else []:
            try:
                title = str(entry["title"]).strip()
                date = entry["date"]
                if not isinstance(date, dt.date):
                    date = dt.date.fromisoformat(str(date))
                if title:
                    items.append({"title": title, "date": date})
            except (KeyError, TypeError, ValueError):
                print(f"Ongeldige aftelklok overgeslagen: {entry!r}", flush=True)
        return items

    def upcoming(self, today: dt.date | None = None) -> list[dict]:
        """Aftellers van vandaag of later, op datum gesorteerd. Datums in het verleden vallen af."""
        today = today or dt.date.today()
        items = [c for c in self.load() if c["date"] >= today]
        items.sort(key=lambda c: c["date"])
        return [{"title": c["title"], "date": c["date"].isoformat()} for c in items]

    def new_round(self, today: dt.date | None = None) -> list[dict]:
        """Aftellers voor een nieuwe ronde (na elke serie of via de knop "nieuwe set"), elk met een eigen
        gradient. De kleuren blijven de hele ronde gelijk en wisselen bij de volgende ronde."""
        items = self.upcoming(today)
        with self._lock:
            self._colors = assign_colors([c["title"] for c in items], previous=self._colors)
            return [{**c, "colors": PALETTE[self._colors[c["title"]]]} for c in items]
