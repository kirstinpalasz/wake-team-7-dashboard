"""Acceptance and reconciliation tests for the figures in dashboard/metrics.py.

Each figure is checked twice: against the numbers spec.md promises (the
acceptance criteria), and against an independent SQL answer written a
different way (the reconciliation), so a slip in either query shows up.
"""

import math

import pytest

from dashboard import metrics
from tests.conftest import scalar

SEASONS = [2023, 2024, 2025, 2026]


# --- Issue #9: favorite cover rate by season, with luck range -------------

@pytest.fixture(scope="module")
def fav(engine):
    return metrics.favorite_cover_rate(engine).set_index("season")


def independent_favorite_covers(engine, season: int) -> tuple[int, int]:
    """(covers, games) for one season, written without the metric's CASE logic.

    The favorite covers when the margin, seen from the favorite's side, beats
    the spread: sign(spread_line) * (result - spread_line) > 0. A push is
    a margin of exactly zero and is left out.
    """
    covers = scalar(
        engine,
        "SELECT count(*) FROM game WHERE season = :s"
        " AND sign(spread_line) * (result - spread_line) > 0",
        {"s": season},
    )
    games = scalar(
        engine,
        "SELECT count(*) FROM game WHERE season = :s AND result <> spread_line",
        {"s": season},
    )
    return covers, games


def test_ac1_favorite_cover_rate_reconciles(engine, fav):
    """AC-1: 52.0% (271), 52.7% (281), 48.6% (284), 51.5% (130), and each
    season's figure equals the independent SQL answer."""
    expected = {2023: (0.520, 271), 2024: (0.527, 281), 2025: (0.486, 284), 2026: (0.515, 130)}
    assert list(fav.index) == SEASONS
    for season, (rate, games) in expected.items():
        row = fav.loc[season]
        assert row["games"] == games
        assert round(row["cover_rate"], 3) == rate
        covers, n = independent_favorite_covers(engine, season)
        assert (row["covers"], row["games"]) == (covers, n)
        assert row["cover_rate"] == pytest.approx(covers / n)
    assert fav.loc[2026, "label"] == "2026 (through week 9)"


def test_ac3_cover_rate_excludes_pushes(engine, fav):
    """AC-3: 2023 rests on 271 games, the season's 285 less its 14 pushes."""
    total = scalar(engine, "SELECT count(*) FROM game WHERE season = 2023")
    pushes = scalar(
        engine, "SELECT count(*) FROM game WHERE season = 2023 AND result = spread_line"
    )
    assert (total, pushes) == (285, 14)
    assert fav.loc[2023, "games"] == total - pushes == 271


def test_ac5_luck_range_width(fav):
    """AC-5: 50% +/- 1.96 x sqrt(0.25 / n); +/-6.0 points for 2023, +/-8.6 for
    2026, and 2026's band is wider than every full season's."""
    for season, row in fav.iterrows():
        half = 1.96 * math.sqrt(0.25 / row["games"])
        assert row["luck_low"] == pytest.approx(0.5 - half)
        assert row["luck_high"] == pytest.approx(0.5 + half)
    width = (fav["luck_high"] - fav["luck_low"]) / 2
    assert round(width[2023] * 100, 1) == 6.0
    assert round(width[2026] * 100, 1) == 8.6
    assert all(width[2026] > width[s] for s in (2023, 2024, 2025))


def test_ac6_seasons_inside_luck_range(fav):
    """AC-6: every season's favorite cover rate lies inside its luck range."""
    inside = (fav["cover_rate"] >= fav["luck_low"]) & (fav["cover_rate"] <= fav["luck_high"])
    assert inside.all(), fav.loc[~inside, ["cover_rate", "luck_low", "luck_high"]]
