"""Acceptance tests for the screens, run with Streamlit's own test runner.

Each test opens the app the way a viewer does and reads what is on screen.
"""

from pathlib import Path

from streamlit.testing.v1 import AppTest

from dashboard import charts, metrics
from tests.conftest import scalar

ROOT = Path(__file__).resolve().parent.parent
BRIEF = ROOT / "briefs" / "stakeholder-email.md"


def open_app() -> AppTest:
    at = AppTest.from_file(str(ROOT / "streamlit_app.py"), default_timeout=30)
    at.run()
    return at


def on_screen_text(at: AppTest) -> str:
    parts = [m.value for m in at.markdown] + [t.value for t in at.title]
    return "\n".join(parts)


def test_ac21_cover_page_shows_brief():
    """AC-21: the app opens on a cover page with the database name `endzone`
    and the stakeholder brief word for word, with no filters."""
    at = open_app()
    assert not at.exception, [e.value for e in at.exception]

    shown = on_screen_text(at)
    assert "endzone" in shown

    # Word for word: every line of the brief file appears on screen unchanged.
    lines = [ln.strip() for ln in BRIEF.read_text(encoding="utf-8").splitlines() if ln.strip()]
    missing = [ln for ln in lines if ln not in shown]
    assert not missing, f"Brief lines missing from the cover page: {missing[:3]}"

    # No filters: nothing for the viewer to choose.
    assert len(at.sidebar.selectbox) == 0
    assert len(at.sidebar.multiselect) == 0
    assert len(at.sidebar.slider) == 0
    assert len(at.selectbox) == 0


# --- Issue #18: screen 2, Where does the market get it wrong? --------------

import base64
import json
import re

import numpy as np

import pytest

SCREEN2 = ROOT / "screens" / "situations.py"


@pytest.fixture(scope="module")
def screen2(engine):
    """Screen 2 as a viewer sees it at the defaults (all games, all seasons)."""
    at = AppTest.from_file(str(SCREEN2), default_timeout=60)
    at.run()
    assert not at.exception, [e.value for e in at.exception]
    return at


def chart_spec(at: AppTest) -> dict:
    """Screen 2's situations chart. (Since the funnel was added, the page
    draws a second chart; this picks the situations one by its key.)"""
    charts = [c for c in at.get("plotly_chart") if c.key == "situation_dots"]
    assert len(charts) == 1, "screen 2 draws one situations chart"
    return json.loads(charts[0].proto.spec)


def values(arr) -> list[float]:
    """A chart's numbers, whether plotly wrote them as a list or packed them."""
    if isinstance(arr, dict):
        return np.frombuffer(base64.b64decode(arr["bdata"]), dtype=arr["dtype"]).tolist()
    return list(arr)


def chart_rates(at: AppTest) -> dict[str, float]:
    """situation label -> the dot's rate, read from the drawn chart."""
    dots = [t for t in chart_spec(at)["data"] if t["type"] == "scatter"][0]
    return dict(zip(dots["y"], values(dots["x"])))


def test_ac7_screen2_situation_rates(screen2):
    """AC-7, as screen 2 shows it since Issue #61 (locked test change
    approved by Bryce Gilmore): the chart shows the three situations furthest
    from 50%, underdog in non-division games 47.2% (636), home team indoors
    47.2% (303) and team on shorter rest 47.4% (365), and the home team's
    49.7% is on its tile. The season table still lists all six."""
    expected = {
        "Underdog, non-division games (636 games)": 0.472,
        "Home team, indoors (303 games)": 0.472,
        "Team on shorter rest (365 games)": 0.474,
    }
    shown = chart_rates(screen2)
    assert set(shown) == set(expected)
    for label, rate in expected.items():
        assert round(shown[label], 3) == rate, label
    home_tile = [m for m in screen2.metric if m.label == "Home team cover rate"][0]
    assert home_tile.value == "49.7%"


def test_screen2_top_three_switch_sides(screen2):
    """The table caption says even the three furthest from 50% switch sides
    from season to season, and the table bears it out: each of them has a
    full season above 50% and one below."""
    caption = " ".join(c.value for c in screen2.caption)
    assert "Even the three furthest from 50% switch sides from season to season." in caption
    t = screen2.dataframe[0].value.set_index("Situation")
    for name in ["Underdog, non-division games", "Home team, indoors", "Team on shorter rest"]:
        rates = [float(t.loc[name, s].rstrip("%")) for s in ("2023", "2024", "2025")]
        assert min(rates) < 50 < max(rates), name


def test_ac9_screen2_same_lean_table(screen2):
    """AC-9: no situation covers on the same side of 50% in all three of 2023,
    2024 and 2025 (shorter rest reads 48.0%, 56.0%, 45.5%)."""
    tables = screen2.dataframe
    assert len(tables) == 1
    t = tables[0].value
    assert list(t["Situation"]) == [
        "Home team", "Team on shorter rest", "Underdog, division games",
        "Underdog, non-division games", "Home team, indoors", "Home team, outdoors",
    ]
    assert list(t.columns) == ["Situation", "2023", "2024", "2025"]
    for _, row in t.iterrows():
        rates = [float(row[s].rstrip("%")) for s in ("2023", "2024", "2025")]
        assert min(rates) <= 50 <= max(rates), f"{row['Situation']} leans one way"
    rest = t[t["Situation"] == "Team on shorter rest"].iloc[0]
    assert (rest["2023"], rest["2024"], rest["2025"]) == ("48.0%", "56.0%", "45.5%")
    tile = [m for m in screen2.metric if m.label == "Same lean, 3 seasons"][0]
    assert tile.value == "0 of 6"


def test_ac10_screen2_names_tie(screen2):
    """AC-10: nothing lies outside its luck range, and the two furthest from
    50% are named as tied: non-division underdogs (47.17%, 636 games, +/-3.9)
    and indoor home teams (47.19%, 303 games, +/-5.6)."""
    tile = [m for m in screen2.metric if m.label == "Outside luck range"][0]
    assert tile.value == "0 of 6"
    furthest = [m for m in screen2.metric if m.label == "Furthest situation from 50%"][0]
    assert furthest.value == "47.2%"
    headline = " ".join(s.value for s in screen2.subheader)
    assert "non-division" in headline and "indoor" in headline and "tied" in headline
    # Highlighted (accent) dots are exactly the two tied situations.
    dots = [t for t in chart_spec(screen2)["data"] if t["type"] == "scatter"][0]
    accent = {y for y, c in zip(dots["y"], dots["marker"]["color"]) if c == charts.ACCENT}
    assert accent == {"Underdog, non-division games (636 games)", "Home team, indoors (303 games)"}
    # Luck ranges: 636 games -> +/-3.9 points, 303 games -> +/-5.6 points.
    bars = [t for t in chart_spec(screen2)["data"] if t["type"] == "bar"][0]
    half = dict(zip(bars["y"], [w / 2 * 100 for w in values(bars["x"])]))
    assert round(half["Underdog, non-division games (636 games)"], 1) == 3.9
    assert round(half["Home team, indoors (303 games)"], 1) == 5.6


