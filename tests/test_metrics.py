"""Acceptance and reconciliation tests for the figures in dashboard/metrics.py.

Each figure is checked twice: against the numbers spec.md promises (the
acceptance criteria), and against an independent SQL answer written a
different way (the reconciliation), so a slip in either query shows up.
"""

import math

import pandas as pd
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


# --- Issue #12: team cover rates -------------------------------------------

def independent_team_covers(engine, team: str, season: int | None = None) -> tuple[int, int]:
    """(covers, games) for one team, read straight off the game table.

    Instead of splitting each game into a home row and an away row, this
    counts the games the team played in and, within them, the ones where its
    side beat the line. Pushes are left out.
    """
    where = "WHERE :t IN (home_team, away_team) AND result <> spread_line"
    params = {"t": team}
    if season is not None:
        where += " AND season = :s"
        params["s"] = season
    covers = scalar(
        engine,
        "SELECT count(*) FROM game " + where + " AND ("
        " (home_team = :t AND result > spread_line)"
        " OR (away_team = :t AND result < spread_line))",
        params,
    )
    games = scalar(engine, "SELECT count(*) FROM game " + where, params)
    return covers, games


@pytest.fixture(scope="module")
def teams(engine):
    return metrics.team_cover_rate(engine)


@pytest.fixture(scope="module")
def teams_by_season(engine):
    return metrics.team_cover_rate_by_season(engine)


def test_ac11_best_worst_teams_reconcile(engine, teams):
    """AC-11: top five DET 60.7% (61), JAX 60.0% (60), LA 60.0% (65),
    PIT 59.0% (61), CHI 58.9% (56); bottom five TEN 35.1% (57), ATL 38.3% (60),
    NYJ 39.7% (58), NO 43.1% (58), CAR 44.8% (58); each equals the
    independent SQL answer."""
    top = {"DET": (0.607, 61), "JAX": (0.600, 60), "LA": (0.600, 65),
           "PIT": (0.590, 61), "CHI": (0.589, 56)}
    bottom = {"TEN": (0.351, 57), "ATL": (0.383, 60), "NYJ": (0.397, 58),
              "NO": (0.431, 58), "CAR": (0.448, 58)}
    # Rank order as the screen shows it, highest first; JAX before LA on the tie.
    assert len(teams) == 32
    assert list(teams["team"].head(5)) == ["DET", "JAX", "LA", "PIT", "CHI"]
    assert list(teams["team"].tail(5)) == ["CAR", "NO", "NYJ", "ATL", "TEN"]
    by_team = teams.set_index("team")
    for team, (rate, games) in {**top, **bottom}.items():
        row = by_team.loc[team]
        assert row["games"] == games
        assert round(row["cover_rate"], 3) == rate
        covers, n = independent_team_covers(engine, team)
        assert (row["covers"], row["games"]) == (covers, n)
        assert row["cover_rate"] == pytest.approx(covers / n)


def test_team_covers_add_up_to_games(engine, teams):
    """Every game that is not a push has exactly one side that covers, so the
    32 teams' covers add up to the number of such games, and their games
    add up to twice it."""
    games = scalar(engine, "SELECT count(*) FROM game WHERE result <> spread_line")
    assert teams["covers"].sum() == games
    assert teams["games"].sum() == 2 * games


def test_ac13_det_by_season_reconciles(engine, teams_by_season):
    """AC-13: DET 70.0% (20) in 2023, 70.6% (17) in 2024, 47.1% (17) in 2025,
    42.9% (7) in 2026 (through week 9); each equals the independent SQL
    answer."""
    expected = {2023: (0.700, 20), 2024: (0.706, 17), 2025: (0.471, 17), 2026: (0.429, 7)}
    det = teams_by_season[teams_by_season["team"] == "DET"].set_index("season")
    assert list(det.index) == SEASONS
    for season, (rate, games) in expected.items():
        row = det.loc[season]
        assert row["games"] == games
        assert round(row["cover_rate"], 3) == rate
        covers, n = independent_team_covers(engine, "DET", season)
        assert (row["covers"], row["games"]) == (covers, n)
    assert det.loc[2026, "label"] == "2026 (through week 9)"


def test_team_seasons_pool_to_all_seasons(teams, teams_by_season):
    """Each team's seasons add up to its all-seasons covers and games, and
    there are 128 team-seasons (32 teams x 4 seasons)."""
    assert len(teams_by_season) == 128
    pooled = teams_by_season.groupby("team")[["covers", "games"]].sum()
    merged = teams.set_index("team")[["covers", "games"]]
    pd.testing.assert_frame_equal(pooled.sort_index(), merged.sort_index(), check_dtype=False)


def test_every_team_season_reconciles(engine, teams, teams_by_season):
    """All 32 teams and all 128 team-seasons match an independent SQL count
    that joins each team to the games it played in, rather than splitting
    each game into a home row and an away row."""
    independent = metrics.read_sql(
        engine,
        """
        SELECT t.team, g.season,
               count(*) FILTER (WHERE (g.home_team = t.team AND g.result > g.spread_line)
                                   OR (g.away_team = t.team AND g.result < g.spread_line)) AS covers,
               count(*) AS games
        FROM (SELECT DISTINCT home_team AS team FROM game) t
        JOIN game g ON t.team IN (g.home_team, g.away_team)
        WHERE g.result <> g.spread_line
        GROUP BY t.team, g.season
        """,
    ).set_index(["team", "season"]).sort_index()
    assert len(independent) == 128
    by_season = teams_by_season.set_index(["team", "season"])[["covers", "games"]].sort_index()
    pd.testing.assert_frame_equal(by_season, independent, check_dtype=False)
    overall = teams.set_index("team")[["covers", "games"]].sort_index()
    pd.testing.assert_frame_equal(
        overall, independent.groupby("team").sum().sort_index(), check_dtype=False
    )
