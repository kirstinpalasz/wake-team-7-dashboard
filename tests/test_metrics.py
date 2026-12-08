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
    assert fav.loc[2026, "label"] == "2026 (wk 1–9)"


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


# --- Issue #10: weeks 1-9 cover rate and average miss ----------------------

def test_ac4_average_miss_reconciles(engine):
    """AC-4: average miss 9.98 (2023), 9.70 (2024), 9.67 (2025), 9.49 (2026,
    through week 9), and each equals an independent SQL answer that adds up
    the misses without abs() and divides by the game count."""
    expected = {2023: 9.98, 2024: 9.70, 2025: 9.67, 2026: 9.49}
    df = metrics.average_miss(engine).set_index("season")
    assert list(df.index) == SEASONS
    for season, miss in expected.items():
        assert round(df.loc[season, "average_miss"], 2) == miss
        total = scalar(
            engine,
            "SELECT sum(greatest(result - spread_line, spread_line - result))"
            " FROM game WHERE season = :s AND result IS NOT NULL",
            {"s": season},
        )
        games = scalar(
            engine, "SELECT count(result) FROM game WHERE season = :s", {"s": season}
        )
        assert df.loc[season, "games"] == games
        assert df.loc[season, "average_miss"] == pytest.approx(float(total) / games)
    assert df.loc[2026, "label"] == "2026 (wk 1–9)"


def test_ac22_weeks_1_9_rate_reconciles(engine):
    """AC-22: weeks 1-9 favorite cover rate 53.9% (128), 53.7% (136),
    54.8% (135), 51.5% (130); each equals the independent SQL answer, and
    the regular-season-only figure is the same (game type does not change it)."""
    early = metrics.weeks_1_9_cover_rate(engine).set_index("season")
    expected = {2023: (0.539, 128), 2024: (0.537, 136), 2025: (0.548, 135), 2026: (0.515, 130)}
    assert list(early.index) == SEASONS
    for season, (rate, games) in expected.items():
        row = early.loc[season]
        assert row["games"] == games
        assert round(row["cover_rate"], 3) == rate
        covers = scalar(
            engine,
            "SELECT count(*) FROM game WHERE season = :s AND week BETWEEN 1 AND 9"
            " AND sign(spread_line) * (result - spread_line) > 0",
            {"s": season},
        )
        n = scalar(
            engine,
            "SELECT count(*) FROM game WHERE season = :s AND week BETWEEN 1 AND 9"
            " AND result <> spread_line",
            {"s": season},
        )
        assert (row["covers"], row["games"]) == (covers, n)
    assert early.loc[2026, "label"] == "2026 (wk 1–9)"
    reg_only = metrics.weeks_1_9_cover_rate(engine, ("REG",)).set_index("season")
    pd.testing.assert_frame_equal(reg_only, early)


def test_ac23_weeks_1_9_inside_luck_range(engine):
    """AC-23: every season's weeks 1-9 rate lies inside its luck range,
    50% +/- 1.96 x sqrt(0.25 / n), which runs from +/-8.4 to +/-8.7 points."""
    early = metrics.weeks_1_9_cover_rate(engine).set_index("season")
    for season, row in early.iterrows():
        half = 1.96 * math.sqrt(0.25 / row["games"])
        assert row["luck_low"] == pytest.approx(0.5 - half)
        assert row["luck_high"] == pytest.approx(0.5 + half)
        assert 8.4 <= round(half * 100, 1) <= 8.7, season
        assert row["luck_low"] <= row["cover_rate"] <= row["luck_high"], season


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
    42.9% (7) in 2026 (wk 1–9); each equals the independent SQL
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
    assert det.loc[2026, "label"] == "2026 (wk 1–9)"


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


# --- Issue #11: situation cover rates --------------------------------------

SITUATIONS = [
    "Home team",
    "Team on shorter rest",
    "Underdog in division games",
    "Underdog in non-division games",
    "Home team indoors",
    "Home team outdoors",
]

# Independent answers: each situation written as its own query, with the
# singled-out side's margin over the spread computed directly.
#   home side margin  =  result - spread_line
#   away side margin  =  spread_line - result
#   underdog margin   = -sign(spread_line) * (result - spread_line)
INDEPENDENT = {
    "Home team": ("result - spread_line", "location = 'Home'"),
    "Team on shorter rest": (
        "CASE WHEN home_rest < away_rest THEN result - spread_line"
        " ELSE spread_line - result END",
        "home_rest <> away_rest",
    ),
    "Underdog in division games": ("-sign(spread_line) * (result - spread_line)", "div_game = 1"),
    "Underdog in non-division games": ("-sign(spread_line) * (result - spread_line)", "div_game = 0"),
    "Home team indoors": ("result - spread_line", "location = 'Home' AND roof IN ('dome', 'closed')"),
    "Home team outdoors": ("result - spread_line", "location = 'Home' AND roof IN ('outdoors', 'open')"),
}


