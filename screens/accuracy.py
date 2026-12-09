"""Screen 1: Market Efficiency  (design.md, section 1)

An eyebrow naming the question, the opening sentence, a "So what" card and
three cards of headline numbers, all above the fold; Game type, Seasons and
Weeks in the sidebar, as on every screen. Then the
favorite cover rate by season against the range chance would produce, a
note on how much 2026 (wk 1–9) weighs (which also answers question 13, weeks 1 to 9
like for like), and a histogram of how far, and which way, the line missed. Numbers come from
metrics.favorite_cover_rate, metrics.weeks_1_9_cover_rate and
metrics.average_miss and metrics.line_misses; this page only arranges them. 2026 reads "2026 (wk 1–9)"
here as on every page.
"""

import pandas as pd
import streamlit as st
from streamlit.errors import StreamlitPageNotFoundError

from dashboard import charts, db, filters, metrics

LATEST, BEFORE = metrics.ALL_SEASONS[-1], metrics.ALL_SEASONS[-2]
EARLIER_SPAN = f"{metrics.ALL_SEASONS[0]}–{str(BEFORE)[-2:]}"  # "2023–25"


# Cached for ten minutes: every viewer shares one answer. The connection is
# opened on every run, outside the cache, so a missing password always shows
# its message; the leading underscore keeps the engine out of the cache key.
@st.cache_data(ttl=600)
def load_cover_rates(_engine, game_types, seasons, weeks) -> pd.DataFrame:
    return metrics.favorite_cover_rate(_engine, game_types, seasons, weeks)


@st.cache_data(ttl=600)
def load_weeks_1_9(_engine, game_types: tuple[str, ...]) -> pd.DataFrame:
    return metrics.weeks_1_9_cover_rate(_engine, game_types)


@st.cache_data(ttl=600)
def load_miss(_engine, game_types, seasons, weeks) -> pd.DataFrame:
    return metrics.average_miss(_engine, game_types, seasons, weeks)


@st.cache_data(ttl=600)
def load_line_misses(_engine, game_types, seasons, weeks) -> tuple[pd.DataFrame, float]:
    df = metrics.line_misses(_engine, game_types, seasons, weeks)
    return df, df.attrs["mean"]


def season(year: int) -> str:
    """How a season reads: the half-season is "2026 (wk 1–9)", as on every page."""
    return metrics.season_label(year)


def pct(rate: float) -> str:
    return charts.fmt(rate, "percent")


def outside_chance(df: pd.DataFrame) -> pd.Series:
    """True for each season whose rate falls outside its chance range."""
    return (df["cover_rate"] < df["luck_low"]) | (df["cover_rate"] > df["luck_high"])


def row_of(df: pd.DataFrame, year: int) -> pd.Series:
    return df[df["season"] == year].iloc[0]


def with_games(df: pd.DataFrame) -> pd.DataFrame:
    """Each season's label with its game count, as "2023 (271 games)"."""
    return df.assign(row=[f"{season(y)}<br>{g:,} games" for y, g in zip(df["season"], df["games"])])


def weeks_1_9_sentence(early: pd.DataFrame) -> str:
    """Question 13 in one sentence: the latest season over weeks 1 to 9
    against the earlier seasons over the same weeks."""
    latest = row_of(early, LATEST)["cover_rate"]
    earlier = early[early["season"] < LATEST]["cover_rate"]
    low, high = earlier.min(), earlier.max()
    place = "below" if latest < low else "above" if latest > high else "within"
    out = int(outside_chance(early).sum())
    inside = ("every season is inside its chance range" if out == 0
              else f"{out} of {len(early)} seasons fall outside their chance range")
    return (f"Compared like for like over weeks 1–9, {season(LATEST)} ({pct(latest)}) sits "
            f"{place} {metrics.ALL_SEASONS[0]}–{BEFORE} ({pct(low)} to {pct(high)}), and {inside}.")


game_types, seasons, weeks, span = filters.all_three()  # the sidebar, as on every screen
filters.not_applied(f"The “{season(LATEST)}, like for like” card always compares weeks 1 to 9 "
                    "of every season.")
engine = db.get_engine()
rates = load_cover_rates(engine, game_types, seasons, weeks)
early = load_weeks_1_9(engine, game_types)  # every season, weeks 1 to 9: the like-for-like card
miss = load_miss(engine, game_types, seasons, weeks)
misses, mean_miss = load_line_misses(engine, game_types, seasons, weeks)
if rates.empty:
    charts.nothing_to_show()
    st.stop()

rates_out = int(outside_chance(rates).sum())
all_rate = rates["covers"].sum() / rates["games"].sum()
period = f"{span}, {filters.games_words(game_types)}"
# Like for like: 2026 over weeks 1 to 9 against the same weeks of 2023 to 2025.
early_latest = row_of(early, LATEST)
early_before = early[early["season"] < LATEST]
early_before_rate = early_before["covers"].sum() / early_before["games"].sum()  # weighted by games
overall_miss = (miss["average_miss"] * miss["games"]).sum() / miss["games"].sum()
# Like for like: the latest season's miss against the same weeks (1 to 9) of
# the season before, within the weeks chosen.
early_weeks = (weeks[0], min(weeks[1], 9))
early_miss = (load_miss(engine, game_types, (BEFORE, LATEST), early_weeks)
              if early_weeks[0] <= early_weeks[1] else miss.iloc[0:0])
