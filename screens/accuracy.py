"""Screen 1: How accurate is the market?  (design.md, section 1)

Four headline tiles, then (A) favorite cover rate by season and (B) the
weeks 1 to 9 rate, each as a dot over its luck range, and (C) the average
miss as a line from zero. Numbers come from metrics.favorite_cover_rate,
metrics.weeks_1_9_cover_rate and metrics.average_miss; this page only
arranges them. The Game type filter in the sidebar narrows all three.
"""

import pandas as pd
import streamlit as st

from dashboard import charts, db, filters, metrics

LATEST, BEFORE = metrics.ALL_SEASONS[-1], metrics.ALL_SEASONS[-2]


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


def pct(rate: float) -> str:
    return charts.fmt(rate, "percent")


def pts(miss: float) -> str:
    return charts.fmt(miss, "points")


def outside_luck(df: pd.DataFrame) -> pd.Series:
    """True for each season whose rate falls outside its luck range."""
    return (df["cover_rate"] < df["luck_low"]) | (df["cover_rate"] > df["luck_high"])


def with_games(df: pd.DataFrame) -> pd.DataFrame:
    """Each season's label with its game count, as "2023 (271 games)"."""
    return df.assign(row=[f"{lab} ({g:,} games)" for lab, g in zip(df["label"], df["games"])])


def luck_words(outside: int) -> str:
    return "all within luck" if outside == 0 else f"{outside} outside luck"


def row_of(df: pd.DataFrame, season: int) -> pd.Series:
    return df[df["season"] == season].iloc[0]


game_types = filters.game_type()  # first in the sidebar; every loader takes it
engine = db.get_engine()
rates = load_cover_rates(engine, game_types)
early = load_weeks_1_9(engine, game_types)
miss = load_miss(engine, game_types)

rates_out = outside_luck(rates)
early_out = outside_luck(early)
all_rate = rates["covers"].sum() / rates["games"].sum()
latest_label = metrics.season_label(LATEST)
period = f"{metrics.ALL_SEASONS[0]} to {latest_label}, {filters.games_words(game_types)}"

if not rates_out.any():
    charts.takeaway("No season's favorite cover rate is further from 50% than luck explains.")
else:
    charts.takeaway(
        f"{rates_out.sum()} of {len(rates)} seasons' favorite cover rates are further "
        "from 50% than luck explains."
    )

latest_early, before_early = row_of(early, LATEST), row_of(early, BEFORE)
latest_miss, before_miss = row_of(miss, LATEST), row_of(miss, BEFORE)
charts.kpi_row([
    {"label": "Favorite cover rate, all seasons", "value": all_rate, "kind": "percent",
     "delta": all_rate - 0.5, "versus": f"vs 50% ({rates['games'].sum():,} games)",
     "neutral": True},
    {"label": f"Favorite cover rate, {latest_label}", "value": latest_early["cover_rate"],
     "kind": "percent",
     "delta": latest_early["cover_rate"] - before_early["cover_rate"],
     "versus": f"vs {metrics.season_label(BEFORE)} wks 1-9", "neutral": True},
    {"label": f"{latest_label} average miss", "value": latest_miss["average_miss"],
     "kind": "points", "delta": latest_miss["average_miss"] - before_miss["average_miss"],
     "versus": f"vs {metrics.season_label(BEFORE)}", "neutral": True},
    {"label": "Outside luck range", "value": int(rates_out.sum()), "of": len(rates),
     "kind": "count"},
])

# A. Favorite cover rate by season.
charts.headline(
    f"Favorites covered {pct(rates['cover_rate'].min())} to {pct(rates['cover_rate'].max())} "
    f"by season, {luck_words(int(rates_out.sum()))}",
    f"Share of games in which the betting favorite covered the spread, {period}, "
    "pushes left out. Shaded bar: the luck range, where a 50% market would land 95% of "
    "the time with that many games. Each label gives the season's games.",
)
charts.show(charts.dot_range(with_games(rates), "row", "cover_rate", "games"))

# B. Weeks 1 to 9 only, so 2026 is compared like with like.
early_rows = with_games(early)
latest_row = early_rows[early_rows["season"] == LATEST]["row"].iloc[0]
rank = early["cover_rate"].rank(method="min")
place = ("lowest" if rank[early["season"] == LATEST].iloc[0] == 1
         else "highest" if rank[early["season"] == LATEST].iloc[0] == rank.max() else "at")
inside = "still within luck" if not early_out[early["season"] == LATEST].iloc[0] else "outside luck"
charts.headline(
    f"Over weeks 1-9, {latest_label} is {place} {'at ' if place != 'at' else ''}"
    f"{pct(latest_early['cover_rate'])}, {inside}",
    "Favorite cover rate over weeks 1 to 9 of each season only, the stretch "
    f"{latest_label} has played (all regular season). Pushes left out; each label "
    "gives the games.",
)
charts.show(charts.dot_range(early_rows, "row", "cover_rate", "games", highlight=[latest_row]))

# C. Average miss.
first_miss = miss.iloc[0]
move = "edged down" if latest_miss["average_miss"] < first_miss["average_miss"] else "rose"
charts.headline(
    f"The market's average miss {move} from {pts(first_miss['average_miss'])} to "
    f"{pts(latest_miss['average_miss'])} points",
    "Average gap, in points, between the betting line and the final margin, "
    f"{period}, pushes included. Scale starts at zero.",
)
charts.show(charts.trend_line(miss, "label", "average_miss", kind="points", from_zero=True))