@pytest.fixture(scope="module")
def sit(engine):
    return metrics.situation_cover_rate(engine)


def overall(sit):
    return sit[sit["season"].isna()].set_index("situation")


def test_ac7_situation_rates_reconcile(engine, sit):
    """AC-7: all seasons combined, each situation's rate and games, and each
    equals an independent SQL answer, overall and season by season."""
    expected = {
        "Home team": (0.497, 939),
        "Team on shorter rest": (0.474, 365),
        "Underdog in division games": (0.521, 330),
        "Underdog in non-division games": (0.472, 636),
        "Home team indoors": (0.472, 303),
        "Home team outdoors": (0.509, 636),
    }
    all_seasons = overall(sit)
    assert list(all_seasons.index) == SITUATIONS
    for name, (rate, games) in expected.items():
        row = all_seasons.loc[name]
        assert (round(row["cover_rate"], 3), row["games"]) == (rate, games)
    for _, row in sit.iterrows():
        margin, where = INDEPENDENT[row["situation"]]
        season_clause = "" if pd.isna(row["season"]) else f" AND season = {int(row['season'])}"
        covers = scalar(engine, f"SELECT count(*) FROM game WHERE {where}{season_clause} AND ({margin}) > 0")
        games = scalar(engine, f"SELECT count(*) FROM game WHERE {where}{season_clause} AND ({margin}) <> 0")
        assert (row["covers"], row["games"]) == (covers, games), row["situation"]


def test_ac9_no_situation_same_lean(sit):
    """AC-9: no situation covers on the same side of 50% in all of 2023-2025;
    the team on shorter rest reads 48.0%, 56.0%, 45.5%."""
    full = sit[sit["season"].isin([2023, 2024, 2025])]
    for name, rows in full.groupby("situation"):
        sides = set((rows["cover_rate"] > 0.5).tolist())
        assert len(rows) == 3 and len(sides) == 2, name
    rest = full[full["situation"] == "Team on shorter rest"].sort_values("season")
    assert [round(r, 3) for r in rest["cover_rate"]] == [0.480, 0.560, 0.455]


def test_ac10_furthest_situations_tied(sit):
    """AC-10: no situation lies outside its luck range, and the two furthest
    from 50% are tied: non-division underdog (47.17%, 636, +/-3.9) and home
    team indoors (47.19%, 303, +/-5.6)."""
    all_seasons = overall(sit)
    inside = (all_seasons["cover_rate"] >= all_seasons["luck_low"]) & (
        all_seasons["cover_rate"] <= all_seasons["luck_high"]
    )
    assert inside.all()
    furthest = metrics.furthest_from_even(sit[sit["season"].isna()])
    assert list(furthest["situation"]) == ["Underdog in non-division games", "Home team indoors"]
    f = furthest.set_index("situation")
    for name, rate, games, luck in [
        ("Underdog in non-division games", 0.4717, 636, 3.9),
        ("Home team indoors", 0.4719, 303, 5.6),
    ]:
        assert (round(f.loc[name, "cover_rate"], 4), f.loc[name, "games"]) == (rate, games)
        assert round((f.loc[name, "luck_high"] - 0.5) * 100, 1) == luck


# --- Issue #13: team carry-over and top-eight hold rate --------------------

PAIRS = [(2023, 2024), (2024, 2025), (2025, 2026)]

# Each team's cover rate per season, written independently of the metric:
# one side's margin over the spread is positive when it covered.
TEAM_RATES_SQL = """
    WITH sides AS (
        SELECT season, home_team AS team, result - spread_line AS margin FROM game
        UNION ALL
        SELECT season, away_team, spread_line - result FROM game
    ), rates AS (
        SELECT season, team, avg((margin > 0)::int::float) AS rate
        FROM sides WHERE margin <> 0 GROUP BY season, team
    )
"""


def test_ac15_cover_carryover_reconciles(engine):
    """AC-15: carry-over of team cover rate reads 0.10, -0.08, -0.01, equals
    PostgreSQL's own corr() over the same pairs, and 2025-26 is marked small."""
    df = metrics.team_cover_carry_over(engine)
    assert [(r.from_season, r.to_season) for r in df.itertuples()] == PAIRS
    assert [round(c, 2) for c in df["correlation"]] == [0.10, -0.08, -0.01]
    assert list(df["teams"]) == [32, 32, 32]
    assert list(df["small_sample"]) == [False, False, True]
    assert df.iloc[2]["pair_label"] == "2025 to 2026 (wk 1–9)"
    for row in df.itertuples():
        expected = scalar(
            engine,
            TEAM_RATES_SQL
            + "SELECT corr(a.rate, b.rate) FROM rates a JOIN rates b"
            " ON a.team = b.team AND a.season = :f AND b.season = :t",
            {"f": row.from_season, "t": row.to_season},
        )
        assert row.correlation == pytest.approx(expected)


