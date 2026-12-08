"""Screen 1: Market Efficiency  (design.md, section 1)

An eyebrow naming the question, the opening sentence, a "So what" card, four
headline tiles and the Game type choice, all above the fold. Then the
favorite cover rate by season against the range chance would produce, a
note on how much 2026* weighs (which also answers question 13, weeks 1 to 9
like for like), and the average miss as a line from zero. Numbers come from
metrics.favorite_cover_rate, metrics.weeks_1_9_cover_rate and
metrics.average_miss; this page only arranges them. On this page 2026 reads
"2026*", explained in a footnote.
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


def outside_chance(df: pd.DataFrame) -> pd.Series:
    """True for each season whose rate falls outside its chance range."""
    return (df["cover_rate"] < df["luck_low"]) | (df["cover_rate"] > df["luck_high"])


def row_of(df: pd.DataFrame, year: int) -> pd.Series:
    return df[df["season"] == year].iloc[0]


def with_games(df: pd.DataFrame) -> pd.DataFrame:
    """Each season's label with its game count, as "2023 (271 games)"."""
    return df.assign(row=[f"{season(y)} ({g:,} games)" for y, g in zip(df["season"], df["games"])])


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


# Everything down to the tiles is drawn after the data loads, but sits above
# the Game type choice, which has to be read first.
top = st.container()
game_types = filters.game_type(on_page=True, label=season)
engine = db.get_engine()
rates = load_cover_rates(engine, game_types)
early = load_weeks_1_9(engine, game_types)
miss = load_miss(engine, game_types).assign(label=lambda d: d["season"].map(season))

rates_out = int(outside_chance(rates).sum())
all_rate = rates["covers"].sum() / rates["games"].sum()
period = f"{metrics.ALL_SEASONS[0]} to {season(LATEST)}, {filters.games_words(game_types)}"
latest = row_of(rates, LATEST)
earlier = rates[rates["season"] < LATEST]
earlier_rate = earlier["covers"].sum() / earlier["games"].sum()  # weighted by games
earlier_span = f"{metrics.ALL_SEASONS[0]}–{str(BEFORE)[-2:]}"  # "2023–25"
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
        {"label": f"Favorites cover ({season(LATEST)})", "value": latest["cover_rate"],
         "kind": "percent", "delta": latest["cover_rate"] - earlier_rate,
         "versus": f"vs {earlier_span} avg", "pts": True, "neutral": True,
         "help": f"Favorite cover rate over the {latest['games']:,} games of {LATEST} so "
                 f"far (weeks 1 to 9), against {metrics.ALL_SEASONS[0]} to {BEFORE} "
                 f"together ({pct(earlier_rate)}, {earlier['games'].sum():,} games, "
                 "weighted by games)."},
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

# A. Favorite cover rate by season, against chance.
charts.headline(
    "Every season lands inside the chance range." if rates_out == 0
    else f"{rates_out} of {len(rates)} seasons land outside the chance range.",
    f"Share of games the favorite covered, {period}, pushes left out. Shaded band: where "
    "a 50% market would land 95% of the time with that many games; "
    f"{season(LATEST)}'s band is wider because it has fewer games.",
)
charts.show(charts.chance_dots(with_games(rates), "row", "cover_rate", "games",
                               name="Favorite cover rate"))

st.markdown(f"**How we weighted {season(LATEST)}**")
st.caption(
    f"{season(LATEST)} has {latest['games']:,} of {rates['games'].sum():,} games, so it "
    f"counts for about {latest['games'] / rates['games'].sum():.0%} of the overall cover "
    "rate, weighted by games. Its wider chance band shows it is less certain than a full "
    f"season. {weeks_1_9_sentence(early)}"
)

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