def test_ac20_screen2_2026_label(screen2):
    """AC-20: wherever screen 2 shows 2026, it reads '2026 (wk 1–9)'."""
    text = " ".join(
        [m.value for m in screen2.markdown] + [c.value for c in screen2.caption]
        + [s.value for s in screen2.subheader] + [h.value for h in screen2.header]
    )
    assert "2026" in text, "the all-seasons figures must say they include 2026"
    assert not re.search(r"2026(?! \(wk 1–9\))", text)


# --- Issue #19: screen 3, Which teams beat the market? ---------------------

SCREEN3 = ROOT / "screens" / "teams.py"
PAIRS = ["2023 to 2024", "2024 to 2025", "2025 to 2026 (wk 1–9)"]


@pytest.fixture(scope="module")
def screen3(engine):
    """Screen 3 as a viewer sees it at the defaults (all games, all seasons)."""
    at = AppTest.from_file(str(SCREEN3), default_timeout=60)
    at.run()
    assert not at.exception, [e.value for e in at.exception]
    return at


def tile(at: AppTest, starts: str):
    """The one number tile whose label starts with `starts` (any case)."""
    found = [m for m in at.metric if m.label.lower().startswith(starts.lower())]
    assert len(found) == 1, f"one tile starting {starts!r}, got {[m.label for m in at.metric]}"
    return found[0]


def best_worst_headline(at: AppTest) -> str:
    """Screen 3's headline naming the teams that covered most and least."""
    found = [h.value for h in at.subheader if "covered most" in h.value]
    assert len(found) == 1, [h.value for h in at.subheader]
    return found[0]


def profit_tile(at: AppTest, bet: str, which: str):
    """The most or least profitable tile in the Moneyline or Spread card.
    Both cards use the same labels, so the card order tells them apart:
    moneyline first, then spread."""
    found = [m for m in at.metric if m.label.startswith(f"{which.capitalize()} profitable")]
    assert len(found) == 2, [m.label for m in at.metric]
    return found[["Moneyline", "Spread"].index(bet)]


def bar_charts(at: AppTest) -> list[dict[str, float]]:
    """Each ranked bar chart on screen, in order: bar label -> its value."""
    out = []
    for chart in at.get("plotly_chart"):
        for trace in json.loads(chart.proto.spec)["data"]:
            if trace["type"] == "bar":
                out.append(dict(zip(trace["y"], values(trace["x"]))))
    return out


def cells(df) -> list[str]:
    """Every cell of a table, as text."""
    return [str(v) for v in df.to_numpy().ravel()]


def pair_rows(at: AppTest) -> dict[str, str]:
    """Pair of seasons -> the text of every table row that names it, joined.
    Minus signs are written as plain hyphens so -0.08 and −0.08 read the same."""
    rows = {p: "" for p in PAIRS}
    for table in at.dataframe:
        for _, row in table.value.iterrows():
            text = " | ".join(str(v) for v in row).replace("−", "-")
            for p in PAIRS:
                if any(str(v) == p for v in row):
                    rows[p] += " " + text
    missing = [p for p, t in rows.items() if not t]
    assert not missing, f"no table row for {missing}"
    return rows


def test_ac11_screen3_best_worst(screen3):
    """AC-11: the five teams that covered most often are DET 60.7% (61 games),
    JAX 60.0% (60), LA 60.0% (65), PIT 59.0% (61) and CHI 58.9% (56); the five
    least often are TEN 35.1% (57), ATL 38.3% (60), NYJ 39.7% (58), NO 43.1%
    (58) and CAR 44.8% (58). Two ranked bar charts, best first, with each
    bar labeled "TEAM (n games)" and drawn at its cover rate as a fraction."""
    best = {
        "DET (61 games)": 0.607, "JAX (60 games)": 0.600, "LA (65 games)": 0.600,
        "PIT (61 games)": 0.590, "CHI (56 games)": 0.589,
    }
    worst = {
        "TEN (57 games)": 0.351, "ATL (60 games)": 0.383, "NYJ (58 games)": 0.397,
        "NO (58 games)": 0.431, "CAR (58 games)": 0.448,
    }
    charts = bar_charts(screen3)
    assert len(charts) == 2, "screen 3 draws two ranked bar charts: best, then worst"
    for shown, expected in zip(charts, [best, worst]):
        assert set(shown) == set(expected)
        for label, rate in expected.items():
            assert round(shown[label], 3) == rate, label
    assert "DET covered most (60.7%), TEN least (35.1%)" in best_worst_headline(screen3)


def season_grid(at: AppTest) -> tuple[dict, dict]:
    """Screen 3's team-by-season grid: team -> {season: cell text}, and
    team -> {season: tooltip text}."""
    found = []
    for chart in at.get("plotly_chart"):
        spec = json.loads(chart.proto.spec)
        if spec["layout"].get("meta", {}).get("measure") == "team by season":
            found.append(spec["data"][0])
    assert len(found) == 1, "one team-by-season grid"
    grid = found[0]
    cells, tips = {}, {}
    for team, text_row, tip_row in zip(grid["y"], grid["text"], grid["customdata"]):
        cells[team] = dict(zip(grid["x"], text_row))
        tips[team] = dict(zip(grid["x"], tip_row))
    return cells, tips


def test_ac13_screen3_det_by_season(screen3):
    """AC-13: in the team-by-team table (all 32 teams, a column per season),
    DET reads 70.0% for 2023 (20 games), 70.6% for 2024 (17), 47.1% for 2025
    (17) and 42.9% for 2026 (wk 1–9) (7). Each cell reads like
    "70.0% (20 games)". (Since #65 the table is a grid chart, so each cell
    can carry a tooltip.)"""
    cells, _ = season_grid(screen3)
    assert len(cells) == 32
    expected = {
        "2023": ("70.0%", 20), "2024": ("70.6%", 17), "2025": ("47.1%", 17),
        "2026 (wk 1–9)": ("42.9%", 7),
    }
    for season, (rate, games) in expected.items():
        assert season in cells["DET"], f"no column {season!r}: {list(cells['DET'])}"
        cell = str(cells["DET"][season])
        assert re.fullmatch(rf"{re.escape(rate)} \({games}( games)?\)", cell), (season, cell)


def test_screen3_grid_tooltip_gives_records(screen3, engine):
    """Hovering a cell shows the team's record and its record against the
    spread that season: DET 2023 reads 14-6-0 against the spread, and its
    win-loss record equals an independent count."""
    _, tips = season_grid(screen3)
    tip = tips["DET"]["2023"]
    where = "season = 2023 AND result IS NOT NULL AND 'DET' IN (home_team, away_team)"
    side = "CASE WHEN home_team = 'DET' THEN 1 ELSE -1 END"
    wins = scalar(engine, f"SELECT count(*) FROM game WHERE {where} AND {side} * result > 0")
    losses = scalar(engine, f"SELECT count(*) FROM game WHERE {where} AND {side} * result < 0")
    assert f"Record: {wins}-{losses}" in tip, tip
    assert "Against the spread: 14-6-0" in tip, tip


def test_ac15_screen3_carryover(screen3):
    """AC-15: the year-to-year carry-over of team cover rate reads 0.10 for
    2023 to 2024, -0.08 for 2024 to 2025 and -0.01 for 2025 to 2026, and only
    the 2025 to 2026 pair is marked as a small sample."""
    rows = pair_rows(screen3)
    for pair, value in zip(PAIRS, ["0.10", "-0.08", "-0.01"]):
        assert re.search(rf"(?<![\d.]){re.escape(value)}(?!\d)", rows[pair]), (pair, rows[pair])
    assert "small sample" in rows[PAIRS[2]].lower()
    assert "small sample" not in (rows[PAIRS[0]] + rows[PAIRS[1]]).lower()
    assert tile(screen3, "Carry-over").value.replace("−", "-") == "-0.01"