def test_ac16_top_eight_hold_reconciles(engine):
    """AC-16: of each season's eight best covering teams (ties at eighth
    included), 5, 3 and 4 were above 50% the next season, and each count
    equals an independent SQL answer."""
    df = metrics.top_eight_hold(engine)
    assert [(r.from_season, r.to_season) for r in df.itertuples()] == PAIRS
    assert [(r.held, r.top_teams) for r in df.itertuples()] == [(5, 8), (3, 8), (4, 8)]
    for row in df.itertuples():
        top, held = (
            scalar(
                engine,
                TEAM_RATES_SQL
                + ", ranked AS (SELECT team, rank() OVER (ORDER BY rate DESC) AS rk"
                " FROM rates WHERE season = :f)"
                " SELECT " + what + " FROM ranked a LEFT JOIN rates b"
                " ON b.team = a.team AND b.season = :t WHERE a.rk <= 8",
                {"f": row.from_season, "t": row.to_season},
            )
            for what in ("count(*)", "count(*) FILTER (WHERE b.rate > 0.5)")
        )
        assert (row.top_teams, row.held) == (top, held)


# --- Issue #22: Seasons filter on the all-season figures -------------------

def test_ac8_2023_home_rate_reconciles(engine):
    """AC-8 reconciled: the all-seasons home rate, limited to 2023, equals an
    independent count of 2023 home covers (pushes out) and reads 49.8%."""
    sit = metrics.situation_cover_rate(engine, seasons=(2023,))
    home = sit[(sit["situation"] == "Home team") & sit["season"].isna()].iloc[0]
    covers = scalar(engine, "SELECT count(*) FROM game WHERE season = 2023"
                    " AND location = 'Home' AND result > spread_line")
    games = scalar(engine, "SELECT count(*) FROM game WHERE season = 2023"
                   " AND location = 'Home' AND result <> spread_line")
    assert (home["covers"], home["games"]) == (covers, games)
    assert round(home["cover_rate"], 3) == 0.498
    assert set(sit["season"].dropna()) == {2023}


def test_team_cover_rate_seasons_reconciles(engine):
    """Team cover rates limited to 2026 equal the 2026 rows of the
    season-by-season figure, which is reconciled on its own (#12)."""
    pooled = metrics.team_cover_rate(engine, seasons=(2026,)).set_index("team")
    by_season = metrics.team_cover_rate_by_season(engine)
    only = by_season[by_season["season"] == 2026].set_index("team")
    assert len(pooled) == 32
    for team, row in only.iterrows():
        assert (pooled.loc[team, "covers"], pooled.loc[team, "games"]) == (row["covers"], row["games"]), team


# --- Issue #14: on-field measures and their link to covering ---------------

# Each team-season's three on-field measures, written independently of the
# metric, joined to its cover rate (TEAM_RATES_SQL above). Each measure takes
# a different road from the spec's wording:
# - net EPA: every real play credits its epa to the offense and charges it to
#   the defense, then the two averages are taken side by side;
# - turnover margin: every turnover is +1 for the defense and -1 for the
#   offense, summed, over the games the team appears in on the game table;
# - close-game win rate: a side's win share is (1 + sign of its margin) / 2,
#   so a tie scores half without a CASE.
ON_FIELD_SQL = TEAM_RATES_SQL + """
    , real_plays AS (
        SELECT g.season, p.posteam, p.defteam, p.epa
        FROM play p JOIN game g ON g.game_id = p.game_id
        WHERE p.play_type IN ('pass', 'run') AND p.epa IS NOT NULL
    ), epa AS (
        SELECT o.season, o.team, o.off_epa - d.def_epa AS net_epa
        FROM (SELECT season, posteam AS team, avg(epa) AS off_epa
              FROM real_plays GROUP BY season, posteam) o
        JOIN (SELECT season, defteam AS team, avg(epa) AS def_epa
              FROM real_plays GROUP BY season, defteam) d
          ON d.season = o.season AND d.team = o.team
    ), turnovers AS (
        SELECT g.season, p.defteam AS team,
               coalesce(p.interception, 0) + coalesce(p.fumble_lost, 0) AS swing
        FROM play p JOIN game g ON g.game_id = p.game_id
        UNION ALL
        SELECT g.season, p.posteam,
               -(coalesce(p.interception, 0) + coalesce(p.fumble_lost, 0))
        FROM play p JOIN game g ON g.game_id = p.game_id
    ), appearances AS (
        SELECT season, home_team AS team, result AS margin FROM game
        UNION ALL
        SELECT season, away_team, -result FROM game
    ), margin AS (
        SELECT t.season, t.team, t.net::float / a.games AS turnover_margin
        FROM (SELECT season, team, sum(swing) AS net FROM turnovers
              WHERE team IS NOT NULL GROUP BY season, team) t
        JOIN (SELECT season, team, count(*) AS games FROM appearances
              GROUP BY season, team) a
          ON a.season = t.season AND a.team = t.team
    ), close_games AS (
        SELECT season, team, avg((1 + sign(margin)) / 2.0) AS close_win_rate
        FROM appearances WHERE abs(margin) <= 8 GROUP BY season, team
    ), team_seasons AS (
        SELECT r.season, r.team, r.rate, e.net_epa, m.turnover_margin,
               c.close_win_rate
        FROM rates r
        JOIN epa e ON e.season = r.season AND e.team = r.team
        JOIN margin m ON m.season = r.season AND m.team = r.team
        JOIN close_games c ON c.season = r.season AND c.team = r.team
    )
"""


