"""In-Game Insights: what explains it on the field?  (design.md, section 4)

Separates repeatable performance from short-term outcomes: three comparison
cards, one scatter that switches between the measures, how each measure
carries over from season to season, and what that means for the launch.
Numbers come from metrics.team_on_field_by_season, metrics.cover_rate_links
and metrics.on_field_carry_over; this page only arranges them. The styles
below target this page's own containers.
"""

import pandas as pd
import streamlit as st

from dashboard import charts, db, filters, metrics

# A correlation of 0.2 is the usual line below which a link counts as weak at
# most (screen 3 uses the same one).
WEAK = 0.2
PERIOD = "2023 to 2026 (through week 9)"
EFFICIENCY = "net_epa_per_play"

# How each measure reads on this page. Efficiency keeps the accent green on
# every chart here; the other two keep their own muted color.
MEASURES = {
    EFFICIENCY: {
        "name": "Per-play efficiency", "tile": "Efficiency link", "color": charts.ACCENT,
        "axis": "Net EPA per play", "kind": "points",
        "says": {1: "Teams with better per-play efficiency covered more often",
                 -1: "Teams with better per-play efficiency covered less often",
                 0: "Per-play efficiency says little about covering"},
        "means": "Net EPA per play: expected points added per run or pass, offense minus "
                 "defense. Above zero, a team gained more per play than it gave up.",
    },
    "turnover_margin_per_game": {
        "name": "Turnover margin", "tile": "Turnover link", "color": charts.DOT,
        "axis": "Turnover margin per game", "kind": "points",
        "says": {1: "Teams that won the turnover battle covered more often",
                 -1: "Teams that won the turnover battle covered less often",
                 0: "Turnover margin says little about covering"},
        "means": "Turnover margin per game: takeaways minus giveaways. Above zero, a team "
                 "took the ball away more often than it lost it.",
    },
    "close_game_win_rate": {
        "name": "Close-game win rate", "tile": "Close-game link", "color": "#8F7045",
        "axis": "Close-game win rate", "kind": "percent",
        "says": {1: "Teams that won more of their close games covered more often",
                 -1: "Teams that won more of their close games covered less often",
                 0: "Close-game win rate says little about covering"},
        "means": "Close-game win rate: share of games decided by eight points or fewer that "
                 "a team won, a tie counting half.",
    },
}

STYLE = f"""<style>
[class*="st-key-measure_card_"] {{ background: #FFFFFF; border-top: 0.3rem solid {charts.NEUTRAL}; }}
.st-key-measure_card_0 {{ border: 2px solid {charts.ACCENT}; border-top: 0.5rem solid {charts.ACCENT}; }}
[class*="st-key-measure_card_"] [data-testid="stMetricValue"] {{
  font-family: Oswald, sans-serif; font-weight: 700; font-size: 3rem; color: {charts.DOT};
}}
.st-key-measure_card_0 [data-testid="stMetricValue"] {{ color: {charts.ACCENT}; }}
.st-key-implication {{
  background: {charts.TEXT}; border-left: 0.8rem solid {charts.ACCENT};
  border-radius: 0.6rem; padding: clamp(1.25rem, 3vw, 2rem);
}}
.st-key-implication h2, .st-key-implication p {{ color: #FFFFFF; }}
</style>"""


# Cached for ten minutes: every viewer shares one answer.
@st.cache_data(ttl=600)
def load_by_season(game_types: tuple[str, ...]) -> pd.DataFrame:
    return metrics.team_on_field_by_season(db.get_engine(), game_types)


def corr(value: float) -> str:
    return charts.fmt(value, "correlation")


def direction(value: float) -> int:
    """1: goes with covering; -1: goes against it; 0: too weak to call."""
    return 0 if abs(value) < WEAK else (1 if value > 0 else -1)