def test_ac16_screen3_top_eight(screen3):
    """AC-16: of the eight teams that covered most often in a season, the
    number above 50% the next season reads 5 of 8 (2023 to 2024), 3 of 8
    (2024 to 2025) and 4 of 8 (2025 to 2026)."""
    rows = pair_rows(screen3)
    for pair, held in zip(PAIRS, ["5 of 8", "3 of 8", "4 of 8"]):
        assert held in rows[pair], (pair, rows[pair])
    assert tile(screen3, "Top 8").value == "4 of 8"


def test_ac20_screen3_2026_label(screen3):
    """AC-20: wherever screen 3 shows 2026 (headlines, captions, tiles, table
    headers and cells, chart labels), it reads '2026 (wk 1–9)'."""
    parts = (
        [m.value for m in screen3.markdown] + [c.value for c in screen3.caption]
        + [s.value for s in screen3.subheader] + [h.value for h in screen3.header]
        + [m.label for m in screen3.metric]
    )
    for table in screen3.dataframe:
        parts += [str(c) for c in table.value.columns] + cells(table.value)
    for chart in bar_charts(screen3):
        parts += list(chart)
    text = " ".join(parts)
    assert "2026 (wk 1–9)" in text, "screen 3 shows 2026 figures and must label them"
    assert not re.search(r"2026(?! \(wk 1–9\))", text)


# --- Issue #22: Seasons filter on screens 2 and 3 --------------------------

def pick_seasons(path: Path, seasons: list[int]) -> AppTest:
    """Open a screen, choose only `seasons` under Seasons, and rerun it."""
    at = AppTest.from_file(str(path), default_timeout=60)
    at.run()
    assert not at.exception, [e.value for e in at.exception]
    found = [m for m in at.sidebar.multiselect if m.label == "Seasons"]
    assert len(found) == 1, "one Seasons multi-select in the sidebar"
    found[0].set_value(seasons).run()
    assert not at.exception, [e.value for e in at.exception]
    return at


def test_ac8_2023_home_rate():
    """AC-8: given all games and only 2023 selected under Seasons, when
    screen 2 loads, then the home team's cover rate reads 49.8%."""
    at = pick_seasons(SCREEN2, [2023])
    home_tile = [m for m in at.metric if m.label == "Home team cover rate"][0]
    assert home_tile.value == "49.8%"


def test_ac14_season_table_keeps_all_seasons():
    """AC-14: given only 2026 selected under Seasons, when screen 3 loads,
    then the season-by-season table still shows all four seasons."""
    at = pick_seasons(SCREEN3, [2026])
    cells, _ = season_grid(at)
    for season in ["2023", "2024", "2025", "2026 (wk 1–9)"]:
        assert season in cells["DET"], f"no column {season!r}"


# --- Issue #17: screen 1, How accurate is the market? ----------------------
# The numbers themselves are reconciled to the database in test_metrics.py
# (test_ac1_, test_ac4_, test_ac6_, test_ac22_ ...); these tests check that the
# screen shows them.

SCREEN1 = ROOT / "screens" / "accuracy.py"
# Issue #49 (Make it yours, approved by Bryce Gilmore): screen 1 writes 2026 as
# "2026 (wk 1–9)" with a footnote, and draws the full-season and weeks 1 to 9 rates in
# one chart. The numbers checked below are unchanged.
SEASONS = ["2023", "2024", "2025", "2026 (wk 1–9)"]
FULL = "Favorite cover rate"  # the chart's dots, by legend name


@pytest.fixture(scope="module")
def screen1(engine):
    """Screen 1 as a viewer sees it at the default (all games)."""
    at = AppTest.from_file(str(SCREEN1), default_timeout=60)
    at.run()
    assert not at.exception, [e.value for e in at.exception]
    return at


def screen1_charts(at: AppTest) -> tuple[list, list]:
    """Screen 1's charts in order, split into dot-and-chance-range charts (they
    carry a shaded bar for the chance range) and line charts."""
    dots, lines = [], []
    for chart in at.get("plotly_chart"):
        traces = json.loads(chart.proto.spec)["data"]
        (dots if any(t.get("name") == FULL for t in traces) else lines).append(traces)
    return dots, lines


def season_rows(traces: list, dot_name: str = FULL) -> dict[str, tuple[float, float, float]]:
    """A dot chart's rows: row label -> (the named dot's rate, chance range
    low, chance range high). The shaded range belongs to the full season."""
    dot = [t for t in traces if t["type"] == "scatter" and t.get("name") == dot_name][0]
    band = [t for t in traces if t["type"] == "bar"][0]
    rate = dict(zip(dot["y"], values(dot["x"])))
    luck = {
        y: (b, b + w) for y, b, w in zip(band["y"], values(band["base"]), values(band["x"]))
    }
    return {y: (rate[y], *luck[y]) for y in rate}


def row_for(rows: dict, season: str, games: int) -> tuple[float, float, float]:
    """The one chart row for `season` whose label also gives its game count,
    such as "2023 (271 games; 128 in wks 1–9)" (full season, then weeks 1
    to 9) or "2026 (wk 1–9) (130 games)"."""
    found = [y for y in rows if y.startswith(season)
             and re.search(rf"\b{games} (games|in wks)\b", y)]
    assert len(found) == 1, f"one row for {season} with {games} games, got {list(rows)}"
    return rows[found[0]]


def check_rates(rows: dict, expected: list[tuple[str, int, float]]) -> None:
    assert len(rows) == 4, f"one row per season, got {list(rows)}"
    for season, games, rate in expected:
        assert round(row_for(rows, season, games)[0], 3) == rate, season


def test_ac1_screen1_shows_cover_rates(screen1):
    """AC-1: given all games, the favorite cover rate reads 52.0% for 2023
    (271 games), 52.7% for 2024 (281), 48.6% for 2025 (284) and 51.5% for
    2026 (wk 1–9) (130). The full-season dots of the range chart,
    one row per season, each row labeled with its game count."""
    dots, _ = screen1_charts(screen1)
    assert len(dots) == 1, "one range chart: full season and weeks 1 to 9 together"
    check_rates(season_rows(dots[0]), [
        ("2023", 271, 0.520), ("2024", 281, 0.527), ("2025", 284, 0.486),
        ("2026 (wk 1–9)", 130, 0.515),
    ])


def test_ac4_screen1_shows_average_miss(screen1):
    """AC-4: given all games, the average miss reads 9.98 points for 2023,
    9.70 for 2024, 9.67 for 2025 and 9.49 for 2026 (wk 1–9): in the line
    under the miss histogram, and on the 2026 average miss tile."""
    found = [c.value for c in screen1.caption if c.value.startswith("Average miss by season")]
    assert len(found) == 1, [c.value for c in screen1.caption]
    for season, miss in zip(SEASONS, ["9.98", "9.70", "9.67", "9.49"]):
        assert f"{season}: {miss}" in found[0], (season, found[0])
    tiles = [m for m in screen1.metric if "avg miss" in m.label.lower()]
    assert len(tiles) == 1, [m.label for m in screen1.metric]
    assert tiles[0].value == "9.49"


