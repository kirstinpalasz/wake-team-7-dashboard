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


# Cached for ten minutes: every viewer shares one answer.
@st.cache_data(ttl=600)
def load_angles(
    game_types: tuple[str, ...],
    seasons: tuple[int, ...] = metrics.ALL_SEASONS,
    weeks: tuple[int, int] = metrics.ALL_WEEKS,
) -> pd.DataFrame:
    return metrics.angle_counts(db.get_engine(), game_types, seasons, weeks)


def breakdown(rows: pd.DataFrame) -> None:
    """An angle's or situation's record season by season, against luck."""
    st.dataframe(pd.DataFrame({
        "Season": rows["season_label"],
        "Cover rate": [charts.fmt(r, "percent") for r in rows["cover_rate"]],
        "Games": rows["games"].astype(int),
        "Luck range": [f"{lo:.1%} to {hi:.1%}" for lo, hi in zip(rows["luck_low"], rows["luck_high"])],
        "Beyond chance?": ["Yes" if not lo <= r <= hi else "No"
                           for r, lo, hi in zip(rows["cover_rate"], rows["luck_low"], rows["luck_high"])],
    }), hide_index=True, width="stretch", height="content")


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


def shade(cell: str, reach: float) -> str:
    """The tint for one season cell, judged on the rate as shown: white at
    50%, red below and green above, deepest for the cell furthest from 50%
    (`reach`, in points), so 49.8% reads far weaker than 46.2%."""
    rate = float(cell.rstrip("%"))
    if rate == 50:
        return ""
    return f"background-color: {charts.spread_color(rate, 50, reach)}; color: {charts.TEXT}"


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
         "delta": home["cover_rate"] - 0.5, "versus": "vs 50%", "pts": True, "neutral": True},
    ], f"Over {home['games']:,} games, {span}."),
    ("Furthest from 50%", [
        {"label": "Furthest situation from 50%", "value": furthest.iloc[0]["cover_rate"],
         "kind": "percent", "delta": furthest.iloc[0]["cover_rate"] - 0.5,
         "versus": "vs 50%", "pts": True, "neutral": True},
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
inside = ((shown["cover_rate"] >= shown["luck_low"])
          & (shown["cover_rate"] <= shown["luck_high"])).all()
rest = shown.iloc[len(furthest):]  # the chart's others, after the furthest
then = "".join(f", then {PHRASE[s]} at {charts.fmt(r, 'percent')}"
               for s, r in zip(rest["situation"], rest["cover_rate"]))
luck_text = ("all within luck" if len(shown) > 1 else "within luck") if inside else "not all within luck"
charts.headline(
    f"Furthest from 50%: {' and '.join(names)}, "
    f"{'tied at' if len(names) > 1 else 'at'} {rate_text}{then}; {luck_text}",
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
    breakdown(rows)
else:
    st.caption("Click a situation in the chart to see it season by season.")

# B. No situation leans the same way.
charts.headline(
    "No situation leans the same way in all three full seasons"
    if same_lean == 0
    else f"{same_lean} of {total} situations lean the same way in all three full seasons",
    f"Cover rate by full season, 2023 to 2025{filters.week_words(weeks)}, "
    f"{filters.games_words(game_types)}, "
    "pushes left out. White: 50%. Green above, red below, deeper the further from 50%."
    + (f" Even the {WORDS[len(shown)]} furthest from 50% switch sides from season to season."
       if leaning.isdisjoint(shown["situation"]) else ""),
)
season_cells = lean[[str(s) for s in FULL_SEASONS]].map(lambda c: abs(float(c.rstrip("%")) - 50))
st.dataframe(lean.style.map(shade, subset=[str(s) for s in FULL_SEASONS],
                            reach=float(season_cells.max().max())), hide_index=True, width="stretch", height="content")


# C. Every angle we could test: the funnel.
counts = load_angles(game_types, seasons, weeks)
angles = metrics.funnel_angles(counts)
if not angles.empty:
    n_angles, n_out = len(angles), int(angles["outside"].sum())
    big = angles[angles["games"] >= angles["games"].median()]
    charts.headline(
        f"{n_out} of {n_angles} angles land outside their luck range; chance alone "
        f"would put about {n_angles / 20:.0f} there",
        f"Every combination of up to three traits (home or away, favorite or underdog, "
        f"division game, indoors or outdoors, rest) with at least 10 games, {span}, "
        f"{filters.games_words(game_types)}, pushes left out. Shaded funnel: the luck range, "
        "wide for small samples and narrow for large ones. The most extreme rates come "
        f"from the smallest samples; the larger half ({big['games'].min():,}+ games) stays "
        f"between {big['cover_rate'].min():.1%} and {big['cover_rate'].max():.1%}. "
        "Angles overlap (they share games), so they are not independent tests. "
        "Click a dot for its season breakdown.",
    )
    by_angle = dict(zip(angles["angle"], angles["traits"]))

    def pick_angle(point: dict) -> None:
        """A click on a dot opens that angle's season breakdown."""
        name = charts.clicked_name(point)
        if name in by_angle:
            st.session_state["funnel_angle"] = name

    charts.show(charts.funnel(angles, "angle", "cover_rate", "games", "covers", "outside"),
                key="funnel_dots", on_click=pick_angle)
    chosen_angle = st.session_state.get("funnel_angle")
    if chosen_angle in by_angle:
        st.markdown(f"**{chosen_angle}, season by season**")
        breakdown(metrics.angle_rate(counts, **by_angle[chosen_angle]))
    else:
        st.caption("Click a dot to see that angle season by season.")

# D. Build your own angle.
charts.headline(
    "Build your own angle",
    "Pick any traits to test the side they describe, over the filters in the sidebar. "
    "Each pick narrows the angle; leave a trait unpicked to allow any.",
)
OPTIONS = {
    "venue": ("Side", {"Home": "home", "Away": "away"}),
    "favored": ("Role", {"Favorite": "favorite", "Underdog": "underdog"}),
    "division": ("Game", {"Division": "division", "Non-division": "non-division"}),
    "roof": ("Roof", {"Indoors": "indoors", "Outdoors": "outdoors"}),
    "rest": ("Rest", {"More rest": "more", "Shorter rest": "less", "Equal rest": "same"}),
}
picks = {}
# Two rows, so every button reads in full: side, role, game; then roof and rest.
boxes = list(st.columns(3)) + list(st.columns([1, 2]))
for box, (trait, (title, values)) in zip(boxes, OPTIONS.items()):
    chosen_value = box.segmented_control(title, list(values), key=f"angle_{trait}")
    picks[trait] = values.get(chosen_value)
low_line, high_line = float(counts["line"].min()), float(counts["line"].max())
line = st.slider("Spread size (points)", low_line, high_line, (low_line, high_line),
                 step=0.5, key="angle_line")
line = None if line == (low_line, high_line) else line

if not any(picks[t] for t in metrics.SIDE_TRAITS):
    st.info("Pick a side, a role or rest. Division and roof alone take in both teams in "
            "every game, so they always split exactly 50-50.", icon=":material/info:")
else:
    result = metrics.angle_rate(counts, line=line, **picks)
    if result.empty:
        st.info("No games fit this angle. Loosen a pick.", icon=":material/info:")
    else:
        total = result.iloc[-1]
        name = metrics.angle_name({k: v for k, v in picks.items() if v})
        if line:
            name += f", spreads {line[0]:g} to {line[1]:g}"
        beyond = not total["luck_low"] <= total["cover_rate"] <= total["luck_high"]
        charts.kpi_row([
            {"label": "Angle cover rate", "value": total["cover_rate"], "kind": "percent",
             "delta": total["cover_rate"] - 0.5, "versus": "vs 50%", "pts": True, "neutral": True,
             "help": f"{name}: share of games covered, pushes left out."},
            {"label": "Games", "value": int(total["games"]), "kind": "count",
             "note": f"Covered {int(total['covers']):,}, missed {int(total['games'] - total['covers']):,}"},
            {"label": "Luck range", "value": f"±{(total['luck_high'] - 0.5) * 100:.1f} pts",
             "kind": "text",
             "note": f"{total['luck_low']:.1%} to {total['luck_high']:.1%}: "
                     + ("beyond chance" if beyond else "within chance"),
             "tone": "good" if beyond else None,
             "help": "How far from 50% luck alone could carry an angle with this many games "
                     "(95% of the time)."},
        ], prefix="angle")
        st.markdown(f"**{name}, season by season**")
        breakdown(result.iloc[:-1] if len(result) > 1 else result)
        tested = st.session_state.setdefault("angles_tested", set())
        tested.add((tuple(sorted((k, v) for k, v in picks.items() if v)), line))
        n_tested = len(tested)
        st.caption(
            f"You've tested {n_tested} angle{'s' if n_tested != 1 else ''}. By chance alone, "
            "about 1 in 20 angles lands outside its luck range, so after "
            f"{n_tested} tries expect about {n_tested / 20:.1f} false edge"
            f"{'s' if n_tested / 20 != 1 else ''}. One angle beyond its range is not an edge; "
            "it has to hold season after season."
        )
