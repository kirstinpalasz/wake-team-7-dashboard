"""In-Game Insights: its cards, the interactive scatter and the carry-over chart."""

import json

import pytest
from conftest import scalar
from test_app import GAME_TYPE_CHOICES, SCREEN4, pick_game_type, screen4_words, values
from test_metrics import ON_FIELD_SQL, independent_link
from streamlit.testing.v1 import AppTest

from dashboard import metrics

# On-screen choice -> its column in the independent SQL, and its metrics column.
CHOICES = {
    "Per-play efficiency": ("net_epa", "net_epa_per_play"),
    "Turnover margin": ("turnover_margin", "turnover_margin_per_game"),
    "Close-game win rate": ("close_win_rate", "close_game_win_rate"),
}


def open_page() -> AppTest:
    at = AppTest.from_file(str(SCREEN4), default_timeout=60).run()
    assert not at.exception, [e.value for e in at.exception]
    return at


def chart(at: AppTest, n: int) -> dict:
    return json.loads(at.get("plotly_chart")[n].proto.spec)


def dots(spec: dict) -> list[dict]:
    return [t for t in spec["data"] if t["type"] == "scatter" and t["mode"].startswith("markers")]


def trend(spec: dict) -> list[dict]:
    return [t for t in spec["data"] if t.get("mode") == "lines"]


def level_lines(spec: dict) -> list[float]:
    return [s["y0"] for s in spec["layout"].get("shapes", []) if s["y0"] == s["y1"]]


def statistic(at: AppTest) -> str:
    return [m for m in at.metric if m.label == "Correlation with cover rate"][0].value


@pytest.mark.parametrize("choice", CHOICES)
def test_scatter_follows_the_measure(engine, choice):
    """One scatter; its dots, statistic and trend line match independent SQL."""
    column = CHOICES[choice][0]
    at = open_page()
    at.radio(key="measure").set_value(choice).run()
    assert not at.exception, [e.value for e in at.exception]
    spec = chart(at, 0)
    assert sum(len(values(t["x"])) for t in dots(spec)) == 128
    expected, _ = independent_link(engine, column)
    assert statistic(at) == f"{expected:.2f}"
    assert any(f"({expected:.2f})" in s.value for s in at.subheader)
    slope, intercept = [
        float(scalar(engine, ON_FIELD_SQL + f"SELECT {f}(rate, {column}) FROM team_seasons"))
        for f in ("regr_slope", "regr_intercept")
    ]
    line = trend(spec)[0]
    for x, y in zip(values(line["x"]), values(line["y"])):
        assert y == pytest.approx(intercept + slope * x)


def test_scatter_has_a_50_line_and_optional_trend(engine):
    at = open_page()
    assert 0.5 in level_lines(chart(at, 0))
    assert len(trend(chart(at, 0))) == 1
    at.toggle(key="trend").set_value(False).run()
    assert trend(chart(at, 0)) == []


def test_scatter_highlights_one_team_and_keeps_the_rest(engine):
    at = open_page()
    before = statistic(at)
    at.selectbox(key="team").set_value("DET").run()
    assert not at.exception, [e.value for e in at.exception]
    *rest, team = dots(chart(at, 0))  # the rest (full, then pale thin samples), then DET
    assert sum(len(values(r["x"])) for r in rest) == 124 and len(values(team["x"])) == 4
    assert all(who.startswith("DET, ") for who in team["hovertext"])
    assert all(r["marker"]["color"] != team["marker"]["color"] for r in rest)
    assert statistic(at) == before, "highlighting a team leaves the statistic alone"


@pytest.mark.parametrize("games", GAME_TYPE_CHOICES)
def test_carry_over_chart_matches_the_calculation(engine, games):
    """Three lines over three season pairs, a line at 0.20, every value the
    metric function's own, under either Game type."""
    at = pick_game_type(SCREEN4, games)
    spec = chart(at, 1)
    assert 0.2 in level_lines(spec)
    carried = metrics.on_field_carry_over(engine, metrics.game_types_for(games))
    assert [t["name"] for t in spec["data"]] == [label for _, label in metrics.ON_FIELD_MEASURES]
    for line in spec["data"]:
        expected = carried[carried["label"] == line["name"]]["correlation"]
        assert values(line["y"]) == pytest.approx(list(expected))
        assert "wk 1–9" in line["x"][-1]


def test_every_statistic_follows_game_type(engine):
    at = pick_game_type(SCREEN4, "Regular season only")
    links = metrics.cover_rate_links(engine, ("REG",)).set_index("measure")["correlation"]
    cards = [m.value for m in at.metric if m.label.endswith(" link")]
    assert cards == [f"{c:.2f}" for c in links]
    for choice, (_, column) in CHOICES.items():
        at.radio(key="measure").set_value(choice).run()
        assert statistic(at) == f"{links[column]:.2f}"


def test_exact_values_stay_in_an_expander(engine):
    at = open_page()
    assert len(at.expander) == 1 and len(at.expander[0].dataframe) == 1


def test_page_separates_correlation_from_prediction(engine):
    words = screen4_words(open_page())
    assert "same-season" in words.lower()
    # Since #65 the page runs the predictive test (next season) and reports it,
    # rather than saying it was not tested (test change approved by Joey).
    assert "next-season test" in words
    assert "does not justify launching the paid report today" in words



def test_next_season_toggle_reconciles(engine):
    """Next season: each dot pairs a team's measure with its cover rate the
    season after; the correlation shown equals one computed here from the
    metric function's rows."""
    at = open_page()
    at.radio(key="when").set_value("Next season").run()
    assert not at.exception, [e.value for e in at.exception]
    df = metrics.team_on_field_by_season(engine)
    later = df[["team", "season", "cover_rate"]].assign(season=lambda d: d["season"] - 1)
    both = df.drop(columns="cover_rate").merge(later, on=["team", "season"])
    r = both["cover_rate"].corr(both["net_epa_per_play"])
    shown = [m for m in at.metric if m.label == "Correlation with cover rate next season"]
    assert len(shown) == 1 and shown[0].value == f"{r:.2f}".replace("-", "−") or         shown[0].value == f"{r:.2f}"
    assert sum(len(values(t["x"])) for t in dots(chart(at, 0))) == len(both)


def test_scatter_tooltip_gives_games_and_rank(engine):
    """Every dot's tooltip adds its games and its rank that season."""
    at = open_page()
    for t in dots(chart(at, 0)):
        for data in t["customdata"]:
            assert " games · rank " in data[1], data


def test_implication_reports_the_next_season_test(engine):
    """The launch box no longer says the predictive test was not run: it
    gives efficiency's link with next season's cover rate (computed here
    from the metric function's rows) and says it is no betting edge."""
    at = open_page()
    df = metrics.team_on_field_by_season(engine)
    later = df[["team", "season", "cover_rate"]].assign(season=lambda d: d["season"] - 1)
    both = df.drop(columns="cover_rate").merge(later, on=["team", "season"])
    r = f"{both['cover_rate'].corr(both['net_epa_per_play']):.2f}"
    text = " ".join(m.value for m in at.markdown)
    assert "We have not tested" not in text
    assert "**What the next-season test shows:**" in text
    assert (r in text or r.replace("-", "−") in text), (r, text)
    assert f"{len(both)} team-seasons" in text