def test_screen1_miss_histogram(screen1, engine):
    """The line's miss from the favorite's side, in 2-point bins, with a
    dashed line at 0: the bars add up to every game with a favorite."""
    _, others = screen1_charts(screen1)
    bars = [t for traces in others for t in traces if t["type"] == "bar"]
    assert len(bars) == 1, "one histogram"
    games = scalar(engine, "SELECT count(*) FROM game WHERE result IS NOT NULL "
                   "AND spread_line IS NOT NULL AND spread_line <> 0")
    assert sum(values(bars[0]["y"])) == games


def test_ac6_screen1_luck_ranges(screen1):
    """AC-6: given all games, every season's favorite cover rate lies inside
    its chance range: each full-season dot sits inside its shaded band, and
    the tile reads 0 of 4 seasons outside."""
    dots, _ = screen1_charts(screen1)
    rows = season_rows(dots[0])
    assert len(rows) == 4
    for label, (rate, low, high) in rows.items():
        assert low < rate < high, f"{label}: {rate:.3f} outside {low:.3f} to {high:.3f}"
    tiles = [m for m in screen1.metric if "chance range" in m.label.lower()]
    assert len(tiles) == 1, [m.label for m in screen1.metric]
    assert tiles[0].value == "0 of 4"


def test_ac20_screen1_2026_label(screen1):
    """AC-20: wherever screen 1 shows 2026 (headlines, captions, tiles, chart
    labels), it reads '2026 (wk 1–9)', as on every screen; no footnote needed."""
    dots, lines = screen1_charts(screen1)
    parts = (
        [m.value for m in screen1.markdown] + [c.value for c in screen1.caption]
        + [s.value for s in screen1.subheader] + [h.value for h in screen1.header]
        + [m.label for m in screen1.metric]
    )
    for traces in dots + lines:
        for t in traces:
            parts += [str(v) for v in t.get("y", []) if isinstance(v, str)]
            parts += [str(v) for v in t.get("x", []) if isinstance(v, str)]
    text = " ".join(parts)
    assert "2026 (wk 1–9)" in text, "screen 1 shows 2026 figures and must label them"
    assert not re.search(r"2026(?! \(wk 1–9\))", text)


def test_ac22_screen1_weeks_1_9(screen1):
    """AC-22 and AC-23, as screen 1 answers question 13 since Issue #56 (locked
    test change approved by Bryce Gilmore): the "How we weighted 2026 (wk 1–9)" note
    compares 2026 (wk 1–9) over weeks 1 to 9 (51.5%) with 2023 to 2025 over the same
    weeks (53.7% to 54.8%), every season inside its chance range."""
    note = weighting_note(screen1)
    assert "over weeks 1–9, 2026 (wk 1–9) (51.5%)" in note, note
    assert "2023–2025 (53.7% to 54.8%)" in note, note
    assert "every season is inside its chance range" in note, note


# --- Issue #56: the 2026 (wk 1–9) weighting note and the 2026 (wk 1–9) tile -----------------

GAMES_SQL = """
    FROM game
    WHERE result IS NOT NULL AND spread_line IS NOT NULL AND result <> spread_line
      AND game_type = ANY(:game_types) AND season BETWEEN 2023 AND 2026
"""
COVERED = ("((spread_line > 0 AND result > spread_line)"
           " OR (spread_line < 0 AND result < spread_line))")
CHOICES = {"All games": ["REG", "WC", "DIV", "CON", "SB"], "Regular season only": ["REG"]}


def weighting_note(at: AppTest) -> str:
    """The text under "How we weighted 2026 (wk 1–9)"."""
    assert any("How we weighted 2026 (wk 1–9)" in m.value for m in at.markdown)
    found = [c.value for c in at.caption if "of the overall cover rate" in c.value]
    assert len(found) == 1, [c.value for c in at.caption]
    return found[0]


def screen1_at(choice: str) -> AppTest:
    if choice == "All games":
        at = AppTest.from_file(str(SCREEN1), default_timeout=60)
        at.run()
        assert not at.exception, [e.value for e in at.exception]
        return at
    return pick_game_type(SCREEN1, choice)


@pytest.mark.parametrize("choice", list(CHOICES))
def test_screen1_2026_weight_reconciles(engine, choice):
    """The note's games and share: 2026 (wk 1–9) has 130 of 966 games (about 13%)
    with all games, 130 of 927 (about 14%) with regular season only, each
    counted here by independent SQL."""
    params = {"game_types": CHOICES[choice]}
    latest = scalar(engine, "SELECT count(*) FILTER (WHERE season = 2026)" + GAMES_SQL, params)
    total = scalar(engine, "SELECT count(*)" + GAMES_SQL, params)
    note = weighting_note(screen1_at(choice))
    assert note.startswith(
        f"2026 (wk 1–9) has {latest} of {total:,} games, so it counts for about "
        f"{latest / total:.0%} of the overall cover rate, weighted by games."
    ), note


@pytest.mark.parametrize("choice", list(CHOICES))
def test_screen1_2026_tile_vs_2023_2025_reconciles(engine, choice):
    """The 2026 (wk 1–9) tile compares like for like: its rate with the 2023
    to 2025 cover rate over the same weeks 1 to 9, weighted by games, in
    points; both computed here by independent SQL."""
    params = {"game_types": CHOICES[choice]}
    rate = scalar(engine, f"SELECT avg(CASE WHEN {COVERED} THEN 1.0 ELSE 0 END)"
                  + GAMES_SQL + " AND season = 2026", params)
    before = scalar(engine, f"SELECT avg(CASE WHEN {COVERED} THEN 1.0 ELSE 0 END)"
                    + GAMES_SQL + " AND season < 2026 AND week <= 9", params)
    change = float(rate) - float(before)
    at = screen1_at(choice)
    found = [m for m in at.metric if m.label == "Favorites cover, 2026 (wk 1–9)"]
    assert len(found) == 1, [m.label for m in at.metric]
    assert found[0].value == f"{float(rate):.1%}"
    shown = f"{abs(change) * 100:.1f}"
    sign = "" if float(shown) == 0 else "+" if change > 0 else "-"
    assert found[0].delta == f"{sign}{shown} pts vs 2023–25 wk 1–9"


# --- Issue #20: screen 4, What explains it on the field? -------------------

SCREEN4 = ROOT / "screens" / "on_field.py"


@pytest.fixture(scope="module")
def screen4(engine):
    """Screen 4 as a viewer sees it at the defaults (all games)."""
    assert SCREEN4.is_file(), "screen 4 is not built yet (Issue #20)"
    at = AppTest.from_file(str(SCREEN4), default_timeout=60)
    at.run()
    assert not at.exception, [e.value for e in at.exception]
    return at


def screen4_words(at: AppTest) -> str:
    """The headlines, captions and tile text on screen 4."""
    parts = (
        [m.value for m in at.markdown] + [c.value for c in at.caption]
        + [s.value for s in at.subheader] + [h.value for h in at.header]
    )
    for m in at.metric:
        parts += [m.label, m.value, m.delta]
    return " ".join(parts)


