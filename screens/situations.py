"""Screen 2: Where does the market get it wrong?  (design.md, section 2)

Shows the cover rate of the side each of six game situations singles out,
against the luck range, and whether any situation leans the same way in all
three full seasons. Numbers come from metrics.situation_cover_rate; this page
only arranges them.
"""

import pandas as pd
import streamlit as st

from dashboard import charts, db, filters, metrics

# How each situation reads in the chart and the table, and in the headline.
LABEL = {
    "Home team": "Home team",
    "Team on shorter rest": "Team on shorter rest",
    "Underdog in division games": "Underdog, division games",
    "Underdog in non-division games": "Underdog, non-division games",
    "Home team indoors": "Home team, indoors",
    "Home team outdoors": "Home team, outdoors",
}
PHRASE = {
    "Home team": "the home team",
    "Team on shorter rest": "the team on shorter rest",
    "Underdog in division games": "division underdogs",
    "Underdog in non-division games": "non-division underdogs",
    "Home team indoors": "indoor home teams",
    "Home team outdoors": "outdoor home teams",
}
FULL_SEASONS = [2023, 2024, 2025]
SHOWN = 3  # situations on the chart: the furthest from 50%
WORDS = {2: "two", 3: "three", 4: "four", 5: "five", 6: "six"}
# Season cell tints in the bottom table: green above 50%, orange below.
ABOVE_EVEN = "#CDE8D6"
BELOW_EVEN = "#FADFC2"


# Cached for ten minutes: every viewer shares one answer.
@st.cache_data(ttl=600)
def load_situations(
    game_types: tuple[str, ...],
    seasons: tuple[int, ...] = metrics.ALL_SEASONS,
    weeks: tuple[int, int] = metrics.ALL_WEEKS,
) -> pd.DataFrame:
    return metrics.situation_cover_rate(db.get_engine(), game_types, seasons, weeks)


def lean_table(sit: pd.DataFrame) -> tuple[pd.DataFrame, set[str]]:
    """One row per situation with its cover rate in each full season, and the
    situations that fall on the same side of 50% in all three."""
    rows = []
    same_lean = set()
    for name in LABEL:
        by_season = sit[(sit["situation"] == name) & sit["season"].isin(FULL_SEASONS)]
        rates = by_season.set_index("season")["cover_rate"]
        if (rates > 0.5).all() or (rates < 0.5).all():
            same_lean.add(name)
        rows.append({
            "Situation": LABEL[name],
            **{str(s): charts.fmt(rates[s], "percent") for s in FULL_SEASONS},
        })
    return pd.DataFrame(rows), same_lean


def shade(cell: str) -> str:
    """The tint for one season cell, judged on the rate as shown, so a cell
    reading 50.0% stays plain."""
    rate = float(cell.rstrip("%"))
    if rate == 50:
        return ""
    color = ABOVE_EVEN if rate > 50 else BELOW_EVEN
    return f"background-color: {color}; color: {charts.TEXT}"


game_types, seasons, weeks, span = filters.all_three()  # the sidebar, as on every screen
# The season-by-season table keeps the three full seasons whatever Seasons
# says (it asks whether a lean repeats); every figure follows Weeks.
sit = load_situations(game_types, metrics.ALL_SEASONS, weeks)
chosen = load_situations(game_types, seasons, weeks)
filters.not_applied("The season-by-season table always shows the three full seasons, 2023 to 2025.")
overall = chosen[chosen["season"].isna()].copy()
overall["gap"] = (overall["cover_rate"] - 0.5).abs()
overall = overall.sort_values("gap", ascending=False)  # furthest from 50% first

outside = int(((overall["cover_rate"] < overall["luck_low"])
               | (overall["cover_rate"] > overall["luck_high"])).sum())
lean, leaning = lean_table(sit)
same_lean = len(leaning)
furthest = metrics.furthest_from_even(overall)
# The chart shows the three furthest from 50% (more if a tie reaches past third).
shown = overall.head(max(SHOWN, len(furthest)))
home = overall[overall["situation"] == "Home team"].iloc[0]
total = len(overall)

charts.eyebrow("QUESTION 2 · Where does the market get it wrong?")
if outside == 0 and same_lean == 0:
    charts.takeaway("No game situation shows a pattern beyond chance.")
    charts.takeaway_card(
        "<b>So what:</b> Home field, short rest, division games and indoor play all "
        "cover about as often as chance explains, and none leans the same way every "
        "season. None of them is an edge to sell."
    )
else:
    charts.takeaway(
        f"{outside} of {total} situations lie outside their luck range and "
        f"{same_lean} of {total} lean the same way in all three full seasons."
    )
    charts.takeaway_card(
        "<b>So what:</b> At least one situation stands out from chance. Look closer, "
        "season by season, before treating it as an edge."
    )

