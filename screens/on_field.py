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
THIN = 10  # a team-season with fewer games is shown pale: too few to read much into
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
def load_by_season(game_types: tuple[str, ...], weeks: tuple[int, int]) -> pd.DataFrame:
    return metrics.team_on_field_by_season(db.get_engine(), game_types, weeks)


def next_season(by_season: pd.DataFrame, chosen: pd.DataFrame) -> pd.DataFrame:
    """Each chosen team-season beside the same team's next season (metrics.next_season_pairs)."""
    return metrics.next_season_pairs(by_season, chosen)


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
def pick_team(point: dict) -> None:
    """A click on a dot highlights that team."""
    team = charts.clicked_name(point)
    if team:
        st.session_state["team"] = team


def compare_measures(by_season: pd.DataFrame, chosen: pd.DataFrame, links: pd.DataFrame,
                     span: str, games: str) -> None:
    """One scatter: the chosen measure against cover rate, team by season,
    in the same season or the next."""
    top = st.container()  # the headline depends on the choice made below it
    pick, when_box = st.columns([3, 2], vertical_alignment="bottom")
    team_box, line_box = st.columns([1.5, 1.2], vertical_alignment="bottom")
    by_name = {m["name"]: column for column, m in MEASURES.items()}
    column = by_name[pick.radio("Compare cover rate with", list(by_name), horizontal=True, key="measure")]
    when = when_box.radio("Cover rate in the", ["Same season", "Next season"], horizontal=True,
                          key="when", help="Next season: this season's measure against the "
                          "team's cover rate the season after, the test of whether it predicts.")
    team = team_box.selectbox("Highlight a team (or click a dot)",
                              ["No team", *sorted(by_season["team"].unique())], key="team")
    show_trend = line_box.toggle("Show trend line", value=True, key="trend")

    measure = MEASURES[column]
    rows = chosen if when == "Same season" else next_season(by_season, chosen)
    rows = rows.dropna(subset=[column, "cover_rate"])
    r = rows["cover_rate"].corr(rows[column]) if len(rows) > 2 else float("nan")
    with top:
        if when == "Same season":
            charts.headline(
                f"{measure['says'][direction(r)]} ({corr(r)})",
                f"{measure['means']} One dot per team per season, {span}, {games}. "
                f"Pale, hollow dots: team-seasons with fewer than {THIN} games. "
                "Click a dot to highlight its team.",
            )
        else:
            charts.headline(
                f"{measure['name']} this season vs cover rate next season: {corr(r)}",
                f"{measure['means']} One dot per team per season, its measure against the "
                f"team's cover rate the season after, {span}, {games}. Pale, hollow dots: "
                f"fewer than {THIN} games the next season. Click a dot to highlight its team.",
            )
    rank = rows.groupby("season")[column].rank(ascending=False, method="min").astype(int)
    per_season = rows.groupby("season")["team"].transform("count")
    rows = rows.assign(
        who=rows["team"] + ", " + rows["label"],
        more=[f"{g:,} games · rank {k} of {n} that season on this measure"
              for g, k, n in zip(rows["games"], rank, per_season)],
    )
    charts.show(charts.scatter(
        rows, column, "cover_rate", x_title=measure["axis"],
        y_title="Cover rate" if when == "Same season" else "Cover rate next season",
        x_kind=measure["kind"], name="who", color=measure["color"],
        highlight=rows["team"] == team, trend=show_trend and len(rows) > 2,
        level=0.5, level_name="50% cover rate", height=460,
        extra="more", click="team", faded=rows["games"] < THIN,
    ), key="scatter_pick", on_click=pick_team)
    number, words = st.columns([1, 3], vertical_alignment="center")
    number.metric("Correlation with cover rate" + (" next season" if when != "Same season" else ""),
                  corr(r))
    if when == "Same season":
        what = ("This is a **same-season** link: both numbers come from the same games, so it "
                "describes what happened, not what happens next.")
    else:
        what = ("This is the **predictive** test: the measure in one season against covering "
                "in the next. Near 0 means it would not have told a bettor who covers next.")
    words.markdown(
        f"Across {len(rows):,} team-seasons, where 0 is no link and 1 is a perfect one. {what}"
        + ("" if team == "No team" else f" It covers all teams, not only {team}.")
    )


game_types, seasons, weeks, span = filters.all_three()  # the sidebar, as on every screen
filters.not_applied("The season-to-season carry-over always uses every season.")
by_season = load_by_season(game_types, weeks)  # every season: carry-over needs them all
chosen = by_season[by_season["season"].isin(seasons)]
games = filters.games_words(game_types)
engine = db.get_engine()
if len(chosen) < 3:
    charts.nothing_to_show()
    st.stop()
