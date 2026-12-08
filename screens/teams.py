"""Screen 3: Which teams beat the market?  (design.md, section 3)

Shows the five teams that covered most and least often, every team's cover
rate in every season, and whether beating the line carries over from one
season to the next. Numbers come from metrics.team_cover_rate,
metrics.team_cover_rate_by_season, metrics.team_cover_carry_over and
metrics.top_eight_hold; this page only arranges them.
"""

import pandas as pd
import streamlit as st

from dashboard import charts, db, filters, metrics

RANKED = 5  # teams in each of the best and worst charts
# A carry-over below this, either way, reads as "near zero": 0.2 is the
# usual line below which a correlation counts as a weak link at most.
NEAR_ZERO = 0.2


# Cached for ten minutes: every viewer shares one answer.
@st.cache_data(ttl=600)
def load_teams(
    game_types: tuple[str, ...], seasons: tuple[int, ...] = metrics.ALL_SEASONS
) -> pd.DataFrame:
    return metrics.team_cover_rate(db.get_engine(), game_types, seasons)


@st.cache_data(ttl=600)
def load_by_season(game_types: tuple[str, ...]) -> pd.DataFrame:
    return metrics.team_cover_rate_by_season(db.get_engine(), game_types)


def choose_seasons() -> tuple[tuple[int, ...], str]:
    """The Seasons filter (all selected by default) and how the chosen span
    reads in a caption. Stops the page if no season is chosen."""
    chosen = st.sidebar.multiselect(
        "Seasons", list(metrics.ALL_SEASONS), default=list(metrics.ALL_SEASONS),
        format_func=metrics.season_label,
    )
    if not chosen:
        st.info("Choose at least one season under Seasons in the sidebar.")
        st.stop()
    chosen = tuple(sorted(chosen))
    if chosen == metrics.ALL_SEASONS:
        return chosen, "all seasons 2023 to 2026 (through week 9)"
    return chosen, "seasons " + ", ".join(metrics.season_label(s) for s in chosen)


def lasting_by_pair(by_season: pd.DataFrame) -> pd.DataFrame:
    """One row per pair of seasons: carry-over and top-eight hold together,
    both worked out from the one by-season table (no further queries)."""
    hold = metrics.top_eight_hold(db.get_engine(), by_season=by_season)
    hold = hold[["pair_label", "top_teams", "held"]]
    return metrics.carry_over(by_season, "cover_rate").merge(hold, on="pair_label")


def pct(rate: float) -> str:
    return charts.fmt(rate, "percent")


def with_games(text: str, games: int) -> str:
    """Any label with its game count, as "DET (61 games)"."""
    return f"{text} ({games:,} games)"


def season_table(by_season: pd.DataFrame) -> pd.DataFrame:
    """One row per team (A to Z), one column per season, cells "70.0% (20 games)"."""
    cells = by_season.assign(cell=[
        with_games(pct(r), g) for r, g in zip(by_season["cover_rate"], by_season["games"])
    ])
    wide = cells.pivot(index="team", columns="season", values="cell").fillna("")
    wide.columns = [metrics.season_label(s) for s in wide.columns]
    return wide.rename_axis("Team").reset_index()


def team_bars(ranked: pd.DataFrame, focus: pd.Series, top: float):
    """One ranked bar chart of cover rates, the `focus` team in the accent color.
    `top` fixes the axis so the best and worst charts share one scale."""
    data = pd.DataFrame({
        "team": [with_games(t, g) for t, g in zip(ranked["team"], ranked["games"])],
        "rate": ranked["cover_rate"].to_numpy(),
    })
    fig = charts.ranked_bar(data, "team", "rate", kind="percent",
                            highlight=with_games(focus["team"], focus["games"]))
    fig.update_xaxes(range=[0, top])
    return fig


game_types = filters.game_type()  # first in the sidebar; every loader takes it
seasons, span = choose_seasons()
games = filters.games_words(game_types)
every_season = f"{metrics.ALL_SEASONS[0]} to {metrics.season_label(metrics.ALL_SEASONS[-1])}"
teams = load_teams(game_types, seasons)  # highest cover rate first; follows the filter
# The season-by-season figures below always keep every season.
best, worst = teams.iloc[0], teams.iloc[-1]
by_season = load_by_season(game_types)
lasting = lasting_by_pair(by_season)  # oldest pair first
latest, before = lasting.iloc[-1], lasting.iloc[-2]