def independent_link(engine, column: str) -> tuple[float, int]:
    """(correlation, team-seasons) between cover rate and one measure,
    computed by PostgreSQL's own corr() over ON_FIELD_SQL."""
    corr = scalar(engine, ON_FIELD_SQL + f"SELECT corr(rate, {column}) FROM team_seasons")
    n = scalar(engine, ON_FIELD_SQL + "SELECT count(*) FROM team_seasons")
    return float(corr), n


def test_ac17_epa_link_reconciles(engine):
    """AC-17: the link between team cover rate and net EPA per play reads
    0.52 over 128 team-seasons, and equals PostgreSQL's corr() over an
    independent calculation of both."""
    on_field = metrics.team_on_field_by_season(engine)
    assert len(on_field) == 128
    links = metrics.cover_rate_links(engine, by_season=on_field).set_index("measure")
    assert list(links.index) == [m for m, _ in metrics.ON_FIELD_MEASURES]
    row = links.loc["net_epa_per_play"]
    expected, n = independent_link(engine, "net_epa")
    assert row["team_seasons"] == n == 128
    assert row["correlation"] == pytest.approx(expected)
    assert round(row["correlation"], 2) == 0.52


def test_ac18_turnover_close_game_links_reconcile(engine):
    """AC-18: the link between team cover rate and turnover margin per game
    reads 0.45, and with close-game win rate 0.49, over 128 team-seasons,
    each equal to PostgreSQL's corr() over an independent calculation."""
    links = metrics.cover_rate_links(engine).set_index("measure")
    for measure, column, target in [
        ("turnover_margin_per_game", "turnover_margin", 0.45),
        ("close_game_win_rate", "close_win_rate", 0.49),
    ]:
        row = links.loc[measure]
        expected, n = independent_link(engine, column)
        assert row["team_seasons"] == n == 128, measure
        assert row["correlation"] == pytest.approx(expected), measure
        assert round(row["correlation"], 2) == target, measure


# --- Issue #15: carry-over of the on-field measures ------------------------


def test_ac19_onfield_carryover_reconciles(engine):
    """AC-19: year-to-year carry-over reads, for 2023 to 2024, 2024 to 2025
    and 2025 to 2026: net EPA per play 0.32, 0.35, 0.34; turnover margin per
    game 0.13, 0.30, -0.16; close-game win rate 0.39, -0.07, 0.07. Each one
    equals PostgreSQL's own corr() over the independent team-season measures
    in ON_FIELD_SQL, and the 2025-26 pair is marked as a small sample."""
    df = metrics.on_field_carry_over(engine)
    assert list(dict.fromkeys(df["measure"])) == [m for m, _ in metrics.ON_FIELD_MEASURES]
    for measure, column, targets in [
        ("net_epa_per_play", "net_epa", [0.32, 0.35, 0.34]),
        ("turnover_margin_per_game", "turnover_margin", [0.13, 0.30, -0.16]),
        ("close_game_win_rate", "close_win_rate", [0.39, -0.07, 0.07]),
    ]:
        rows = df[df["measure"] == measure]
        assert [(r.from_season, r.to_season) for r in rows.itertuples()] == PAIRS, measure
        assert [round(c, 2) for c in rows["correlation"]] == targets, measure
        assert list(rows["teams"]) == [32, 32, 32], measure
        assert list(rows["small_sample"]) == [False, False, True], measure
        for row in rows.itertuples():
            expected = scalar(
                engine,
                ON_FIELD_SQL
                + f"SELECT corr(a.{column}, b.{column}) FROM team_seasons a"
                " JOIN team_seasons b ON a.team = b.team"
                " AND a.season = :f AND b.season = :t",
                {"f": row.from_season, "t": row.to_season},
            )
            assert row.correlation == pytest.approx(expected), (measure, row.pair_label)
            teams = scalar(
                engine,
                ON_FIELD_SQL
                + f"SELECT count(*) FROM team_seasons a"
                " JOIN team_seasons b ON a.team = b.team"
                " AND a.season = :f AND b.season = :t"
                f" WHERE a.{column} IS NOT NULL AND b.{column} IS NOT NULL",
                {"f": row.from_season, "t": row.to_season},
            )
            assert row.teams == teams, (measure, row.pair_label)
        assert rows.iloc[2]["pair_label"] == "2025 to 2026 (wk 1–9)", measure


