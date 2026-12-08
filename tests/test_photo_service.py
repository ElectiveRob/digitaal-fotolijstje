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
    for year, n in [("2019", 30), ("2020", 3)]:
        for i in range(n):
            month = photos / year / f"{i % 12 + 1:02d}"
            month.mkdir(parents=True, exist_ok=True)
            Image.new("RGB", (3000, 2000)).save(month / f"foto{i}.jpg")
    (photos / "leeg").mkdir()
    (photos / "@eaDir").mkdir()
    Image.new("RGB", (10, 10)).save(photos / "@eaDir" / "thumb.jpg")
    Image.new("RGB", (10, 10)).save(photos / "los-in-root.jpg")
    (photos / "2019" / "notitie.txt").write_text("geen foto")
    return PhotoService(photos, ImageCache(tmp_path / "cache", 1920))


def test_scan_groups_by_top_folder(service):
    albums = service.albums()
    assert sorted(albums) == ["2019", "2020"]  # lege map, systeemmap en losse rootfoto vallen af
    assert len(albums["2019"]) == 30 and len(albums["2020"]) == 3


def test_series_comes_from_one_top_folder(service):
    for _ in range(20):
        folder, chosen = service.pick_series(20)
        assert folder in ("2019", "2020")
        assert all(p.startswith(folder + "/") for p in chosen)
        assert len(chosen) == len(set(chosen)) == (20 if folder == "2019" else 3)


def test_every_top_folder_gets_picked(service):
    assert {service.pick_series(5)[0] for _ in range(200)} == {"2019", "2020"}


def test_empty_photo_dir(tmp_path):
    (tmp_path / "photos").mkdir()
    svc = PhotoService(tmp_path / "photos", ImageCache(tmp_path / "cache", 1920))
    assert svc.pick_series(20) == (None, [])


def test_resolve_blocks_paths_outside_photo_dir(service):
    for bad in ["../cache/x.jpg", "/etc/passwd", "2019/notitie.txt", "bestaat-niet.jpg"]:
        with pytest.raises(PhotoNotFound):
            service.resolve(bad)


def test_display_file_is_resized_copy_and_original_untouched(service):
    original = service.photo_dir / "2019" / "01" / "foto0.jpg"
    before = (original.stat().st_mtime_ns, original.read_bytes())
    shown = service.display_file("2019/01/foto0.jpg")
    assert shown.parent == service.cache.cache_dir
    assert max(Image.open(shown).size) == 1920
    assert (original.stat().st_mtime_ns, original.read_bytes()) == before


def test_exclude_picks_another_folder(service):
    assert all(service.pick_series(5, exclude="2019")[0] == "2020" for _ in range(30))


def test_exclude_with_only_one_folder_still_returns_it(tmp_path):
    photos = tmp_path / "photos" / "2019"
    photos.mkdir(parents=True)
    Image.new("RGB", (10, 10)).save(photos / "a.jpg")
    svc = PhotoService(tmp_path / "photos", ImageCache(tmp_path / "cache", 1920))
    assert svc.pick_series(5, exclude="2019") == ("2019", ["2019/a.jpg"])


def test_serie_duurt_minuten_per_foto():
    from services.photo_service import series_minutes
    assert series_minutes(20, 3) == 60  # volle serie: 1 uur
    assert series_minutes(5, 3) == 15   # korte serie: korter in beeld
    assert series_minutes(0, 3) == 1    # lege map: geen herlaadlus
    assert series_minutes(5, 0) == 1