def scatter_points(at: AppTest) -> list[int]:
    """The number of dots in each chart on screen, in order."""
    return [
        sum(
            len(values(t["x"]))
            for t in json.loads(chart.proto.spec)["data"]
            if t["type"] == "scatter" and "markers" in t.get("mode", "markers")
        )
        for chart in at.get("plotly_chart")
    ]


def test_ac17_screen4_epa_link(screen4):
    """AC-17: the correlation between team cover rate and net EPA per play
    reads 0.52 over 128 team-seasons, with a scatter of those 128 first."""
    assert tile(screen4, "Efficiency link").value == "0.52"
    assert "128 team-seasons" in screen4_words(screen4)
    points = scatter_points(screen4)
    assert points and points[0] == 128, points


def test_ac18_screen4_turnover_close_links(screen4):
    """AC-18: the correlation with turnover margin per game reads 0.45 and with
    close-game win rate 0.49, over 128 team-seasons. One scatter switches
    between the measures (test_on_field_page.py checks each choice)."""
    assert tile(screen4, "Turnover link").value == "0.45"
    assert tile(screen4, "Close-game link").value == "0.49"
    assert scatter_points(screen4)[0] == 128


def test_ac19_screen4_carryover(screen4):
    """AC-19: the table gives each measure's year-to-year carry-over for the
    three pairs of seasons. Pairs may run down the rows or across the top."""
    expected = {
        "net epa": ["0.32", "0.35", "0.34"],
        "turnover": ["0.13", "0.30", "-0.16"],
        "close": ["0.39", "-0.07", "0.07"],
    }
    assert len(screen4.dataframe) == 1, "screen 4 shows one carry-over table"
    table = screen4.dataframe[0].value.astype(str)
    table.columns = [str(c) for c in table.columns]
    if not any(c.startswith(PAIRS[0]) for c in table.columns):
        table = table.set_index(table.columns[0]).T
        table = table.rename_axis("Measure").reset_index()
    for measure, numbers in expected.items():
        rows = table[table.iloc[:, 0].str.lower().str.startswith(measure)]
        assert len(rows) == 1, f"one row for {measure!r}"
        for pair, number in zip(PAIRS, numbers):
            column = [c for c in table.columns if c.startswith(pair)]
            assert len(column) == 1, f"one column for {pair}: {list(table.columns)}"
            shown = rows.iloc[0][column[0]].replace("−", "-")
            assert shown.startswith(number), (measure, pair, shown)


def test_ac20_screen4_2026_label(screen4):
    """AC-20: wherever screen 4 shows 2026 (headlines, captions, tiles, table
    headers), it reads '2026 (wk 1–9)'."""
    text = screen4_words(screen4)
    for table in screen4.dataframe:
        text += " " + " ".join([str(c) for c in table.value.columns] + cells(table.value))
    assert "2026 (wk 1–9)" in text
    assert not re.search(r"2026(?! \(wk 1–9\))", text)


# --- Issue #21: Game type filter on all four screens -----------------------
# The numbers themselves are reconciled to the database in test_metrics.py
# (test_ac2_, test_ac12_); these tests check that each screen offers the
# filter and shows the regular-season numbers once it is chosen.

GAME_TYPE_CHOICES = ["All games", "Regular season only"]  # spec.md, Filters
SCREENS_WITH_GAME_TYPE = [SCREEN1, SCREEN2, SCREEN3, SCREEN4]


def game_type_filter(at: AppTest):
    """The one Game type filter, drawn as a dropdown or as radio buttons."""
    found = [w for w in [*at.selectbox, *at.radio] if w.label == "Game type"]
    assert len(found) == 1, "one Game type filter"
    return found[0]


def in_sidebar(at: AppTest, widget) -> bool:
    return any(w.id == widget.id for w in [*at.sidebar.selectbox, *at.sidebar.radio])


def pick_game_type(path: Path, choice: str) -> AppTest:
    """Open a screen, choose `choice` under Game type, and rerun it."""
    at = AppTest.from_file(str(path), default_timeout=60)
    at.run()
    assert not at.exception, [e.value for e in at.exception]
    game_type_filter(at).set_value(choice).run()
    assert not at.exception, [e.value for e in at.exception]
    return at


@pytest.mark.parametrize("path", SCREENS_WITH_GAME_TYPE, ids=lambda p: p.stem)
def test_game_type_filter_on_every_screen(engine, path):
    """Spec, Filters: screens 1 to 4 each offer Game type, All games (the
    default) or Regular season only, and the screen redraws without error
    when Regular season only is chosen. It sits in the sidebar on every
    screen (screen 1 too, since the shared filters)."""
    at = AppTest.from_file(str(path), default_timeout=60)
    at.run()
    assert not at.exception, [e.value for e in at.exception]
    found = game_type_filter(at)
    assert in_sidebar(at, found)
    assert list(found.options) == GAME_TYPE_CHOICES
    assert found.value == "All games"
    found.set_value("Regular season only").run()
    assert not at.exception, [e.value for e in at.exception]


def test_ac2_screen1_regular_season_cover_rates(engine):
    """AC-2: given Regular season only, chart A on screen 1 reads 53.1% for
    2023 (258 games), 53.4% for 2024 (268), 48.3% for 2025 (271) and 51.5%
    for 2026 (wk 1–9) (130)."""
    at = pick_game_type(SCREEN1, "Regular season only")
    dots, _ = screen1_charts(at)
    assert len(dots) == 1, "one range chart: full season and weeks 1 to 9 together"
    check_rates(season_rows(dots[0]), [
        ("2023", 258, 0.531), ("2024", 268, 0.534), ("2025", 271, 0.483),
        ("2026 (wk 1–9)", 130, 0.515),
    ])


def test_ac12_screen3_regular_season_top_team(engine):
    """AC-12: given Regular season only and all seasons, screen 3's best
    chart and headline put PIT on top at 62.1% (58 games)."""
    at = pick_game_type(SCREEN3, "Regular season only")
    best = bar_charts(at)[0]
    leader = max(best, key=best.get)
    assert leader == "PIT (58 games)"
    assert round(best[leader], 3) == 0.621
    assert best_worst_headline(at).startswith("PIT covered most (62.1%)")


# --- Weeks filter and favorite/underdog chart (screen 3, question 14) -------

def role_traces(at: AppTest) -> dict[str, dict]:
    """The favorite/underdog dot charts: trace name -> {team: value}, keyed
    by chart ("spread" or "moneyline") and role."""
    out = {}
    for chart in at.get("plotly_chart"):
        spec = json.loads(chart.proto.spec)
        for trace in spec["data"]:
            name = trace.get("name") or ""
            if name.startswith("As "):
                kind = spec["layout"].get("meta", {}).get("measure", "")
                out[f"{kind}: {name}"] = dict(zip(trace["y"], values(trace["x"])))
    return out


def test_ac24_screen3_weeks_filter(screen3):
    """AC-24: given all games, all seasons and weeks 1 to 9 under Weeks, the
    headline reads DET covered most (67.7%), NO least (29.4%)."""
    at = AppTest.from_file(str(SCREEN3), default_timeout=60)
    at.run()
    sliders = [s for s in at.sidebar.slider if s.label == "Weeks"]
    assert len(sliders) == 1 and sliders[0].value == (1, 22)
    sliders[0].set_value((1, 9)).run()
    assert not at.exception, [e.value for e in at.exception]
    assert "DET covered most (67.7%), NO least (29.4%)" in best_worst_headline(at)