# --- Issue #21: Game type filter on all four screens -----------------------

REGULAR_ONLY = "Regular season only"


def independent_regular_season_covers(engine, season: int) -> tuple[int, int]:
    """(covers, games) for one season's regular-season games only, read
    straight off the game table with the sign rule (pushes left out)."""
    where = "WHERE season = :s AND game_type = 'REG' AND result <> spread_line"
    covers = scalar(
        engine,
        "SELECT count(*) FROM game " + where
        + " AND sign(spread_line) * (result - spread_line) > 0",
        {"s": season},
    )
    games = scalar(engine, "SELECT count(*) FROM game " + where, {"s": season})
    return covers, games


def test_ac2_regular_season_cover_rates(engine):
    """AC-2: given Regular season only, the favorite cover rate reads 53.1%
    for 2023 (258 games), 53.4% for 2024 (268), 48.3% for 2025 (271) and
    51.5% for 2026 (wk 1–9) (130); each equals the independent SQL
    answer."""
    fav = metrics.favorite_cover_rate(
        engine, metrics.game_types_for(REGULAR_ONLY)
    ).set_index("season")
    expected = {2023: (0.531, 258), 2024: (0.534, 268), 2025: (0.483, 271), 2026: (0.515, 130)}
    assert list(fav.index) == SEASONS
    for season, (rate, games) in expected.items():
        row = fav.loc[season]
        assert row["games"] == games
        assert round(row["cover_rate"], 3) == rate
        covers, n = independent_regular_season_covers(engine, season)
        assert (row["covers"], row["games"]) == (covers, n)
        assert row["cover_rate"] == pytest.approx(covers / n)


def test_ac12_regular_season_top_team(engine):
    """AC-12: given Regular season only and all seasons, the team that
    covered most often is PIT at 62.1% (58 games); the independent SQL,
    which counts each team's games straight off the game table, agrees."""
    teams = metrics.team_cover_rate(
        engine, game_types=metrics.game_types_for(REGULAR_ONLY)
    )
    assert len(teams) == 32
    top = teams.sort_values("cover_rate", ascending=False).iloc[0]
    assert top["team"] == "PIT"
    assert top["games"] == 58
    assert round(top["cover_rate"], 3) == 0.621

    independent_top = scalar(
        engine,
        "SELECT t.team FROM (SELECT DISTINCT home_team AS team FROM game) t"
        " JOIN game g ON t.team IN (g.home_team, g.away_team)"
        " WHERE g.game_type = 'REG' AND g.result <> g.spread_line"
        " GROUP BY t.team"
        " ORDER BY avg(CASE WHEN (g.home_team = t.team AND g.result > g.spread_line)"
        "   OR (g.away_team = t.team AND g.result < g.spread_line) THEN 1.0 ELSE 0 END) DESC"
        " LIMIT 1",
    )
    assert independent_top == "PIT"
    games = scalar(
        engine,
        "SELECT count(*) FROM game WHERE 'PIT' IN (home_team, away_team)"
        " AND game_type = 'REG' AND result <> spread_line",
    )
    covers = scalar(
        engine,
        "SELECT count(*) FROM game WHERE game_type = 'REG' AND result <> spread_line"
        " AND ((home_team = 'PIT' AND result > spread_line)"
        "   OR (away_team = 'PIT' AND result < spread_line))",
    )
    assert (top["covers"], top["games"]) == (covers, games)


# --- Weeks filter and favorite/underdog results (screen 3, question 14) ----

