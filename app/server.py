"""Digitaal fotolijstje: kiest willekeurig foto's uit een map en serveert een slideshow."""
import json
import os
import random
import threading
import time
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlparse

PHOTO_DIR = Path(os.environ.get("PHOTO_DIR", "/photos")).resolve()
PHOTO_COUNT = int(os.environ.get("PHOTO_COUNT", "20"))
SLIDE_SECONDS = int(os.environ.get("SLIDE_SECONDS", "15"))
REFRESH_MINUTES = int(os.environ.get("REFRESH_MINUTES", "60"))
RESCAN_MINUTES = int(os.environ.get("RESCAN_MINUTES", "360"))
PORT = int(os.environ.get("PORT", "8080"))
EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".gif", ".bmp"}
STATIC_DIR = Path(__file__).parent / "static"

_lock = threading.Lock()
_files: list[str] = []
_last_scan = 0.0


def scan() -> list[str]:
    found = []
    for root, dirs, names in os.walk(PHOTO_DIR, followlinks=False):
        # Verborgen mappen (bijv. .@__thumb, @eaDir van Synology/QNAP) overslaan
        dirs[:] = [d for d in dirs if not d.startswith((".", "@", "#"))]
        for name in names:
            if name.startswith("."):
                continue
            if Path(name).suffix.lower() in EXTENSIONS:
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


def pick() -> list[str]:
    files = all_files()
    return random.sample(files, min(PHOTO_COUNT, len(files)))


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(STATIC_DIR), **kwargs)

    def log_message(self, fmt, *args):
        pass

    def send_json(self, data):
        body = json.dumps(data).encode()
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", "application/json")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/api/photos":
            return self.send_json({
                "photos": pick(),
                "slideSeconds": SLIDE_SECONDS,
                "refreshMinutes": REFRESH_MINUTES,
            })
        if path == "/health":
            return self.send_json({"ok": True})
        if path.startswith("/photo/"):
            return self.serve_photo(unquote(path[len("/photo/"):]))
        return super().do_GET()

    def serve_photo(self, rel: str):
        target = (PHOTO_DIR / rel).resolve()
        if (PHOTO_DIR not in target.parents or not target.is_file()
                or target.suffix.lower() not in EXTENSIONS):
            return self.send_error(HTTPStatus.NOT_FOUND)
        ctype = self.guess_type(str(target))
        try:
            with open(target, "rb") as f:
                fs = os.fstat(f.fileno())
                self.send_response(HTTPStatus.OK)
                self.send_header("Content-Type", ctype)
                self.send_header("Content-Length", str(fs.st_size))
                self.send_header("Cache-Control", "max-age=86400")
                self.end_headers()
                self.copyfile(f, self.wfile)
        except OSError:
            self.send_error(HTTPStatus.NOT_FOUND)


if __name__ == "__main__":
    all_files()
    print(f"Fotolijstje draait op poort {PORT}", flush=True)
    ThreadingHTTPServer(("0.0.0.0", PORT), Handler).serve_forever()