def test_screen3_weeks_with_no_games_says_so():
    """Regular season only with weeks 19 to 22 leaves no games: the screen
    says so instead of failing."""
    at = AppTest.from_file(str(SCREEN3), default_timeout=60)
    at.run()
    at.sidebar.radio[0].set_value("Regular season only").run()
    [s for s in at.sidebar.slider if s.label == "Weeks"][0].set_value((19, 22)).run()
    assert not at.exception, [e.value for e in at.exception]
    assert any("No data" in i.value for i in at.info)


def test_ac25_ac26_screen3_role_charts(screen3):
    """AC-25 and AC-26: at the defaults, screen 3 draws the spread and the
    moneyline side by side, each with a favorite and an underdog dot per
    team: CHI 65.0% as favorite, GB 59.3% as underdog, PIT +$34.48 per $100
    as underdog, TEN -$68.11 as favorite. The headline gives the league-wide
    moneyline result: underdogs -$10.37 per $100, favorites -$0.38."""
    traces = role_traces(screen3)
    assert set(traces) == {"spread: As favorite", "spread: As underdog",
                           "moneyline: As favorite", "moneyline: As underdog"}
    for t in traces.values():
        assert len(t) == 32
    assert round(traces["spread: As favorite"]["CHI"], 3) == 0.650
    assert round(traces["spread: As underdog"]["GB"], 3) == 0.593
    assert round(traces["moneyline: As underdog"]["PIT"], 2) == 34.48
    assert round(traces["moneyline: As favorite"]["TEN"], 2) == -68.11
    heads = " ".join(s.value for s in screen3.subheader)
    assert "$10.37" in heads and "$0.38" in heads
    # The ranked bar charts are unchanged: still exactly two (AC-11).
    assert len(bar_charts(screen3)) == 2


# --- One team, game by game (screen 3, question 15) -------------------------

def team_line(at: AppTest) -> dict[str, list]:
    """The one-team chart: trace name -> its x labels, for the dot traces."""
    for chart in at.get("plotly_chart"):
        spec = json.loads(chart.proto.spec)
        if spec["layout"].get("meta", {}).get("measure") == "team spread":
            return {t.get("name") or "": t for t in spec["data"]}
    raise AssertionError("no team spread chart on screen 3")


def test_ac27_screen3_team_picker(screen3, engine):
    """AC-27: at the defaults the Team picker shows the best team, DET, and a
    line of its spread game by game: 37 green dots where it covered, 24 red
    where it did not and 2 gray pushes. Picking TEN redraws it for TEN."""
    pickers = [s for s in screen3.selectbox if s.label == "Team"]
    assert len(pickers) == 1 and pickers[0].value == "DET"
    traces = team_line(screen3)
    assert len(traces["Covered"]["x"]) == 37
    assert len(traces["Did not cover"]["x"]) == 24
    assert len(traces["Push"]["x"]) == 2
    assert traces["Covered"]["marker"]["color"] == charts.ACCENT
    assert traces["Did not cover"]["marker"]["color"] == charts.NEGATIVE

    at = AppTest.from_file(str(SCREEN3), default_timeout=60)
    at.run()
    [s for s in at.selectbox if s.label == "Team"][0].set_value("TEN").run()
    assert not at.exception, [e.value for e in at.exception]
    ten = metrics.team_cover_rate(engine).set_index("team").loc["TEN"]
    traces = team_line(at)
    assert len(traces["Covered"]["x"]) == ten["covers"]
    assert len(traces["Covered"]["x"]) + len(traces["Did not cover"]["x"]) == ten["games"]


def test_ac28_moneyline_sorted_by_overall_profit(screen3, engine):
    """AC-28: at the defaults, the moneyline chart lists teams by overall
    profit per $100 (favorite and underdog games together), best first:
    PIT +$19.62 at the top and NYJ -$41.90 at the bottom, each row's overall
    figure written at its right end."""
    roles = metrics.team_role_results(engine)
    total = roles.groupby("team")[["profit", "bets"]].sum()
    expected = list((total["profit"] / total["bets"]).sort_values(ascending=False).index)
    for chart in screen3.get("plotly_chart"):
        spec = json.loads(chart.proto.spec)
        if spec["layout"].get("meta", {}).get("measure") == "moneyline":
            break
    else:
        raise AssertionError("no moneyline chart on screen 3")
    fav = [t for t in spec["data"] if t.get("name") == "As favorite"][0]
    assert list(fav["y"]) == expected
    assert expected[0] == "PIT" and expected[-1] == "NYJ"
    notes = [a["text"].replace("−", "-") for a in spec["layout"].get("annotations", [])]
    assert "+$19.62" in notes and "-$41.90" in notes
    assert sum(n.startswith(("+$", "-$")) for n in notes) == 32


def test_ac29_spread_sorted_by_overall_cover_rate(screen3, engine):
    """AC-29: at the defaults, the spread chart lists teams by overall cover
    rate (favorite and underdog games together, the same rate as AC-11),
    best first: DET 60.7% at the top and TEN 35.1% at the bottom, each
    row's overall rate written at its right end."""
    expected = list(metrics.team_cover_rate(engine)["team"])  # highest first, ties by team
    for chart in screen3.get("plotly_chart"):
        spec = json.loads(chart.proto.spec)
        if spec["layout"].get("meta", {}).get("measure") == "spread":
            break
    else:
        raise AssertionError("no spread chart on screen 3")
    fav = [t for t in spec["data"] if t.get("name") == "As favorite"][0]
    assert list(fav["y"]) == expected
    assert expected[0] == "DET" and expected[-1] == "TEN"
    notes = [a["text"] for a in spec["layout"].get("annotations", [])]
    assert "60.7%" in notes and "35.1%" in notes
    assert sum(n.endswith("%") for n in notes) == 32


def test_ac30_screen3_profit_tiles(screen3):
    """AC-30: at the defaults, the Moneyline and Spread cards give the most and least
    profitable teams per $100 bet: moneyline PIT +$19.62 (62 bets) and NYJ
    -$41.90 (60); spread, at the standard -110 price, DET +$15.30 (63) and
    TEN -$31.90 (59)."""
    expected = {
        ("Moneyline", "most"): ("PIT", "+$19.62", "62 bets"),
        ("Moneyline", "least"): ("NYJ", "-$41.90", "60 bets"),
        ("Spread", "most"): ("DET", "+$15.30", "63 bets"),
        ("Spread", "least"): ("TEN", "-$31.90", "59 bets"),
    }
    for start, (team, value, bets) in expected.items():
        t = profit_tile(screen3, *start)
        assert team in t.label, t.label
        assert t.value.replace("−", "-") == value, (start, t.value)
        assert bets in str(t.delta), (start, t.delta)


