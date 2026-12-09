"""Opportunities for Bettors: the funnel of every angle, and Build Your Own
Angle. Reconciled with the six situations and with independent SQL."""

import json

import pytest
from streamlit.testing.v1 import AppTest

from dashboard import charts, metrics
from tests.conftest import scalar
from test_app import SCREEN2

SIDES_SQL = """
SELECT count(*) FILTER (WHERE m > 0), count(*) FROM (
  SELECT {margin} AS m FROM game
  WHERE result IS NOT NULL AND spread_line IS NOT NULL AND {where}
) s WHERE m <> 0
"""


@pytest.fixture(scope="module")
def counts(engine):
    return metrics.angle_counts(engine)


def test_angles_match_the_six_situations(engine, counts):
    """Each of the six situations is an angle, with the same record."""
    sit = metrics.situation_cover_rate(engine)
    sit = sit[sit["season"].isna()].set_index("situation")
    same = {
        "Home team": {"venue": "home"},
        "Team on shorter rest": {"rest": "less"},
        "Underdog in division games": {"favored": "underdog", "division": "division"},
        "Underdog in non-division games": {"favored": "underdog", "division": "non-division"},
        "Home team indoors": {"venue": "home", "roof": "indoors"},
        "Home team outdoors": {"venue": "home", "roof": "outdoors"},
    }
    for name, pick in same.items():
        overall = metrics.angle_rate(counts, **pick).iloc[-1]
        assert (overall["covers"], overall["games"]) == (sit.loc[name, "covers"], sit.loc[name, "games"]), name


def test_angle_rate_matches_independent_sql(engine, counts):
    """Away favorites indoors on more rest, spread 3 to 7: cover rate and
    games equal independent SQL; the luck range is 50% +/- 1.96 sqrt(.25/n)."""
    covers, games = (scalar(engine, SIDES_SQL.format(
        margin="spread_line - result",
        where="location = 'Home' AND spread_line < 0 AND roof IN ('dome', 'closed') "
              "AND away_rest > home_rest AND abs(spread_line) BETWEEN 3 AND 7").replace(
        "count(*) FILTER (WHERE m > 0), count(*)", col)) for col in ("count(*) FILTER (WHERE m > 0)", "count(*)"))
    got = metrics.angle_rate(counts, venue="away", favored="favorite", roof="indoors",
                             rest="more", line=(3, 7))
    overall = got.iloc[-1]
    assert overall["season_label"] == "All seasons"
    assert (overall["covers"], overall["games"]) == (covers, games)
    assert overall["luck_high"] == pytest.approx(0.5 + 1.96 * (0.25 / games) ** 0.5)
    assert got.iloc[:-1]["games"].sum() == games  # the season rows add up


def test_funnel_has_one_dot_per_angle_without_mirrors(counts):
    """One row per angle of up to three traits, 10+ games; an angle and its
    mirror (home favorites / away underdogs) appear once, and no angle is
    only game-level (division or roof alone sits at exactly 50%)."""
    f = metrics.funnel_angles(counts)
    assert f["games"].min() >= 10 and f["angle"].is_unique
    assert not ({"Home favorites", "Away underdogs"} <= set(f["angle"]))
    assert "Underdogs in division games" in set(f["angle"])
    assert "Underdogs in division games on shorter rest" in set(f["angle"])
    assert not f["angle"].str.fullmatch(r"Teams( in (non-)?division games)?( (indoors|outdoors))?").any()
    assert set(f["depth"]) == {1, 2, 3}
    outside = ((f["cover_rate"] < f["luck_low"]) | (f["cover_rate"] > f["luck_high"]))
    assert f["outside"].equals(outside)


@pytest.fixture(scope="module")
def screen2(engine):
    at = AppTest.from_file(str(SCREEN2), default_timeout=90).run()
    assert not at.exception, [e.value for e in at.exception]
    return at


def funnel_spec(at: AppTest) -> dict:
    for c in at.get("plotly_chart"):
        spec = json.loads(c.proto.spec)
        if spec["layout"].get("meta", {}).get("chart") == "funnel":
            return spec
    raise AssertionError("no funnel chart")


def test_screen2_funnel_chart(screen2, counts):
    """The funnel: one dot per angle at (games, cover rate), the luck funnel
    shaded, hover with record and luck range; the headline counts the angles
    outside their range against the 1 in 20 chance alone produces."""
    f = metrics.funnel_angles(counts)
    spec = funnel_spec(screen2)
    dots = [t for t in spec["data"] if t.get("mode") == "markers"]
    assert len(dots) >= 1 and sum(len(t["customdata"]) for t in dots) == len(f)
    band = [t for t in spec["data"] if t.get("fill")]
    assert band, "the luck funnel is shaded"
    assert "luck range" in dots[0]["hovertemplate"].lower()
    words = " ".join(s.value for s in screen2.subheader)
    assert f"{int(f['outside'].sum())} of {len(f)} angles" in words, words


def test_screen2_explorer_tests_an_angle(engine, counts):
    """Build your own angle: picking underdogs in division games shows the
    same rate as the situation, a season split, and the angle counter."""
    at = AppTest.from_file(str(SCREEN2), default_timeout=90).run()
    at.segmented_control(key="angle_favored").set_value("Underdog").run()
    at.segmented_control(key="angle_division").set_value("Division").run()
    want = metrics.angle_rate(counts, favored="underdog", division="division").iloc[-1]
    tile = [m for m in at.metric if m.label == "Angle cover rate"][0]
    assert tile.value == charts.fmt(want["cover_rate"], "percent")
    assert any("2023" in d.value.columns or "Season" in d.value.columns for d in at.dataframe)
    counter = " ".join(c.value for c in at.caption)
    assert "tested 2 angles" in counter and "1 in 20" in counter, counter
