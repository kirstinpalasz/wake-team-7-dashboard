"""Screen 4: What explains it on the field?  (design.md, section 4)

Shows whether covering the spread goes with better play (net EPA per play)
or with luck (turnovers, close finishes), and which of those carries over
from one season to the next. Numbers come from
metrics.team_on_field_by_season, metrics.cover_rate_links and
metrics.on_field_carry_over; this page only arranges them.
"""

import pandas as pd
import streamlit as st

from dashboard import charts, db, metrics

# A correlation of 0.2 is the usual line below which a link counts as weak at
# most (screen 3 uses the same one).
WEAK = 0.2


# Cached for ten minutes: every viewer shares one answer.
@st.cache_data(ttl=600)
def load_by_season(game_types: tuple[str, ...]) -> pd.DataFrame:
    return metrics.team_on_field_by_season(db.get_engine(), game_types)


def corr(value: float) -> str:
    return charts.fmt(value, "correlation")


def direction(value: float) -> int:
    """1: goes with covering; -1: goes against it; 0: too weak to call."""
    return 0 if abs(value) < WEAK else (1 if value > 0 else -1)


def link_chart(by_season: pd.DataFrame, column: str, title: str, kind: str):
    """One dot per team-season: the measure against its cover rate."""
    rows = by_season.dropna(subset=[column, "cover_rate"])
    rows = rows.assign(who=rows["team"] + ", " + rows["label"])
    return charts.scatter(rows, column, "cover_rate", x_title=title,
                          y_title="Cover rate", x_kind=kind, name="who")


# Game type sits first in the sidebar (design.md); every loader below takes
# its answer, so each choice is cached separately.
game_types = metrics.game_types_for(
    st.sidebar.radio("Game type", list(metrics.GAME_TYPE_CHOICES))
)
by_season = load_by_season(game_types)
engine = db.get_engine()
links = metrics.cover_rate_links(engine, by_season=by_season).set_index("measure")
carried = metrics.on_field_carry_over(engine, by_season=by_season)

efficiency = links.loc["net_epa_per_play"]
turnovers = links.loc["turnover_margin_per_game"]
close = links.loc["close_game_win_rate"]


def counted(link: pd.Series) -> str:
    return f"{link['team_seasons']:,} team-seasons"


# A team with no close game in a season drops out of that link only.
luck_counts = (
    counted(turnovers) if counted(turnovers) == counted(close)
    else f"{counted(turnovers)} for turnovers, {counted(close)} for close games"
)

# Which measures carried over, above the weak line, in every pair of seasons?
lasted = carried.groupby("measure")["correlation"].min() >= WEAK
only_efficiency = list(lasted[lasted].index) == ["net_epa_per_play"]
all_linked = all(direction(c) == 1 for c in links["correlation"])

if only_efficiency and all_linked:
    charts.takeaway(
        "Covering goes with better play and with luck, but per-play efficiency "
        "carries over most steadily."
    )
elif not any(direction(c) for c in links["correlation"]):
    charts.takeaway("None of the three on-field measures has a clear link with covering.")
else:
    strongest = links.loc[links["correlation"].abs().idxmax(), "correlation"]
    # Measures that read the same to two decimals share the top spot.
    top = links[links["correlation"].map(corr) == corr(strongest)]
    charts.takeaway(
        f"{' and '.join(top['label'])} {'has' if len(top) == 1 else 'have'} the "
        f"clearest link with covering ({corr(strongest)})."
    )

charts.kpi_row([
    {"label": "Efficiency link", "value": efficiency["correlation"],
     "kind": "correlation", "note": counted(efficiency)},
    *(
        {"label": label, "value": link["correlation"], "kind": "correlation",
         "delta": link["correlation"] - efficiency["correlation"],
         "versus": "vs efficiency", "neutral": True}
        for label, link in [("Turnover link", turnovers), ("Close-game link", close)]
    ),
])

# A. Better play.
EFFICIENCY_HEADLINES = {
    1: "Teams with better per-play efficiency covered more often",
    -1: "Teams with better per-play efficiency covered less often",
    0: "Per-play efficiency says little about covering",
}
charts.headline(
    f"{EFFICIENCY_HEADLINES[direction(efficiency['correlation'])]} "
    f"({corr(efficiency['correlation'])})",
    f"Net EPA per play (expected points added per run or pass, offense minus "
    f"defense) against team cover rate, {counted(efficiency)}, 2023 to 2026 (through "
    "week 9). The number in brackets is the correlation: 0 = no link, "
    "1 = perfect link.",
)
charts.show(link_chart(by_season, "net_epa_per_play", "Net EPA per play", "points"))

# B. Luck.
t, w = turnovers["correlation"], close["correlation"]
if direction(t) == direction(w) == 1:
    too = " too" if direction(efficiency["correlation"]) == 1 else ""
    luck_headline = f"Turnovers ({corr(t)}) and close wins ({corr(w)}) track covering{too}"
else:
    says = {1: "go with covering", -1: "go against covering", 0: "say little about it"}
    luck_headline = (f"Turnovers {says[direction(t)]} ({corr(t)}); "
                     f"close wins {says[direction(w)]} ({corr(w)})")
charts.headline(
    luck_headline,
    "Turnover margin per game (takeaways minus giveaways) and close-game win "
    "rate (games decided by eight points or fewer, a tie counting half) against "
    f"team cover rate, {luck_counts}, 2023 to 2026 (through week 9).",
)
left, right = st.columns(2)
with left:
    charts.show(link_chart(by_season, "turnover_margin_per_game", "Turnover margin per game", "points"))
with right:
    charts.show(link_chart(by_season, "close_game_win_rate", "Close-game win rate", "percent"))

# C. Does it carry over?
is_efficiency = carried["measure"] == "net_epa_per_play"
efficiency_pairs = carried.loc[is_efficiency, "correlation"]
efficiency_carry = ", ".join(map(corr, efficiency_pairs))
charts.headline(
    f"Only efficiency carried over every time: {efficiency_carry}" if only_efficiency
    else f"Efficiency carried over in {(efficiency_pairs >= WEAK).sum()} of "
    f"{len(efficiency_pairs)} season pairs: {efficiency_carry}",
    "Carry-over: how closely the 32 teams' figures in one season line up with "
    f"the next. 'Carried over every time' means {WEAK} or higher in all three "
    "pairs. The pair ending in 2026 (through week 9) is a small sample: eight "
    "or nine games per team.",
)
table = pd.DataFrame({"Measure": [label for _, label in metrics.ON_FIELD_MEASURES]})
for pair, rows in carried.groupby("pair_label", sort=False):
    heading = f"{pair}, small sample" if rows["small_sample"].any() else pair
    table[heading] = [corr(c) for c in rows["correlation"]]
st.dataframe(table, hide_index=True, width="stretch", height="content")