def test_profit_tiles_green_when_good_red_when_bad(screen3):
    """The most profitable tiles show their chip in green, the least
    profitable in red; the first row's tiles stay gray (neutral)."""
    import re

    def color(t) -> str:
        # Red is the first color, so its description leaves the field out.
        found = re.search(r"^color: (\w+)$", str(t.proto), re.M)
        return found.group(1) if found else "RED"

    for bet in ["Moneyline", "Spread"]:
        assert color(profit_tile(screen3, bet, "most")) == "GREEN"
        assert color(profit_tile(screen3, bet, "least")) == "RED"
    assert color(tile(screen3, "Carry-over")) == "GRAY"


def test_screen3_three_cards(screen3):
    """The numbers sit in three cards, like screen 4's: carry-over (with the
    top 8), then the moneyline, then the spread, each card's most and least
    profitable team ranked by profit per $100."""
    titles = [h.value for h in screen3.subheader]
    cards = ["Does covering last?", "Moneyline", "Spread at −110"]
    at = [titles.index(c) for c in cards]
    assert at == sorted(at), titles
    starts = ["Carry-over", "Top 8", "Most profitable: PIT", "Least profitable: NYJ",
              "Most profitable: DET", "Least profitable: TEN"]
    labels = [m.label for m in screen3.metric]
    assert len(labels) == len(starts), labels
    for label, start in zip(labels, starts):
        assert label.startswith(start), (label, start)


def test_best_worst_bars_use_team_colors(screen3):
    """Each bar in the best and worst charts takes its team's primary color."""
    for chart in screen3.get("plotly_chart"):
        for trace in json.loads(chart.proto.spec)["data"]:
            if trace["type"] == "bar":
                for label, color in zip(trace["y"], trace["marker"]["color"]):
                    team = label.split(" (")[0]
                    assert color == charts.TEAM_COLORS[team], label


def test_role_charts_underdog_red_and_cover_rates_on_gradient(screen3):
    """In both favorite/underdog charts the underdog dots are red; in the
    spread chart each overall cover rate at the right takes its place on the
    red-to-green text scale (DET 60.7% leans green, TEN 35.1% leans red)."""
    for chart in screen3.get("plotly_chart"):
        spec = json.loads(chart.proto.spec)
        measure = spec["layout"].get("meta", {}).get("measure")
        if measure not in ("spread", "moneyline"):
            continue
        dog = [t for t in spec["data"] if t.get("name") == "As underdog"][0]
        assert dog["marker"]["color"] == charts.NEGATIVE
        if measure == "spread":
            # Each overall rate sits in a shaded box, dark text: white at 50%,
            # full red or green for the rate furthest from 50% (TEN, 35.1%),
            # the rest in proportion, so DET (60.7%) reads clearly green.
            notes = {a["text"]: a for a in spec["layout"]["annotations"] if a["text"].endswith("%")}
            assert notes["35.1%"]["bgcolor"] == charts.GRADIENT_LOW
            det = notes["60.7%"]["bgcolor"]
            red, green = int(det[1:3], 16), int(det[3:5], 16)
            assert green - red > 50, det
            assert notes["50.0%"]["bgcolor"] == charts.GRADIENT_MID
            assert notes["60.7%"]["font"]["color"] == charts.TEXT


# --- Every screen opens the same way (design.md, Page) ----------------------

@pytest.mark.parametrize("number, page", [
    (1, "accuracy.py"), (2, "situations.py"), (3, "teams.py"), (4, "on_field.py"),
])
def test_screen_header_question_then_so_what(number, page, engine):
    """Each of the four screens opens with its question above the opening
    sentence ("QUESTION n · ...") and a "So what" box below it."""
    at = AppTest.from_file(str(ROOT / "screens" / page), default_timeout=60)
    at.run()
    assert not at.exception, [e.value for e in at.exception]
    shown = [m.value for m in at.markdown]
    eyebrow = [i for i, t in enumerate(shown) if f"QUESTION {number} ·" in t]
    card = [i for i, t in enumerate(shown) if "<b>So what:</b>" in t]
    assert eyebrow, f"screen {number} has no QUESTION {number} line"
    assert card, f"screen {number} has no So what box"
    assert eyebrow[0] < card[0], "the question comes before the So what box"


def test_screen2_short_tile_labels_keep_full_wording_in_help(screen2):
    """Short tile labels so nothing is cut off; the full wording is in the
    tile's hover help."""
    tiles = {m.label: m for m in screen2.metric}
    assert "situations outside their luck range" in tiles["Outside luck range"].help.lower()
    assert "all three full seasons" in tiles["Same lean, 3 seasons"].help.lower()


def test_screen3_least_often_bars_worst_first(screen3):
    """The least-often chart lists the worst team at the top: TEN first."""
    for chart in screen3.get("plotly_chart"):
        spec = json.loads(chart.proto.spec)
        bars = [t for t in spec["data"] if t["type"] == "bar"]
        if bars and any(y.startswith("TEN") for y in bars[0]["y"]):
            assert spec["layout"]["yaxis"]["categoryorder"] == "total descending"
            return
    raise AssertionError("no least-often chart")


# --- The same filters on every screen ---------------------------------------

@pytest.mark.parametrize("page", ["accuracy.py", "situations.py", "teams.py", "on_field.py"])
def test_every_screen_has_game_type_seasons_weeks(page, engine):
    """Every question screen offers Game type, Seasons and Weeks, in that
    order, in the sidebar."""
    at = AppTest.from_file(str(ROOT / "screens" / page), default_timeout=60)
    at.run()
    assert not at.exception, [e.value for e in at.exception]
    assert [r.label for r in at.sidebar.radio] == ["Game type"]
    assert [m.label for m in at.sidebar.multiselect] == ["Seasons"]
    assert [s.label for s in at.sidebar.slider][:1] == ["Weeks"]


def test_screen1_seasons_and_weeks_filter_the_chart(engine):
    """Seasons 2023 and 2024 with weeks 1 to 9: the range chart has two rows,
    each the favorite cover rate over those weeks by independent SQL."""
    at = pick_seasons(SCREEN1, [2023, 2024])
    at.sidebar.slider[0].set_value((1, 9)).run()
    assert not at.exception, [e.value for e in at.exception]
    dots, _ = screen1_charts(at)
    rows = season_rows(dots[0])
    assert len(rows) == 2, list(rows)
    for season in (2023, 2024):
        rate = scalar(engine, f"SELECT avg(CASE WHEN {COVERED} THEN 1.0 ELSE 0 END)"
                      + GAMES_SQL + " AND season = :s AND week <= 9",
                      {"game_types": CHOICES["All games"], "s": season})
        label = [y for y in rows if y.startswith(str(season))][0]
        assert round(rows[label][0], 4) == round(float(rate), 4)


def test_screens_1_and_2_show_cards(screen1, screen2):
    """Screens 1 and 2 put their numbers in cards, as screens 3 and 4 do."""
    assert [h.value for h in screen1.subheader][:3] == [
        "Favorites cover", "2026 (wk 1–9), like for like", "How far lines miss"]
    assert [h.value for h in screen2.subheader][:3] == [
        "Home field", "Furthest from 50%", "Beyond chance?"]


def test_screen3_minimum_games_slider(engine):
    """Minimum games per team at 62 leaves out every team with fewer games
    from the best and worst bars: each bar's team has at least 62."""
    at = AppTest.from_file(str(SCREEN3), default_timeout=60)
    at.run()
    found = [s for s in at.sidebar.slider if s.label == "Minimum games per team"]
    assert len(found) == 1 and found[0].value == 0
    found[0].set_value(62).run()
    assert not at.exception, [e.value for e in at.exception]
    for chart in bar_charts(at):
        for label in chart:
            assert int(re.search(r"\((\d+) games\)", label).group(1)) >= 62, label


