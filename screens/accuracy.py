"""Screen 1: Market Efficiency  (design.md, section 1)

An eyebrow naming the question, the opening sentence, a "So what" card, four
headline tiles and the Game type choice, all above the fold. Then one chart
with a row per season, the full-season and weeks 1 to 9 favorite cover rates
against the range chance would produce, and the average miss as a line from
zero. Numbers come from metrics.favorite_cover_rate,
metrics.weeks_1_9_cover_rate and metrics.average_miss; this page only
arranges them. On this page 2026 reads "2026*", explained in a footnote.
"""

import pandas as pd
import streamlit as st
from streamlit.errors import StreamlitPageNotFoundError

from dashboard import charts, db, filters, metrics

# Nothing sits in the sidebar here: Game type is on the page.
st.set_page_config(initial_sidebar_state="collapsed")

LATEST, BEFORE = metrics.ALL_SEASONS[-1], metrics.ALL_SEASONS[-2]
FOOTNOTE = f"*{LATEST} = weeks 1–9 only, all regular season."


# Cached for ten minutes: every viewer shares one answer. The connection is
# opened on every run, outside the cache, so a missing password always shows
# its message; the leading underscore keeps the engine out of the cache key.
@st.cache_data(ttl=600)
def load_cover_rates(_engine, game_types: tuple[str, ...]) -> pd.DataFrame:
    return metrics.favorite_cover_rate(_engine, game_types)


@st.cache_data(ttl=600)
def load_weeks_1_9(_engine, game_types: tuple[str, ...]) -> pd.DataFrame:
    return metrics.weeks_1_9_cover_rate(_engine, game_types)


@st.cache_data(ttl=600)
def load_miss(_engine, game_types: tuple[str, ...]) -> pd.DataFrame:
    return metrics.average_miss(_engine, game_types)


def season(year: int) -> str:
    """How a season reads on this page: the half-season is "2026*"."""
    return f"{year}*" if year == LATEST else str(year)


def pct(rate: float) -> str:
    return charts.fmt(rate, "percent")


def pts(miss: float) -> str:
    return charts.fmt(miss, "points")


def outside_chance(df: pd.DataFrame) -> pd.Series:
    """True for each season whose rate falls outside its chance range."""
    return (df["cover_rate"] < df["luck_low"]) | (df["cover_rate"] > df["luck_high"])


def row_of(df: pd.DataFrame, year: int) -> pd.Series:
    return df[df["season"] == year].iloc[0]


def season_rows(rates: pd.DataFrame, early: pd.DataFrame) -> pd.DataFrame:
    """One row per season with both rates, labeled with the games behind
    each: "2023 (271 games; 128 in wks 1–9)", or "2026* (130 games)" when
    the two are the same games."""
    both = rates.merge(early, on="season", suffixes=("", "_early"))
    both["row"] = [
        f"{season(y)} ({g:,} games)" if g == e else f"{season(y)} ({g:,} games; {e:,} in wks 1–9)"
        for y, g, e in zip(both["season"], both["games"], both["games_early"])
    ]
    return both


# Everything down to the tiles is drawn after the data loads, but sits above
# the Game type choice, which has to be read first.
top = st.container()
game_types = filters.game_type(on_page=True, label=season)
engine = db.get_engine()
rates = load_cover_rates(engine, game_types)
early = load_weeks_1_9(engine, game_types)
miss = load_miss(engine, game_types).assign(label=lambda d: d["season"].map(season))

rates_out = int(outside_chance(rates).sum())
early_out = int(outside_chance(early).sum())
all_rate = rates["covers"].sum() / rates["games"].sum()
period = f"{metrics.ALL_SEASONS[0]} to {season(LATEST)}, {filters.games_words(game_types)}"
latest_early, before_early = row_of(early, LATEST), row_of(early, BEFORE)
latest_miss, before_miss = row_of(miss, LATEST), row_of(miss, BEFORE)

