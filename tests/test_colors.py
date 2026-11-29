import random
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))
from services.colors import MIN_CONTRAST, PALETTE, assign_colors, contrast_with_white, dim_until_readable  # noqa: E402


def neighbours_differ(titles, colors):
    n = len(titles)
    return all(colors[titles[i]] != colors[titles[(i + 1) % n]] for i in range(n)) if n > 1 else True


def test_palette_is_readable_with_white_text():
    for stops in PALETTE:
        assert all(contrast_with_white(c) >= MIN_CONTRAST for c in stops)


def test_too_light_color_is_dimmed():
    assert contrast_with_white(dim_until_readable("#ffd966")) >= MIN_CONTRAST


@pytest.mark.parametrize("n", [1, 2, 3, 5, 8])
def test_unique_colors_when_enough(n):
    titles = [f"Afteller {i}" for i in range(n)]
    colors = assign_colors(titles, rng=random.Random(n))
    assert set(colors) == set(titles)
    assert len(set(colors.values())) == n


@pytest.mark.parametrize("n", [2, 3, 9, 13, 20])
def test_neighbours_never_same_color_also_with_reuse(n):
    titles = [f"x{i}-{random.random()}" for i in range(n)]
    for seed in range(50):
        assert neighbours_differ(titles, assign_colors(titles, rng=random.Random(seed)))


def test_new_round_gives_other_color_where_possible():
    titles = ["Zeilen", "Opa 80", "Kerst", "Concert"]
    rng = random.Random(1)
    prev = assign_colors(titles, rng=rng)
    for _ in range(30):
        nxt = assign_colors(titles, previous=prev, rng=rng)
        assert all(nxt[t] != prev[t] for t in titles)
        prev = nxt


def test_single_countdown_changes_color_each_round():
    prev = assign_colors(["Vakantie"])
    for _ in range(20):
        nxt = assign_colors(["Vakantie"], previous=prev)
        assert nxt["Vakantie"] != prev["Vakantie"]
        prev = nxt
