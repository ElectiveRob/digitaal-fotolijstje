import datetime as dt
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))
from services import CountdownService  # noqa: E402

TODAY = dt.date(2026, 11, 29)


def write(tmp_path, text):
    f = tmp_path / "countdowns.yml"
    f.write_text(text, encoding="utf-8")
    return CountdownService(f)


def test_upcoming_sorted_and_past_dropped(tmp_path):
    svc = write(tmp_path, """
- title: Wintersport
  date: 2027-02-14
- title: Disneyland
  date: 2026-12-20
- title: Al geweest
  date: 2026-11-28
- title: Vandaag
  date: 2026-11-29
""")
    assert svc.upcoming(TODAY) == [
        {"title": "Vandaag", "date": "2026-11-29"},
        {"title": "Disneyland", "date": "2026-12-20"},
        {"title": "Wintersport", "date": "2027-02-14"},
    ]


def test_missing_file_means_no_countdowns(tmp_path):
    assert CountdownService(tmp_path / "bestaat-niet.yml").upcoming(TODAY) == []


def test_directory_instead_of_file_is_ignored(tmp_path):
    (tmp_path / "countdowns.yml").mkdir()  # gebeurt als docker het bestand niet vindt
    assert CountdownService(tmp_path / "countdowns.yml").upcoming(TODAY) == []


def test_invalid_entries_and_yaml_are_skipped(tmp_path):
    svc = write(tmp_path, """
- title: Goed
  date: 2027-01-01
- title: Geen datum
- title: Foute datum
  date: 31-12-2026
- gewoon tekst
""")
    assert [c["title"] for c in svc.upcoming(TODAY)] == ["Goed"]
    assert write(tmp_path, "- [kapot").upcoming(TODAY) == []


def test_countdowns_key_is_allowed(tmp_path):
    svc = write(tmp_path, "countdowns:\n  - title: Verjaardag\n    date: '2027-03-05'\n")
    assert svc.upcoming(TODAY) == [{"title": "Verjaardag", "date": "2027-03-05"}]


def test_new_round_colors_stay_per_round_and_change_next_round(tmp_path):
    svc = write(tmp_path, "- title: A\n  date: 2027-01-01\n- title: B\n  date: 2027-02-01\n- title: C\n  date: 2027-03-01\n")
    first = {c["title"]: c["colors"] for c in svc.new_round(TODAY)}
    assert len({tuple(v) for v in first.values()}) == 3  # elk een eigen kleur
    second = {c["title"]: c["colors"] for c in svc.new_round(TODAY)}
    assert all(first[t] != second[t] for t in first)  # volgende ronde andere kleur


def test_new_round_without_countdowns(tmp_path):
    assert CountdownService(tmp_path / "nee.yml").new_round(TODAY) == []