with top:
    charts.eyebrow("QUESTION 1 · How well does the betting market predict games?")
    if rates_out == 0:
        charts.takeaway("No season's favorite cover rate is further from 50% than chance explains.")
        charts.takeaway_card(
            "<b>So what:</b> Favorites cover about half the time every season. The market "
            "isn't systematically wrong about favorites, so there's no edge here to sell."
        )
    else:
        charts.takeaway(
            f"{rates_out} of {len(rates)} seasons' favorite cover rates are further "
            "from 50% than chance explains."
        )
        charts.takeaway_card(
            "<b>So what:</b> At least one season's favorites covered more or less often "
            "than chance explains. Look closer before ruling out an edge."
        )
    charts.kpi_row([
        {"label": "Favorites cover (all seasons)", "value": all_rate, "kind": "percent",
         "delta": all_rate - 0.5, "versus": "vs 50%", "pts": True, "neutral": True,
         "help": f"Share of all {rates['games'].sum():,} games, {period}, in which the "
                 "betting favorite covered the spread (pushes left out), against the 50% "
                 "a perfectly priced line would give."},
        {"label": f"Favorites cover ({season(LATEST)})", "value": latest_early["cover_rate"],
         "kind": "percent", "delta": latest_early["cover_rate"] - before_early["cover_rate"],
         "versus": f"vs {BEFORE} wks 1–9", "pts": True, "neutral": True,
         "help": f"Favorite cover rate over weeks 1 to 9 of {LATEST} "
                 f"({latest_early['games']:,} games), against weeks 1 to 9 of {BEFORE}, "
                 "so the half-season is compared like with like."},
        {"label": f"Avg miss, {season(LATEST)} (pts)", "value": latest_miss["average_miss"],
         "kind": "points", "delta": latest_miss["average_miss"] - before_miss["average_miss"],
         "versus": f"vs {BEFORE}", "pts": True, "neutral": True,
         "help": f"Average gap, in points, between the betting line and the final margin "
                 f"in {LATEST} (weeks 1 to 9), against all of {BEFORE}; pushes included."},
        {"label": "Seasons outside chance range", "value": rates_out, "of": len(rates),
         "kind": "count", "good": rates_out == 0,
         "help": "Seasons whose favorite cover rate falls outside the range a 50% market "
                 "would land in 95% of the time with that many games."},
    ])

# A. Full season and weeks 1 to 9 together, one row per season.
if rates_out == 0 and early_out == 0:
    range_headline = "Every season lands inside the chance range, even comparing only weeks 1–9."
else:
    range_headline = (
        f"{rates_out} of {len(rates)} full seasons and {early_out} of {len(early)} "
        "weeks 1–9 stretches land outside the chance range."
    )
charts.headline(
    range_headline,
    f"Share of games the favorite covered, {period}, pushes left out; weeks 1–9 is the "
    f"apples-to-apples comparison for {season(LATEST)}, and {season(LATEST)}'s band is "
    "wider because it has fewer games (the thin green line is the weeks 1–9 dot's own "
    "chance range).",
)
charts.show(charts.dot_pair_range(
    season_rows(rates, early), "row", "cover_rate", "games", "cover_rate_early", "games_early",
))

# B. Average miss.
typical = round(float(miss["average_miss"].mean()))
miss_headline = f"Lines miss by about {typical} points a game"
miss_headline += (", but not in any consistent direction." if rates_out == 0 else ".")
charts.headline(
    miss_headline,
    "Average gap, in points, between the betting line and the final margin, "
    f"{period}, pushes included; scale starts at zero. A big average miss with a ~50% "
    "cover rate means games are noisy, not that the line is biased.",
)
charts.show(charts.trend_line(
    miss, "label", "average_miss", kind="points", from_zero=True, label_all=True, height=160,
))

st.caption(FOOTNOTE)
try:
    st.page_link("screens/situations.py", label="Next: Where does the market get it wrong? →")
except StreamlitPageNotFoundError:
    pass  # The page was run on its own (as the tests run it): no other pages to link to.
