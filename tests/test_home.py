"""The homepage: its order, its evidence cards and buttons, and Make the Call."""

import json

import pytest
from test_app import open_app
from test_metrics import independent_link


@pytest.fixture(scope="module")
def home(engine):
    at = open_app()
    assert not at.exception, [e.value for e in at.exception]
    return at


def test_home_sections_in_order(home):
    assert [t.value for t in home.title] == ["Beat the Line"]
    headers = [h.value for h in home.header]
    assert headers[0].startswith("Don't launch")
    assert headers[1:] == ["Review the Play", "Make the Call", "The Original Playbook"]
    assert any("After further review" in m.value for m in home.markdown)


def test_home_links_to_the_brief(home):
    """The link near the top points at the brief's own heading."""
    anchor = [h.anchor for h in home.header if h.value == "The Original Playbook"][0]
    assert any(f"[View Stakeholder Brief ↓](#{anchor})" in m.value for m in home.markdown)
    assert len(home.expander) == 0, "the brief is never collapsed"


def test_home_efficiency_link_matches_sql(engine, home):
    expected, _ = independent_link(engine, "net_epa")
    assert [m.value for m in home.metric][3] == f"{expected:.2f}"


@pytest.mark.parametrize("button, opens", [
    ("Explore Market Efficiencies", "Favorites cover"),
    ("Explore Betting Opportunities", "Home team cover rate"),
    ("Explore Team Performance", "Carry-over, latest pair"),
    ("Explore In-Game Insights", "Efficiency link"),
])
def test_home_buttons_open_their_pages(engine, button, opens):
    at = open_app()
    [b for b in at.button if b.label == button][0].click().run()
    assert not at.exception, [e.value for e in at.exception]
    assert opens in [m.label for m in at.metric]


@pytest.mark.parametrize("rate, games, verdict, low, high", [
    # 1.96 x sqrt(0.25 / 130) = 8.6 points; over 400 games, 4.9 points.
    (55.0, 130, "Within the luck range", "41.4%", "58.6%"),
    (55.0, 400, "Outside the luck range", "45.1%", "54.9%"),
    (45.0, 400, "Outside the luck range", "45.1%", "54.9%"),
    (50.0, 1000, "Within the luck range", "46.9%", "53.1%"),
])
def test_make_the_call_uses_the_luck_range(engine, rate, games, verdict, low, high):
    at = open_app()
    at.slider(key="call_rate").set_value(rate)
    at.slider(key="call_games").set_value(games).run()
    assert not at.exception, [e.value for e in at.exception]
    words = [m.value for m in at.markdown if "the luck range" in m.value and "95%" in m.value]
    assert len(words) == 1
    assert verdict in words[0] and low in words[0] and high in words[0]
    # The shaded band on the chart is the same range the words give.
    bar = [t for t in json.loads(at.get("plotly_chart")[0].proto.spec)["data"]
           if t["type"] == "bar"][0]
    assert f"{bar['customdata'][0][0]:.1%}" == low
    assert f"{bar['customdata'][0][1]:.1%}" == high


def test_make_the_call_says_it_is_illustrative(home):
    assert any("Illustrative" in c.value and "not a prediction" in c.value for c in home.caption)


def test_home_says_how_2026_was_handled_and_that_the_ruling_holds_without_it(home, engine):
    """Under the ruling: how 2026 (wk 1–9) was weighted, and the ruling
    re-run with 2026 left out, its seasons outside the luck range counted
    here by independent SQL."""
    from tests.conftest import scalar
    text = " ".join(m.value for m in home.markdown)
    assert "How we handled 2026 (wk 1–9)" in text
    assert "about 13%" in text
    outside = 0
    for season in (2023, 2024, 2025):
        games, covers = (scalar(engine, f"SELECT count(*) FILTER (WHERE {w}) FROM game WHERE season = :s "
                                "AND result IS NOT NULL AND spread_line IS NOT NULL AND result <> spread_line",
                                {"s": season})
                         for w in ("true", "(spread_line > 0 AND result > spread_line) OR "
                                           "(spread_line < 0 AND result < spread_line)"))
        half = 1.96 * (0.25 / games) ** 0.5
        outside += not (0.5 - half <= covers / games <= 0.5 + half)
    assert f"With 2026 left out: {outside} of 3 seasons" in text, text
    assert "The ruling does not depend on how 2026 is weighted." in text


def test_home_in_game_card_gives_the_next_season_test(home):
    """Card 4 says efficiency did not predict next season's covers (-0.13)."""
    text = " ".join(m.value for m in home.markdown).replace("−", "-")
    assert "-0.13" in text and "next season" in text
    assert "carries over more consistently" not in text