def strength_bar(value: float, color: str) -> None:
    """The correlation as a bar on a scale from 0 (no link) to 1 (perfect)."""
    st.html(
        f'<div role="img" aria-label="Correlation {corr(value)} on a scale from 0 to 1" '
        f'style="background:{charts.BAND};border-radius:4px;height:12px">'
        f'<div style="background:{color};border-radius:4px;height:12px;'
        f'width:{max(value, 0):.0%}"></div></div>'
        '<div style="display:flex;justify-content:space-between;font-size:0.75rem">'
        "<span>0 no link</span><span>1 perfect link</span></div>"
    )


def consistency(pairs: pd.Series) -> str:
    """How steadily a measure carried over, in words."""
    held = int((pairs >= WEAK).sum())
    how_often = "every season pair" if held == len(pairs) else f"{held} of {len(pairs)} season pairs"
    return f"Carried over in **{how_often}** ({', '.join(map(corr, pairs))})."


@st.fragment  # a new choice redraws this section only
def compare_measures(by_season: pd.DataFrame, links: pd.DataFrame, games: str) -> None:
    """One scatter: the chosen measure against cover rate, team by season."""
    top = st.container()  # the headline depends on the choice made below it
    pick, team_box, line_box = st.columns([3, 1.5, 1.2], vertical_alignment="bottom")
    by_name = {m["name"]: column for column, m in MEASURES.items()}
    column = by_name[pick.radio("Compare cover rate with", list(by_name), horizontal=True, key="measure")]
    team = team_box.selectbox("Highlight a team", ["No team", *sorted(by_season["team"].unique())], key="team")
    show_trend = line_box.toggle("Show trend line", value=True, key="trend")

    measure, link = MEASURES[column], links.loc[column]
    with top:
        charts.headline(
            f"{measure['says'][direction(link['correlation'])]} ({corr(link['correlation'])})",
            f"{measure['means']} One dot per team per season, {PERIOD}, {games}.",
        )
    rows = by_season.dropna(subset=[column, "cover_rate"])
    rows = rows.assign(who=rows["team"] + ", " + rows["label"])
    charts.show(charts.scatter(
        rows, column, "cover_rate", x_title=measure["axis"], y_title="Cover rate",
        x_kind=measure["kind"], name="who", color=measure["color"],
        highlight=rows["team"] == team, trend=show_trend,
        level=0.5, level_name="50% cover rate", height=460,
    ))
    number, words = st.columns([1, 3], vertical_alignment="center")
    number.metric("Correlation with cover rate", corr(link["correlation"]))
    words.markdown(
        f"Across {link['team_seasons']:,} team-seasons, where 0 is no link and 1 is a perfect "
        "one. This is a **same-season** link: both numbers come from the same games, so it "
        "describes what happened, not what happens next."
        + ("" if team == "No team" else f" It covers all teams, not only {team}.")
    )


game_types = filters.game_type()  # first in the sidebar; every loader takes it
by_season = load_by_season(game_types)
games = filters.games_words(game_types)
engine = db.get_engine()
links = metrics.cover_rate_links(engine, by_season=by_season).set_index("measure")
carried = metrics.on_field_carry_over(engine, by_season=by_season)
pairs = {column: carried.loc[carried["measure"] == column, "correlation"] for column in MEASURES}

# Which measures carried over, above the weak line, in every pair of seasons?
lasted = [column for column in MEASURES if (pairs[column] >= WEAK).all()]
only_efficiency = lasted == [EFFICIENCY]
strongest = links["correlation"].idxmax()
leads = only_efficiency and strongest == EFFICIENCY
all_linked = all(direction(c) == 1 for c in links["correlation"])

st.html(STYLE)

# 1. Main takeaway.
charts.eyebrow("QUESTION 4 · What explains it on the field?")
st.title("What separates teams that beat the line?", anchor=False)
if only_efficiency and all_linked:
    charts.takeaway_card(
        "<b>The short answer:</b> Efficient play, turnovers and close wins all go with "
        "covering, but only per-play efficiency carried over in every season pair."
    )