def test_screen3_charts_report_clicks_and_unified_hover(screen3):
    """The ranked bars and the favorite/underdog charts can be clicked (each
    point carries its team), and the dot charts show one tooltip per row."""
    for chart in screen3.get("plotly_chart"):
        spec = json.loads(chart.proto.spec)
        if spec["layout"].get("meta", {}).get("measure") in ("spread", "moneyline"):
            assert spec["layout"]["hovermode"] == "y unified"
            dots = [t for t in spec["data"] if (t.get("name") or "").startswith("As ")]
            for t in dots:
                assert [d[0] for d in t["customdata"]] == list(t["y"])
    assert sum(1 for c in screen3.get("plotly_chart") if c.proto.selection_mode) >= 4


def test_screen2_tooltips_by_season_and_click_breakdown(screen2):
    """Each situation's tooltip adds its rate in each full season, and the
    chart can be clicked; with nothing clicked, the page invites a click."""
    chart = [c for c in screen2.get("plotly_chart")][0]
    spec = json.loads(chart.proto.spec)
    dots = [t for t in spec["data"] if t["type"] == "scatter"][0]
    for text in dots["hovertext"]:
        assert "By season: 2023 " in text and "Luck range" in text, text
    assert chart.proto.selection_mode
    assert any("Click a situation" in c.value for c in screen2.caption)


def test_role_chart_totals_in_same_size_shaded_boxes(screen3):
    """Moneyline: each overall profit sits in a box shaded white at $0, red
    for a loss and green for a profit, deepest for the furthest from $0
    (NYJ, -$41.90); dark text. Every total box in both charts has the same
    width, text centered."""
    widths = set()
    for chart in screen3.get("plotly_chart"):
        spec = json.loads(chart.proto.spec)
        measure = spec["layout"].get("meta", {}).get("measure")
        if measure not in ("spread", "moneyline"):
            continue
        boxes = [a for a in spec["layout"]["annotations"] if a.get("bgcolor")]
        assert len(boxes) == 32, measure
        widths |= {a.get("width") for a in boxes}
        assert all(a.get("align") == "center" for a in boxes)
        if measure == "moneyline":
            notes = {a["text"]: a for a in boxes}
            assert notes["−$41.90"]["bgcolor"] == charts.GRADIENT_LOW
            pit = notes["+$19.62"]["bgcolor"]
            assert int(pit[3:5], 16) - int(pit[1:3], 16) > 30, pit  # green leads red
            assert notes["+$19.62"]["font"]["color"] == charts.TEXT
    assert len(widths) == 1 and None not in widths, widths


# --- Review fixes (Market Efficiency, Opportunities, In-Game) ---------------

def screen1_figs(at: AppTest) -> list[dict]:
    return [json.loads(c.proto.spec) for c in at.get("plotly_chart")]


def test_screen1_chance_chart_row_labels_fit(screen1):
    """The chance chart's row labels stay short enough to show whole: the
    season on one line, its game count on the next ("2026 (wk 1–9)<br>130 games")."""
    fig = [f for f in screen1_figs(screen1) if f["layout"].get("showlegend")][0]
    rows = [y for t in fig["data"] for y in (t.get("y") or []) if isinstance(y, str)]
    assert rows and all(len(y.split("<br>")[0]) <= 14 for y in rows), rows
    assert any(y.startswith("2026 (wk 1–9)<br>") and y.endswith(" games") for y in rows), rows


def test_screen1_latest_miss_compares_like_for_like(screen1, engine):
    """The 2026 average-miss tile compares weeks 1 to 9 with weeks 1 to 9 of
    2025, not with all of 2025: the change equals independent SQL."""
    from tests.conftest import scalar
    tiles = [m for m in screen1.metric if "avg miss" in m.label.lower()]
    assert len(tiles) == 1 and "wk 1–9" in tiles[0].label, [m.label for m in screen1.metric]
    sql = ("SELECT avg(abs(result - spread_line)) FROM game WHERE result IS NOT NULL "
           "AND spread_line IS NOT NULL AND season = :s AND week BETWEEN 1 AND 9")
    change = float(scalar(engine, sql, {"s": 2026})) - float(scalar(engine, sql, {"s": 2025}))
    shown = str(tiles[0].delta).replace("−", "-")
    assert shown.startswith(f"{change:+.2f}".replace("+0.00", "0.00")), (shown, change)
    assert "2025 wk 1–9" in shown, shown


def test_screen2_headline_matches_the_three_on_the_chart(screen2):
    """The headline names the two tied situations and the third the chart shows."""
    headline = " ".join(s.value for s in screen2.subheader)
    dots = [t for t in chart_spec(screen2)["data"] if t["type"] == "scatter"][0]
    assert len(dots["y"]) == 3
    third = [y for y, c in zip(dots["y"], dots["marker"]["color"]) if c != charts.ACCENT]
    assert len(third) == 1
    word = third[0].split(",")[0].split(" (")[0].lower()
    assert word.split()[-1] in headline.lower(), (third, headline)


def test_screen2_changes_read_in_points(screen2):
    """Changes against 50% read as points ("−0.3 pts"), not percent."""
    for label in ("Home team cover rate", "Furthest situation from 50%"):
        tile = [m for m in screen2.metric if m.label == label][0]
        assert str(tile.delta).endswith("pts vs 50%"), (label, tile.delta)


def test_screen2_season_table_shades_by_distance(screen2):
    """Season cells shade on a red-white-green scale: the cell furthest
    below 50% is full red, and one near 50% is much lighter than it."""
    import re
    table = [d for d in screen2.dataframe if "2023" in d.value.columns][0]
    css = table.proto.arrow_data.styler.styles
    color = {}
    for cells, hexcode in re.findall(r"([^{}]+)\{ background-color: (#[0-9A-Fa-f]{6})", css):
        for r, c in re.findall(r"row(\d+)_col(\d+)", cells):
            color[(int(r), int(c))] = hexcode.upper()
    rates = {(r, c): float(table.value.iloc[r, c].rstrip("%"))
             for r in range(len(table.value)) for c in range(1, table.value.shape[1])}
    low = min(rates, key=rates.get)
    assert color[low] == charts.GRADIENT_LOW.upper(), (rates[low], color.get(low))
    near = min(rates, key=lambda k: abs(rates[k] - 50) if rates[k] != 50 else 99)
    light = lambda h: sum(int(h[i:i + 2], 16) for i in (1, 3, 5))
    assert light(color[near]) > light(color[low]) + 60, (rates[near], color[near])


def test_screen4_headline_states_the_finding(screen4):
    """The In-Game title states the finding, with the next-season figure."""
    title = screen4.title[0].value
    assert not title.endswith("?"), title
    assert "-0.13" in title.replace("−", "-") and "next season" in title, title


def test_screen4_no_strongest_star_and_close_game_defined(screen4):
    """0.52 against 0.49 is within noise, so no measure is starred; the page
    says what a close game is."""
    words = screen4_words(screen4)
    assert "Strongest link and most consistent" not in words
    assert "eight points or fewer" in words