near_zero = bool((lasting["correlation"].abs() < NEAR_ZERO).all())
if near_zero:
    charts.takeaway("Beating the line one season has said almost nothing about the next.")
else:
    strongest = lasting.loc[lasting["correlation"].abs().idxmax()]
    charts.takeaway(
        "Beating the line one season carried over to the next most from "
        f"{strongest['pair_label']} ({charts.fmt(strongest['correlation'], 'correlation')})."
    )

charts.kpi_row([
    {"label": f"Best: {best['team']}", "value": best["cover_rate"], "kind": "percent",
     "delta": best["cover_rate"] - 0.5, "versus": "vs 50%", "neutral": True},
    {"label": f"Worst: {worst['team']}", "value": worst["cover_rate"], "kind": "percent",
     "delta": worst["cover_rate"] - 0.5, "versus": "vs 50%", "neutral": True},
    {"label": "Carry-over, latest pair", "value": latest["correlation"],
     "kind": "correlation", "delta": latest["correlation"] - before["correlation"],
     "versus": f"vs {before['pair_label']}", "neutral": True},
    {"label": "Top 8 still above 50%, latest pair", "value": latest["held"],
     "of": latest["top_teams"], "kind": "count",
     "delta": latest["held"] - before["held"], "versus": f"vs {before['pair_label']}",
     "neutral": True},
])

# A. Best and worst teams.
charts.headline(
    f"{best['team']} covered most ({pct(best['cover_rate'])}), "
    f"{worst['team']} least ({pct(worst['cover_rate'])})",
    f"Share of its games each team covered the spread, {span}, "
    f"{games}, pushes left out. Each label gives the team's games.",
)
top = best["cover_rate"] * 1.2  # headroom for the value printed past each bar
left, right = st.columns(2)
with left:
    st.markdown(f"**{RANKED} teams that covered most often**")
    charts.show(team_bars(teams.head(RANKED), best, top))
with right:
    st.markdown(f"**{RANKED} teams that covered least often**")
    charts.show(team_bars(teams.tail(RANKED), worst, top))

# B. Does it last?
rates = ", ".join(charts.fmt(c, "correlation") for c in lasting["correlation"])
charts.headline(
    f"Carry-over stayed near zero: {rates}" if near_zero
    else f"Carry-over of team cover rate by pair of seasons: {rates}",
    "Carry-over: how closely the 32 teams' cover rates in one season line up with "
    f"the next (0 = no link, 1 = perfect link), {every_season}, {games}. Top 8: of the eight teams that "
    "covered most often in the first season, how many covered more than 50% in "
    "the next (ties for eighth all count). The pair ending in 2026 (through "
    "week 9) rests on eight or nine games per team.",
)
st.dataframe(
    pd.DataFrame({
        "Seasons": lasting["pair_label"],
        "Carry-over": [charts.fmt(c, "correlation") for c in lasting["correlation"]],
        "Top 8 still above 50%": [f"{h} of {n}" for h, n in zip(lasting["held"], lasting["top_teams"])],
        "Note": ["Small sample" if small else "" for small in lasting["small_sample"]],
    }),
    hide_index=True, width="stretch", height="content",
)

# C. Team by team, following the best team from its first season to its latest.
best_seasons = by_season[by_season["team"] == best["team"]].sort_values("season")
first, last = best_seasons.iloc[0], best_seasons.iloc[-1]
start = with_games(f"{pct(first['cover_rate'])} in {first['label']}", first["games"])
end = with_games(f"{pct(last['cover_rate'])} in {last['label']}", last["games"])
if pct(first["cover_rate"]) == pct(last["cover_rate"]):  # same once rounded
    story = f"held at {pct(last['cover_rate'])} from {first['label']} to {last['label']}"
else:
    move = "fell" if last["cover_rate"] < first["cover_rate"] else "rose"
    story = f"{move} from {start} to {end}"
charts.headline(
    f"Team by team: {best['team']} {story}",
    f"Share of its games each team covered the spread in each season, {every_season}, "
    f"{games}, pushes left out; each team's games in that season are shown in parentheses.",
)
st.dataframe(season_table(by_season), hide_index=True, width="stretch", height="content")
