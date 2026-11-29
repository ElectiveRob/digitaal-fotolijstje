import sys
from pathlib import Path

import pytest
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))
from services import ImageCache, PhotoService  # noqa: E402
from services.photo_service import PhotoNotFound  # noqa: E402


@pytest.fixture
def service(tmp_path):
    photos = tmp_path / "photos"
    (photos / "sub").mkdir(parents=True)
    (photos / "@eaDir").mkdir()
    for i in range(30):
        Image.new("RGB", (3000, 2000)).save(photos / ("sub" if i % 2 else ".") / f"foto{i}.jpg")
    Image.new("RGB", (10, 10)).save(photos / "@eaDir" / "thumb.jpg")
    (photos / "notitie.txt").write_text("geen foto")
    return PhotoService(photos, ImageCache(tmp_path / "cache", 1920))


def test_scan_skips_system_dirs_and_non_photos(service):
    files = service.all_photos()
    assert len(files) == 30
    assert not any("@eaDir" in f or f.endswith(".txt") for f in files)


def test_pick_random_returns_unique_photos(service):
    chosen = service.pick_random(20)
    assert len(chosen) == 20 and len(set(chosen)) == 20


def test_resolve_blocks_paths_outside_photo_dir(service):
    for bad in ["../cache/x.jpg", "/etc/passwd", "notitie.txt", "bestaat-niet.jpg"]:
        with pytest.raises(PhotoNotFound):
            service.resolve(bad)


def test_display_file_is_resized_copy_and_original_untouched(service):
    original = service.photo_dir / "foto0.jpg"
    before = (original.stat().st_mtime_ns, original.read_bytes())
    shown = service.display_file("foto0.jpg")
    assert shown.parent == service.cache.cache_dir
    assert max(Image.open(shown).size) == 1920
    assert (original.stat().st_mtime_ns, original.read_bytes()) == before