charts.kpi_cards([
    ("Home field", [
        {"label": "Home team cover rate", "value": home["cover_rate"], "kind": "percent",
         "delta": home["cover_rate"] - 0.5, "versus": "vs 50%", "neutral": True},
    ], f"Over {home['games']:,} games, {span}."),
    ("Furthest from 50%", [
        {"label": "Furthest situation from 50%", "value": furthest.iloc[0]["cover_rate"],
         "kind": "percent", "delta": furthest.iloc[0]["cover_rate"] - 0.5,
         "versus": "vs 50%", "neutral": True},
    ], f"{LABEL[furthest.iloc[0]['situation']]}: the most extreme of the {WORDS[total]} situations."),
    ("Beyond chance?", [
        {"label": "Outside luck range", "value": outside, "of": total, "kind": "count",
         "help": "Situations outside their luck range: cover rates further from 50% "
                 "than chance explains."},
        {"label": "Same lean, 3 seasons", "value": same_lean, "of": total, "kind": "count",
         "help": "Situations that lean the same way (above or below 50%) in all three "
                 "full seasons."},
    ], "An edge would need a situation outside its luck range, season after season."),
])

# A. Furthest from 50%.
names = [PHRASE[s] for s in furthest["situation"]]
rate_text = charts.fmt(furthest.iloc[0]["cover_rate"], "percent")
inside = ((furthest["cover_rate"] >= furthest["luck_low"])
          & (furthest["cover_rate"] <= furthest["luck_high"])).all()
luck_text = ("both within luck" if len(names) > 1 else "within luck") if inside else "beyond luck"
charts.headline(
    f"Furthest from 50%: {' and '.join(names)}, "
    f"{'tied at' if len(names) > 1 else 'at'} {rate_text}, {luck_text}",
    f"Cover rate of the side each situation singles out, {span}, "
    f"{filters.games_words(game_types)}, pushes left out: the {WORDS[len(shown)]} of {WORDS[total]} "
    "situations furthest from 50%. Shaded band: luck range. Picking the most extreme of "
    f"{WORDS[total]} rates is a lenient test: if even those stay inside their ranges, no "
    "situation shows a pattern beyond chance.",
)
chart = pd.DataFrame({
    "situation": [f"{LABEL[s]} ({g:,} games)" for s, g in zip(shown["situation"], shown["games"])],
    "rate": shown["cover_rate"].to_numpy(),
    "games": shown["games"].to_numpy(),
})
tied = {f"{LABEL[s]} ({g:,} games)" for s, g in zip(furthest["situation"], furthest["games"])}
by_label = dict(zip(chart["situation"], shown["situation"]))
seasons_line = [
    "By season: " + " · ".join(
        f"{metrics.season_label(int(r['season']))} {charts.fmt(r['cover_rate'], 'percent')}"
        for _, r in sit[(sit["situation"] == name) & sit["season"].isin(FULL_SEASONS)].iterrows())
    for name in shown["situation"]
]


def pick_situation(point: dict) -> None:
    """A click on a situation opens its season-by-season breakdown."""
    name = charts.clicked_name(point)
    if name in by_label:
        st.session_state["situation"] = by_label[name]


charts.show(charts.dot_range(chart, "situation", "rate", "games", highlight=sorted(tied),
                             extra=seasons_line),
            key="situation_dots", on_click=pick_situation)
picked = st.session_state.get("situation")
if picked in set(shown["situation"]):
    rows = sit[(sit["situation"] == picked) & sit["season"].notna()]
    st.markdown(f"**{LABEL[picked]}, season by season**")
    st.dataframe(pd.DataFrame({
        "Season": rows["season_label"],
        "Cover rate": [charts.fmt(r, "percent") for r in rows["cover_rate"]],
        "Games": rows["games"].astype(int),
        "Luck range": [f"{lo:.1%} to {hi:.1%}" for lo, hi in zip(rows["luck_low"], rows["luck_high"])],
        "Beyond chance?": ["Yes" if not lo <= r <= hi else "No"
                           for r, lo, hi in zip(rows["cover_rate"], rows["luck_low"], rows["luck_high"])],
    }), hide_index=True, width="stretch", height="content")
else:
    st.caption("Click a situation in the chart to see it season by season.")

# B. No situation leans the same way.
charts.headline(
    "No situation leans the same way in all three full seasons"
    if same_lean == 0
    else f"{same_lean} of {total} situations lean the same way in all three full seasons",
    f"Cover rate by full season, 2023 to 2025{filters.week_words(weeks)}, "
    f"{filters.games_words(game_types)}, "
    "pushes left out. Green: above 50%. Orange: below 50%."
    + (f" Even the {WORDS[len(shown)]} furthest from 50% switch sides from season to season."
       if leaning.isdisjoint(shown["situation"]) else ""),
)
st.dataframe(lean.style.map(shade, subset=[str(s) for s in FULL_SEASONS]), hide_index=True, width="stretch", height="content")