elif not any(direction(c) for c in links["correlation"]):
    charts.takeaway_card(
        "<b>The short answer:</b> None of the three on-field measures has a clear link with covering."
    )
else:
    charts.takeaway_card(
        f"<b>The short answer:</b> {MEASURES[strongest]['name']} has the clearest link with "
        f"covering ({corr(links.loc[strongest, 'correlation'])})."
    )

# 2. Three comparison cards.
st.space("small")
for i, (box, (column, measure)) in enumerate(zip(st.columns(3), MEASURES.items())):
    link = links.loc[column]
    with box.container(border=True, key=f"measure_card_{i}", height="stretch"):
        st.subheader(measure["name"], anchor=False)
        st.metric(measure["tile"], corr(link["correlation"]))
        st.caption(f"Correlation with cover rate, {link['team_seasons']:,} team-seasons")
        strength_bar(link["correlation"], measure["color"])
        st.markdown(consistency(pairs[column]))
        if column == EFFICIENCY and leads:
            st.markdown(":material/star: **Strongest link and most consistent of the three**")

# 3. Interactive scatter.
st.space("small")
compare_measures(by_season, links, games)

# 4. Season-to-season consistency.
st.space("small")
efficiency_carry = ", ".join(map(corr, pairs[EFFICIENCY]))
charts.headline(
    f"Only efficiency carried over every time: {efficiency_carry}" if only_efficiency
    else f"Efficiency carried over in {(pairs[EFFICIENCY] >= WEAK).sum()} of "
    f"{len(pairs[EFFICIENCY])} season pairs: {efficiency_carry}",
    "Carry-over: how closely the 32 teams' figures in one season line up with the next, "
    f"{games}. We call a measure consistent when it reaches {WEAK:.2f} in all three pairs. "
    "The last pair is a small sample: 2026 (through week 9) has eight or nine games per team.",
)
charts.show(charts.compare_lines(
    carried.assign(step=[
        # Line breaks keep the longest label readable on a narrow screen.
        label.replace(" (through", "<br>(through") + ("<br>small sample" if small else "")
        for label, small in zip(carried["pair_label"], carried["small_sample"])
    ]),
    "step", "correlation", "label",
    colors={label: MEASURES[column]["color"] for column, label in metrics.ON_FIELD_MEASURES},
    level=WEAK, level_name=f"{WEAK:.2f}: consistent carry-over",
))
with st.expander("See the exact values"):
    table = pd.DataFrame({"Measure": [label for _, label in metrics.ON_FIELD_MEASURES]})
    for pair, rows in carried.groupby("pair_label", sort=False):
        heading = f"{pair}, small sample" if rows["small_sample"].any() else pair
        table[heading] = [corr(c) for c in rows["correlation"]]
    st.dataframe(table, hide_index=True, width="stretch", height="content")

# 5. Business implication.
st.space("small")
with st.container(key="implication"):
    st.markdown(":material/sports: **WHAT IT MEANS FOR THE LAUNCH**")
    if leads:
        st.header("Efficiency is a lead to research, not an edge to sell.", anchor=False)
        found = (
            "Of the three measures, per-play efficiency has the strongest link with covering "
            f"({corr(links.loc[EFFICIENCY, 'correlation'])}) and is the most consistent across "
            "seasons. That makes it a promising area for future research."
        )
    else:
        st.header("No on-field measure gives us an edge to sell.", anchor=False)
        found = (
            f"{MEASURES[strongest]['name']} has the strongest link with covering "
            f"({corr(links.loc[strongest, 'correlation'])}), but no measure is clearly both the "
            "strongest and the most consistent."
        )
    left, right = st.columns(2, gap="large")
    left.markdown(f"**What we found:** {found}")
    right.markdown(
        "**What it does not show:** these are same-season links. We have not tested whether "
        "efficiency going into a game predicts who covers, so this is not a reliable betting "
        "advantage and does not justify launching the paid report today."
    )
