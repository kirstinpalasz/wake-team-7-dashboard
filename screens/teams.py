"""Screen 3: Which teams beat the market?  (design.md, section 3)

Shows the five teams that covered most and least often, every team's cover
rate in every season, and whether beating the line carries over from one
season to the next. Numbers come from metrics.team_cover_rate,
metrics.team_cover_rate_by_season, metrics.team_cover_carry_over and
metrics.top_eight_hold; this page only arranges them.
"""

import pandas as pd
import streamlit as st

from dashboard import charts, db, metrics

RANKED = 5  # teams in each of the best and worst charts


# Cached for ten minutes: every viewer shares one answer.
@st.cache_data(ttl=600)
def load_teams() -> pd.DataFrame:
    return metrics.team_cover_rate(db.get_engine())


@st.cache_data(ttl=600)
def load_lasting() -> pd.DataFrame:
    """One row per pair of seasons: carry-over and top-eight hold together."""
    engine = db.get_engine()
    hold = metrics.top_eight_hold(engine)[["pair_label", "top_teams", "held"]]
    return metrics.team_cover_carry_over(engine).merge(hold, on="pair_label")


@st.cache_data(ttl=600)
def load_by_season() -> pd.DataFrame:
    return metrics.team_cover_rate_by_season(db.get_engine())


def rate_and_games(row) -> str:
    """A cover rate with its games, as "70.0% (20 games)"."""
    return f"{charts.fmt(row['cover_rate'], 'percent')} ({row['games']:,} games)"


def season_table(by_season: pd.DataFrame) -> pd.DataFrame:
    """One row per team (A to Z), one column per season."""
    cells = by_season.assign(cell=by_season.apply(rate_and_games, axis=1))
    wide = cells.pivot(index="team", columns="season", values="cell").fillna("")
    wide.columns = [metrics.season_label(s) for s in wide.columns]
    return wide.rename_axis("Team").reset_index()


def team_bars(teams: pd.DataFrame, focus: str, top: float):
    """One ranked bar chart of cover rates, bars labeled "TEAM (n games)".
    `top` fixes the axis so the best and worst charts share one scale."""
    data = pd.DataFrame({
        "team": [f"{t} ({g:,} games)" for t, g in zip(teams["team"], teams["games"])],
        "rate": teams["cover_rate"].to_numpy(),
    })
    label = data.loc[teams["team"].to_numpy() == focus, "team"].iloc[0]
    fig = charts.ranked_bar(data, "team", "rate", kind="percent", highlight=label)
    fig.update_xaxes(range=[0, top])
    return fig


teams = load_teams()  # highest cover rate first
best, worst = teams.iloc[0], teams.iloc[-1]
lasting = load_lasting()  # oldest pair first
latest, before = lasting.iloc[-1], lasting.iloc[-2]

# "Near zero": no pair's carry-over reaches 0.2 either way.
near_zero = bool((lasting["correlation"].abs() < 0.2).all())
if near_zero:
    charts.takeaway("Beating the line one season has said almost nothing about the next.")
else:
    charts.takeaway("Beating the line one season has carried over to the next in some years.")

charts.kpi_row([
    {"label": f"Best: {best['team']}", "value": best["cover_rate"], "kind": "percent",
     "delta": best["cover_rate"] - 0.5, "versus": "vs 50%", "neutral": True},
    {"label": f"Worst: {worst['team']}", "value": worst["cover_rate"], "kind": "percent",
     "delta": worst["cover_rate"] - 0.5, "versus": "vs 50%", "neutral": True},
    {"label": f"Carry-over, {latest['pair_label']}", "value": latest["correlation"],
     "kind": "correlation", "delta": latest["correlation"] - before["correlation"],
     "versus": f"vs {before['pair_label']}", "neutral": True},
    {"label": f"Top 8 still above 50%, {latest['pair_label']}", "value": latest["held"],
     "of": latest["top_teams"], "kind": "count",
     "delta": latest["held"] - before["held"], "versus": f"vs {before['pair_label']}",
     "neutral": True},
])

# A. Best and worst teams.
charts.headline(
    f"{best['team']} covered most ({charts.fmt(best['cover_rate'], 'percent')}), "
    f"{worst['team']} least ({charts.fmt(worst['cover_rate'], 'percent')})",
    "Share of its games each team covered the spread, all seasons 2023 to 2026 "
    "(through week 9), pushes left out. Each label gives the team's games.",
)
top = best["cover_rate"] * 1.2
left, right = st.columns(2)
with left:
    st.markdown(f"**{RANKED} teams that covered most often**")
    charts.show(team_bars(teams.head(RANKED), best["team"], top))
with right:
    st.markdown(f"**{RANKED} teams that covered least often**")
    charts.show(team_bars(teams.tail(RANKED), worst["team"], top))

# B. Does it last?
rates = ", ".join(charts.fmt(c, "correlation") for c in lasting["correlation"])
charts.headline(
    f"Carry-over stayed near zero: {rates}" if near_zero
    else f"Carry-over of team cover rate by pair of seasons: {rates}",
    "Carry-over: how closely the 32 teams' cover rates in one season line up with "
    "the next (0 = no link, 1 = perfect link). Top 8: of the eight teams that "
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
by_season = load_by_season()
path = by_season[by_season["team"] == best["team"]].sort_values("season")
first, last = path.iloc[0], path.iloc[-1]
move = "fell" if last["cover_rate"] < first["cover_rate"] else "rose"
charts.headline(
    f"Team by team: {best['team']} {move} from {charts.fmt(first['cover_rate'], 'percent')} "
    f"in {first['label']} ({first['games']} games) to "
    f"{charts.fmt(last['cover_rate'], 'percent')} in {last['label']} ({last['games']} games)",
    "Share of its games each team covered the spread in each season, pushes left "
    "out; games in brackets.",
)
st.dataframe(season_table(by_season), hide_index=True, width="stretch", height="content")