def test_ac24_weeks_filter_team_cover_rate_reconciles(engine):
    """AC-24: given all games, all seasons and weeks 1 to 9, DET covered most
    often (67.7%, 31 games) and NO least often (29.4%, 34); each team's
    figure equals an independent count limited to those weeks."""
    df = metrics.team_cover_rate(engine, weeks=(1, 9))
    assert df.iloc[0]["team"] == "DET" and round(df.iloc[0]["cover_rate"], 3) == 0.677
    assert df.iloc[0]["games"] == 31
    assert df.iloc[-1]["team"] == "NO" and round(df.iloc[-1]["cover_rate"], 3) == 0.294
    assert df.iloc[-1]["games"] == 34
    for _, row in df.iterrows():
        where = ("WHERE :t IN (home_team, away_team) AND result <> spread_line"
                 " AND week BETWEEN 1 AND 9")
        covers = scalar(engine, "SELECT count(*) FROM game " + where + " AND ("
                        " (home_team = :t AND result > spread_line)"
                        " OR (away_team = :t AND result < spread_line))", {"t": row["team"]})
        games = scalar(engine, "SELECT count(*) FROM game " + where, {"t": row["team"]})
        assert (row["covers"], row["games"]) == (covers, games), row["team"]


def test_weeks_default_keeps_every_week(engine, teams):
    """The Weeks filter's default (weeks 1 to 22) changes nothing: AC-11 holds."""
    pd.testing.assert_frame_equal(metrics.team_cover_rate(engine, weeks=metrics.ALL_WEEKS), teams)


def independent_roles(engine) -> pd.DataFrame:
    """Favorite and underdog results per team, worked out in Python from the
    raw games rather than in SQL: the favorite is the side the spread
    favors; a moneyline win pays the American odds on $100, a loss costs
    $100 and a tie returns the stake."""
    games = metrics.read_sql(engine, """
        SELECT home_team, away_team, spread_line, result, home_moneyline, away_moneyline
        FROM game WHERE result IS NOT NULL""")
    rows = []
    for g in games.itertuples():
        for team, fav, margin, odds in [
            (g.home_team, g.spread_line > 0, g.result, g.home_moneyline),
            (g.away_team, g.spread_line < 0, -g.result, g.away_moneyline),
        ]:
            spread_margin = margin - (g.spread_line if team == g.home_team else -g.spread_line)
            covered = None if spread_margin == 0 else int(spread_margin > 0)
            if margin == 0:
                profit = 0.0
            elif margin < 0:
                profit = -100.0
            else:
                profit = float(odds) if odds > 0 else 10000.0 / abs(odds)
            rows.append({"team": team, "role": "Favorite" if fav else "Underdog",
                         "covered": covered, "profit": profit})
    raw = pd.DataFrame(rows)
    out = raw.groupby(["team", "role"]).agg(
        covers=("covered", "sum"), ats_games=("covered", "count"),
        bets=("profit", "size"), profit=("profit", "sum"),
    ).reset_index()
    return out


@pytest.fixture(scope="module")
def roles(engine):
    return metrics.team_role_results(engine)


def test_team_roles_reconcile(engine, roles):
    """Every team's favorite and underdog results (spread and moneyline)
    equal the independent answer worked out in Python."""
    ind = independent_roles(engine).set_index(["team", "role"])
    got = roles.set_index(["team", "role"])
    assert len(got) == 64 and set(got.index) == set(ind.index)
    for key, row in got.iterrows():
        exp = ind.loc[key]
        assert (row["covers"], row["ats_games"], row["bets"]) == (
            exp["covers"], exp["ats_games"], exp["bets"]), key
        assert row["profit"] == pytest.approx(exp["profit"], abs=0.01), key
        assert row["cover_rate"] == pytest.approx(row["covers"] / row["ats_games"])
        assert row["profit_per_100"] == pytest.approx(row["profit"] / row["bets"])


def test_ac25_league_favorites_and_underdogs(roles):
    """AC-25: given all games and all seasons, favorites covered 51.1% and
    underdogs 48.9% (966 games each, pushes left out); $100 on every
    favorite's moneyline lost $0.38 per bet and on every underdog's lost
    $10.37 (991 bets each)."""
    total = roles.groupby("role")[["covers", "ats_games", "bets", "profit"]].sum()
    for role, cover, profit in [("Favorite", 0.511, -0.38), ("Underdog", 0.489, -10.37)]:
        r = total.loc[role]
        assert r["ats_games"] == 966 and r["bets"] == 991
        assert round(r["covers"] / r["ats_games"], 3) == cover
        assert round(r["profit"] / r["bets"], 2) == profit


def test_ac26_team_role_values(roles):
    """AC-26: given all games and all seasons, CHI covered 65.0% as the
    favorite (20 games); GB 59.3% as the underdog (27); $100 on PIT's
    moneyline as the underdog won $34.48 per bet (33 bets), and on TEN's as
    the favorite lost $68.11 (10 bets)."""
    r = roles.set_index(["team", "role"])
    assert round(r.loc[("CHI", "Favorite"), "cover_rate"], 3) == 0.650
    assert r.loc[("CHI", "Favorite"), "ats_games"] == 20
    assert round(r.loc[("GB", "Underdog"), "cover_rate"], 3) == 0.593
    assert r.loc[("GB", "Underdog"), "ats_games"] == 27
    assert round(r.loc[("PIT", "Underdog"), "profit_per_100"], 2) == 34.48
    assert r.loc[("PIT", "Underdog"), "bets"] == 33
    assert round(r.loc[("TEN", "Favorite"), "profit_per_100"], 2) == -68.11
    assert r.loc[("TEN", "Favorite"), "bets"] == 10