links = metrics.cover_rate_links(engine, by_season=chosen).set_index("measure")
carried = metrics.on_field_carry_over(engine, by_season=by_season)
pairs = {column: carried.loc[carried["measure"] == column, "correlation"] for column in MEASURES}

# Which measures carried over, above the weak line, in every pair of seasons?
lasted = [column for column in MEASURES if (pairs[column] >= WEAK).all()]
only_efficiency = lasted == [EFFICIENCY]
strongest = links["correlation"].idxmax()
leads = only_efficiency and strongest == EFFICIENCY
all_linked = all(direction(c) == 1 for c in links["correlation"])

st.html(STYLE)

# The predictive test: efficiency this season against cover rate next season,
# over the filters chosen. It sets the headline and the implication below.
ahead = next_season(by_season, chosen).dropna(subset=[EFFICIENCY, "cover_rate"])
ahead_r = ahead["cover_rate"].corr(ahead[EFFICIENCY]) if len(ahead) > 2 else float("nan")

# 1. Main takeaway.
charts.eyebrow("QUESTION 4 · What explains it on the field?")
if len(ahead) > 2:
    st.title(
        f"Efficiency goes with this season's covers ({corr(links.loc[EFFICIENCY, 'correlation'])}), "
        + (f"but didn't predict next season's ({corr(ahead_r)})." if abs(ahead_r) < WEAK
           else f"and only weakly predicted next season's ({corr(ahead_r)})."),
        anchor=False,
    )
else:
    st.title("What separates teams that beat the line?", anchor=False)
if only_efficiency and all_linked:
    charts.takeaway_card(
        "<b>So what:</b> Efficient play, turnovers and close wins all go with "
        "covering, but only per-play efficiency carried over in every season pair."
    )
elif not any(direction(c) for c in links["correlation"]):
    charts.takeaway_card(
        "<b>So what:</b> None of the three on-field measures has a clear link with covering."
    )
else:
    charts.takeaway_card(
        f"<b>So what:</b> {MEASURES[strongest]['name']} has the clearest link with "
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

st.caption(
    "A close game is one decided by eight points or fewer (one score). Close-game win "
    "rate: the share of those a team won, a tie counting half."
)

# 3. Interactive scatter.
st.space("small")
compare_measures(by_season, chosen, links, span, games)

# 4. Season-to-season consistency.
st.space("small")
efficiency_carry = ", ".join(map(corr, pairs[EFFICIENCY]))
charts.headline(
    f"Only efficiency carried over every time: {efficiency_carry}" if only_efficiency
    else f"Efficiency carried over in {(pairs[EFFICIENCY] >= WEAK).sum()} of "
    f"{len(pairs[EFFICIENCY])} season pairs: {efficiency_carry}",
    "Carry-over: how closely the 32 teams' figures in one season line up with the next, "
    f"{games}. We call a measure consistent when it reaches {WEAK:.2f} in all three pairs. "
    "The last pair is a small sample: 2026 (wk 1–9) has eight or nine games per team. "
    "Click a measure in the legend to hide or show its line.",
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

# 5. Business implication (the next-season test is computed at the top).
st.space("small")
with st.container(key="implication"):
    st.markdown(":material/sports: **WHAT IT MEANS FOR THE LAUNCH**")
    if leads:
        st.header("Efficiency is a lead to research, not an edge to sell.", anchor=False)
        found = (
            "Of the three measures, per-play efficiency has the strongest link with covering "
            f"({corr(links.loc[EFFICIENCY, 'correlation'])}) and is the most consistent across "
            "seasons. That makes it the measure most worth understanding, but on its own it "
            "does not tell a bettor who will cover next."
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
    if len(ahead) > 2:
        verdict = ("close to zero: knowing a team's efficiency would not have told a bettor "
                   "who covers next season" if abs(ahead_r) < WEAK else
                   "a modest link, too weak and too new to sell")
        right.markdown(
            "**What the next-season test shows:** the links above are same-season, so they "
            "describe what happened. Set against the team's cover rate the season after, "
            f"efficiency's link is {corr(ahead_r)} across {len(ahead):,} team-seasons, "
            f"{verdict}. This is not a reliable betting advantage and does not justify "
            "launching the paid report today."
        )
    else:
        right.markdown(
            "**What the next-season test shows:** choose at least two back-to-back seasons "
            "to test whether efficiency predicts next season's covering. The links above are "
            "same-season, so they are not a reliable betting advantage."
        )