latest_miss = row_of(early_miss, LATEST) if LATEST in set(early_miss["season"]) & set(seasons) else None
before_miss = row_of(early_miss, BEFORE) if BEFORE in set(early_miss["season"]) else None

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

miss_tiles = [{
    "label": "Average miss (pts)", "value": overall_miss, "kind": "points",
    "help": f"Average gap, in points, between the betting line and the final margin, "
            f"{period}, pushes included.",
}]
if latest_miss is not None and before_miss is not None:
    miss_tiles.append({
        "label": f"Avg miss, {season(LATEST)} (pts)", "value": latest_miss["average_miss"],
        "kind": "points", "delta": latest_miss["average_miss"] - before_miss["average_miss"],
        "versus": f"vs {BEFORE} wk 1–9", "pts": True, "neutral": True,
        "help": f"Average miss in {season(LATEST)} against weeks 1 to 9 of {BEFORE}, the "
                "same stretch of the season.",
    })
charts.kpi_cards([
    ("Favorites cover", [
        {"label": "Favorites cover", "value": all_rate, "kind": "percent",
         "delta": all_rate - 0.5, "versus": "vs 50%", "pts": True, "neutral": True,
         "help": f"Share of all {rates['games'].sum():,} games, {period}, in which the "
                 "betting favorite covered the spread (pushes left out), against the 50% "
                 "a perfectly priced line would give."},
        {"label": "Seasons outside chance range", "value": rates_out, "of": len(rates),
         "kind": "count", "good": rates_out == 0,
         "help": "Seasons whose favorite cover rate falls outside the range a 50% market "
                 "would land in 95% of the time with that many games."},
    ], f"{rates['games'].sum():,} games, {period}."),
    (f"{season(LATEST)}, like for like", [
        {"label": f"Favorites cover, {season(LATEST)}", "value": early_latest["cover_rate"],
         "kind": "percent", "delta": early_latest["cover_rate"] - early_before_rate,
         "versus": f"vs {EARLIER_SPAN} wk 1–9", "pts": True, "neutral": True,
         "help": f"Favorite cover rate over the {early_latest['games']:,} games of "
                 f"{season(LATEST)}, against weeks 1 to 9 of {metrics.ALL_SEASONS[0]} to "
                 f"{BEFORE} together ({pct(early_before_rate)}, "
                 f"{early_before['games'].sum():,} games, weighted by games)."},
    ], "Half a season is compared only with the same nine weeks of earlier seasons."),
    ("How far lines miss", miss_tiles,
     "A big miss with no lean means noisy games, not a biased line."),
])

# A. Favorite cover rate by season, against chance.
charts.headline(
    "Every season lands inside the chance range." if rates_out == 0
    else f"{rates_out} of {len(rates)} seasons land outside the chance range.",
    f"Share of games the favorite covered, {period}, pushes left out. Shaded band: where "
    "a 50% market would land 95% of the time with that many games; a season with fewer "
    "games has a wider band. Hover a season for its counts.",
)
charts.show(charts.chance_dots(with_games(rates), "row", "cover_rate", "games",
                               name="Favorite cover rate"))

if LATEST in seasons:
    latest = row_of(rates, LATEST)
    st.markdown(f"**How we weighted {season(LATEST)}**")
    st.caption(
        f"{season(LATEST)} has {latest['games']:,} of {rates['games'].sum():,} games, so it "
        f"counts for about {latest['games'] / rates['games'].sum():.0%} of the overall cover "
        "rate, weighted by games. Its wider chance band shows it is less certain than a full "
        f"season. {weeks_1_9_sentence(early)}"
    )

# B. Which way the line misses.
lean = "the favorite's side" if mean_miss > 0 else "the underdog's side"
charts.headline(
    f"Lines miss by about {round(overall_miss)} points a game, but not in a consistent direction"
    if abs(mean_miss) < 1 else
    f"Lines miss by about {round(overall_miss)} points a game, leaning {abs(mean_miss):.1f} toward {lean}",
    f"The favorite's final margin minus the spread, every game with a favorite, {period}, in "
    "2-point bins. Right of the dashed line the favorite beat the line; left, the underdog "
    f"did. The bars sit about evenly either side of 0 (average {mean_miss:+.1f} points).",
)
charts.show(charts.histogram(misses, "bin_start", "games", 2,
                             "Favorite's margin minus the spread (points)", mean=mean_miss))
st.caption("Average miss by season: " + " · ".join(
    f"{season(y)}: {m:.2f}" for y, m in zip(miss["season"], miss["average_miss"])) + " points.")

try:
    st.page_link("screens/situations.py", label="Next: Where does the market get it wrong? →")
except StreamlitPageNotFoundError:
    pass  # The page was run on its own (as the tests run it): no other pages to link to.