def test_team_roles_follow_filters(engine):
    """Game type, Seasons and Weeks narrow the role results the same way
    they narrow team cover rate: one side's ATS games sum to the cover-rate
    games, and a week range past the regular season under Regular season
    only leaves nothing."""
    args = {"game_types": ("REG",), "seasons": (2024,), "weeks": (1, 9)}
    roles = metrics.team_role_results(engine, **args)
    covers = metrics.team_cover_rate(engine, **args)
    assert roles["ats_games"].sum() == covers["games"].sum()
    assert roles["covers"].sum() == covers["covers"].sum()
    assert metrics.team_role_results(engine, game_types=("REG",), weeks=(19, 22)).empty


# --- One team, game by game (screen 3, question 15) -------------------------

def test_ac27_team_games_det(engine):
    """AC-27: given all games, all seasons and all weeks, DET played 63 games:
    covered 37, missed 24, 2 pushes. Its first game (2023 week 1, at KC) had
    DET getting 4.0 points and covered; its latest (2026 week 9, at MIA) had
    DET giving 6.5 and covered."""
    df = metrics.team_games(engine, "DET")
    assert len(df) == 63
    assert (df["covered"] == 1).sum() == 37
    assert (df["covered"] == 0).sum() == 24
    assert df["covered"].isna().sum() == 2
    first, last = df.iloc[0], df.iloc[-1]
    assert (first["season"], first["week"], first["opponent"], first["spread"]) == (2023, 1, "KC", 4.0)
    assert first["covered"] == 1
    assert (last["season"], last["week"], last["opponent"], last["spread"]) == (2026, 9, "MIA", -6.5)
    assert last["covered"] == 1
    assert list(df["gameday"]) == sorted(df["gameday"])


def test_team_games_reconcile_with_team_cover_rate(engine, teams):
    """For every team, its game-by-game covers and non-push games add up to
    its row in team_cover_rate; the same holds under the Weeks filter."""
    by_team = teams.set_index("team")
    for team in by_team.index:
        g = metrics.team_games(engine, team)
        assert (g["covered"] == 1).sum() == by_team.loc[team, "covers"], team
        assert g["covered"].notna().sum() == by_team.loc[team, "games"], team
    early = metrics.team_cover_rate(engine, weeks=(1, 9)).set_index("team")
    g = metrics.team_games(engine, "DET", weeks=(1, 9))
    assert g["covered"].notna().sum() == early.loc["DET", "games"]
    assert g["week"].between(1, 9).all()


def test_spread_profit_reconciles(engine, roles):
    """Spread profit at the standard -110 price: a cover pays 100 x 100 / 110
    on $100, a miss costs $100, a push returns the stake. Every team's
    total, by role, equals the same sum worked out in Python from its
    covers, misses and pushes."""
    for _, row in roles.iterrows():
        misses = row["ats_games"] - row["covers"]
        expected = row["covers"] * 10000 / 110 - misses * 100
        assert row["spread_profit"] == pytest.approx(expected, abs=0.01), row["team"]
        assert row["spread_profit_per_100"] == pytest.approx(expected / row["bets"])


# --- Seasons and Weeks on every screen; the line-miss histogram -------------

REG = ("REG",)


def test_favorite_cover_rate_follows_seasons_and_weeks(engine):
    """With seasons 2024-2025 and weeks 1 to 9, each season's favorite covers
    and games equal an independent count."""
    df = metrics.favorite_cover_rate(engine, metrics.ALL_GAME_TYPES, (2024, 2025), (1, 9))
    assert list(df["season"]) == [2024, 2025]
    for _, row in df.iterrows():
        games = scalar(engine, "SELECT count(*) FROM game WHERE season = :s AND week <= 9 "
                       "AND result IS NOT NULL AND spread_line IS NOT NULL AND result <> spread_line",
                       {"s": int(row["season"])})
        covers = scalar(engine, "SELECT count(*) FROM game WHERE season = :s AND week <= 9 "
                        "AND ((spread_line > 0 AND result > spread_line) "
                        "OR (spread_line < 0 AND result < spread_line))", {"s": int(row["season"])})
        assert (row["games"], row["covers"]) == (games, covers)


def test_average_miss_follows_seasons_and_weeks(engine):
    df = metrics.average_miss(engine, metrics.ALL_GAME_TYPES, (2023,), (10, 22))
    expected = scalar(engine, "SELECT avg(abs(result - spread_line)) FROM game WHERE season = 2023 "
                      "AND week BETWEEN 10 AND 22 AND result IS NOT NULL AND spread_line IS NOT NULL")
    assert list(df["season"]) == [2023]
    assert math.isclose(df.iloc[0]["average_miss"], float(expected), abs_tol=1e-9)


def test_situation_cover_rate_follows_weeks(engine):
    """Home team, weeks 1 to 9, all seasons: covers and games equal an
    independent count."""
    df = metrics.situation_cover_rate(engine, metrics.ALL_GAME_TYPES, metrics.ALL_SEASONS, (1, 9))
    home = df[(df["situation"] == "Home team") & df["season"].isna()].iloc[0]
    games = scalar(engine, "SELECT count(*) FROM game WHERE location = 'Home' AND week <= 9 "
                   "AND result IS NOT NULL AND spread_line IS NOT NULL AND result <> spread_line")
    covers = scalar(engine, "SELECT count(*) FROM game WHERE location = 'Home' AND week <= 9 "
                    "AND result IS NOT NULL AND spread_line IS NOT NULL AND result > spread_line")
    assert (home["games"], home["covers"]) == (games, covers)


def test_on_field_follows_weeks(engine):
    """Weeks 1 to 9: DET 2023's close-game win rate and cover rate equal an
    independent answer over those weeks only."""
    df = metrics.team_on_field_by_season(engine, metrics.ALL_GAME_TYPES, (1, 9))
    det = df[(df["team"] == "DET") & (df["season"] == 2023)].iloc[0]
    margin = ("CASE WHEN home_team = 'DET' THEN result ELSE -result END")
    where = ("season = 2023 AND week <= 9 AND result IS NOT NULL "
             "AND 'DET' IN (home_team, away_team)")
    close = scalar(engine, f"SELECT avg(CASE WHEN {margin} > 0 THEN 1.0 WHEN {margin} = 0 "
                   f"THEN 0.5 ELSE 0 END) FROM game WHERE {where} AND abs(result) <= 8")
    cover = scalar(engine, f"SELECT avg(CASE WHEN home_team = 'DET' THEN (result > spread_line)::int "
                   f"ELSE (result < spread_line)::int END) FROM game WHERE {where} "
                   "AND spread_line IS NOT NULL AND result <> spread_line")
    assert math.isclose(det["close_game_win_rate"], float(close), abs_tol=1e-9)
    assert math.isclose(det["cover_rate"], float(cover), abs_tol=1e-9)


def test_line_misses_histogram_reconciles(engine):
    """The favorite's margin against the line, in 2-point bins: the games add
    up to every game with a favorite, and the 0-to-2 bin and the average
    equal independent answers."""
    df = metrics.line_misses(engine, metrics.ALL_GAME_TYPES, metrics.ALL_SEASONS, metrics.ALL_WEEKS)
    base = ("FROM game WHERE result IS NOT NULL AND spread_line IS NOT NULL AND spread_line <> 0")
    miss = "sign(spread_line) * (result - spread_line)"
    assert df["games"].sum() == scalar(engine, f"SELECT count(*) {base}")
    zero = scalar(engine, f"SELECT count(*) {base} AND {miss} >= 0 AND {miss} < 2")
    assert df.loc[df["bin_start"] == 0, "games"].iloc[0] == zero
    mean = scalar(engine, f"SELECT avg({miss}) {base}")
    assert math.isclose(df.attrs["mean"], float(mean), abs_tol=1e-9)


def test_team_records_by_season_reconcile(engine):
    """DET 2023: wins, losses, ties, and covers, misses, pushes against the
    spread, each equal to an independent count."""
    df = metrics.team_records_by_season(engine, metrics.ALL_GAME_TYPES)
    det = df[(df["team"] == "DET") & (df["season"] == 2023)].iloc[0]
    side = "CASE WHEN home_team = 'DET' THEN 1 ELSE -1 END"
    where = "season = 2023 AND result IS NOT NULL AND 'DET' IN (home_team, away_team)"
    count = lambda cond: scalar(engine, f"SELECT count(*) FROM game WHERE {where} AND {cond}")
    assert det["wins"] == count(f"{side} * result > 0")
    assert det["losses"] == count(f"{side} * result < 0")
    assert det["ties"] == count("result = 0")
    ats = "spread_line IS NOT NULL"
    assert det["covers"] == count(f"{ats} AND {side} * (result - spread_line) > 0")
    assert det["misses"] == count(f"{ats} AND {side} * (result - spread_line) < 0")
    assert det["pushes"] == count(f"{ats} AND result = spread_line")
    assert det["covers"] == 14 and det["covers"] + det["misses"] == 20  # AC-13: 70.0% of 20
