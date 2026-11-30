"""Clickable mockup of the screens in design.md:  streamlit run mockup.py

Numbers are fixed values: those spec.md expects where it gives them, made up
everywhere else. Nothing connects to the database, and the filters do not
change the numbers.
"""

from pathlib import Path

import numpy as np
import pandas as pd
import streamlit as st

from dashboard import charts

SEASONS = ["2023", "2024", "2025", "2026 (through week 9)"]
PAIRS = ["2023 to 2024", "2024 to 2025", "2025 to 2026 (small sample)"]
BRIEF = Path(__file__).parent / "briefs" / "stakeholder-email.md"
TEAMS = (
    "ARI ATL BAL BUF CAR CHI CIN CLE DAL DEN DET GB HOU IND JAX KC "
    "LA LAC LV MIA MIN NE NO NYG NYJ PHI PIT SEA SF TB TEN WAS"
).split()


def table(rows: list[dict], height: int | str = "content") -> None:
    st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch", height=height)


def game_type_filter() -> None:
    st.sidebar.selectbox("Game type", ["All games", "Regular season only"])


def seasons_filter() -> list[str]:
    return st.sidebar.multiselect("Seasons", SEASONS, default=SEASONS)


def cover() -> None:
    st.title("Beat the Line")
    st.markdown("Database: `endzone`")
    # Two trailing spaces keep the brief's own line breaks (From, To, Subject).
    st.markdown(BRIEF.read_text(encoding="utf-8").replace("\n", "  \n"))


def accuracy() -> None:
    game_type_filter()
    charts.takeaway("No season's favorite cover rate is further from 50% than luck explains.")
    charts.kpi_row([
        {"label": "Favorites covered, all seasons (966 games)", "value": 0.511,
         "kind": "percent", "delta": 0.011, "versus": "vs 50%", "neutral": True},
        {"label": "Favorites covered, 2026 (through week 9)", "value": 0.515,
         "kind": "percent", "delta": -0.033, "versus": "vs 2025 weeks 1 to 9", "neutral": True},
        {"label": "Average miss in points, 2026 (through week 9)", "value": 9.49,
         "kind": "points", "delta": -0.18, "versus": "vs 2025", "neutral": True},
        {"label": "Seasons outside their luck range", "value": 0, "of": 4, "kind": "count"},
    ])

    charts.headline(
        "Favorites covered 48.6% to 52.7% by season, all within luck",
        "Favorite cover rate by season, pushes left out. Shaded band: luck range. All games.",
    )
    charts.show(charts.dot_range(pd.DataFrame({
        "season": SEASONS, "rate": [0.520, 0.527, 0.486, 0.515], "games": [271, 281, 284, 130],
    }), "season", "rate", "games", highlight=[SEASONS[-1]]))

    charts.headline(
        "Over weeks 1 to 9, 2026 is lowest at 51.5%, still within luck",
        "Favorite cover rate, weeks 1 to 9 of each season, pushes left out. Shaded band: luck range.",
    )
    charts.show(charts.dot_range(pd.DataFrame({
        "season": SEASONS, "rate": [0.539, 0.537, 0.548, 0.515], "games": [128, 136, 135, 130],
    }), "season", "rate", "games", highlight=[SEASONS[-1]]))

    charts.headline(
        "The market's average miss edged down from 9.98 to 9.49 points",
        "Average gap between the final margin and the spread, by season. All games.",
    )
    charts.show(charts.trend_line(pd.DataFrame({
        "season": SEASONS, "miss": [9.98, 9.70, 9.67, 9.49],
    }), "season", "miss", kind="points", from_zero=True))


def situations() -> None:
    game_type_filter()
    seasons = seasons_filter()
    charts.takeaway("No game situation shows a pattern beyond chance.")
    if seasons:
        charts.kpi_row([
            {"label": "Home team cover rate", "value": 0.497, "kind": "percent",
             "delta": -0.003, "versus": "vs 50%", "neutral": True},
            {"label": "Furthest situation from 50%", "value": 0.472, "kind": "percent",
             "delta": -0.028, "versus": "vs 50%", "neutral": True},
            {"label": "Situations outside their luck range", "value": 0, "of": 6, "kind": "count"},
            {"label": "Same lean in all three full seasons", "value": 0, "of": 6, "kind": "count"},
        ])

    charts.headline(
        "Furthest from 50%: non-division underdogs and indoor home teams, "
        "tied at 47.2%, both within luck",
        "Cover rate of the side each situation singles out, selected seasons, pushes left out. "
        "Shaded band: luck range. Picking the most extreme of six rates is a lenient test: "
        "if even that one stays inside its range, no situation shows a pattern beyond chance.",
    )
    names = [
        "Underdog, non-division games (636 games)",
        "Home team, indoors (303 games)",
        "Team on shorter rest (365 games)",
        "Underdog, division games (330 games)",
        "Home team, outdoors (636 games)",
        "Home team (939 games)",
    ]
    if seasons:
        charts.show(charts.dot_range(pd.DataFrame({
            "situation": names,
            "rate": [0.4717, 0.4719, 0.474, 0.521, 0.509, 0.497],
            "games": [636, 303, 365, 330, 636, 939],
        }), "situation", "rate", "games", highlight=names[:2]))
    else:
        charts.nothing_to_show("these seasons")

    charts.headline(
        "No situation leans the same way in all three full seasons",
        "Cover rate by full season. Always shows 2023 to 2025, whatever Seasons is set to.",
    )
    table([
        {"Situation": s, "2023": a, "2024": b, "2025": c, "Same side all three seasons?": "No"}
        for s, a, b, c in [
            ("Home team", "49.8%", "52.1%", "47.9%"),
            ("Team on shorter rest", "48.0%", "56.0%", "45.5%"),
            ("Underdog, division games", "54.3%", "49.1%", "52.7%"),
            ("Underdog, non-division games", "45.6%", "44.9%", "50.8%"),
            ("Home team, indoors", "51.2%", "45.3%", "46.0%"),
            ("Home team, outdoors", "48.9%", "54.4%", "49.2%"),
        ]
    ])


def teams() -> None:
    game_type_filter()
    seasons = seasons_filter()
    charts.takeaway("Beating the line one season has said almost nothing about the next.")
    if seasons:
        charts.kpi_row([
            {"label": "Best: DET cover rate (61 games)", "value": 0.607, "kind": "percent",
             "delta": 0.107, "versus": "vs 50%", "neutral": True},
            {"label": "Worst: TEN cover rate (57 games)", "value": 0.351, "kind": "percent",
             "delta": -0.149, "versus": "vs 50%", "neutral": True},
            {"label": "Carry-over, 2025 to 2026 (small sample)", "value": -0.01,
             "kind": "correlation", "delta": 0.07, "versus": "vs 2024 to 2025", "neutral": True},
            {"label": "Top eight still above 50%, 2026 (through week 9)", "value": 4, "of": 8,
             "kind": "count", "delta": 1, "versus": "vs 2025", "neutral": True},
        ])

    charts.headline(
        "DET covered most (60.7%), TEN least (35.1%)",
        "Team cover rate over the selected seasons, pushes left out. Games in brackets.",
    )
    if seasons:
        left, right = st.columns(2)
        for column, title, names, rates, focus in [
            (left, "Covered most often",
             ["DET (61)", "JAX (60)", "LA (65)", "PIT (61)", "CHI (56)"],
             [0.607, 0.600, 0.600, 0.590, 0.589], "DET (61)"),
            (right, "Covered least often",
             ["TEN (57)", "ATL (60)", "NYJ (58)", "NO (58)", "CAR (58)"],
             [0.351, 0.383, 0.397, 0.431, 0.448], "TEN (57)"),
        ]:
            with column:
                st.markdown(f"**{title}**")
                charts.show(charts.ranked_bar(
                    pd.DataFrame({"team": names, "rate": rates}),
                    "team", "rate", kind="percent", highlight=focus, top=5,
                ))
    else:
        charts.nothing_to_show("these seasons")

    charts.headline(
        "Carry-over stayed near zero: 0.10, -0.08, -0.01",
        "Carry-over: how well one season's team cover rate predicts the next "
        "(0 = not at all, 1 = perfectly). Always shows every season.",
    )
    table([
        {"Seasons": p, "Carry-over": c, "Top eight above 50% next season": h}
        for p, c, h in zip(PAIRS, ["0.10", "-0.08", "-0.01"], ["5 of 8", "3 of 8", "4 of 8"])
    ])

    charts.headline(
        "Team by team: DET fell from 70.0% in 2023 (20 games) to 42.9% "
        "in 2026 (through week 9) (7 games)",
        "Cover rate for every team in every season, games in brackets. Always shows every season.",
    )
    made_up = np.random.default_rng(7)
    rows = []
    for team in TEAMS:
        row = {"Team": team}
        for season, games in zip(SEASONS, [17, 17, 17, 8]):
            covered = made_up.binomial(games, 0.5)
            row[season] = f"{covered / games:.1%} ({games})"
        if team == "DET":
            row.update(zip(SEASONS, ["70.0% (20)", "70.6% (17)", "47.1% (17)", "42.9% (7)"]))
        rows.append(row)
    table(rows, height=460)


def on_field() -> None:
    game_type_filter()
    charts.takeaway(
        "Covering goes with better play and with luck, but per-play efficiency "
        "carries over most steadily."
    )
    charts.kpi_row([
        {"label": "Efficiency link to cover rate (128 team-seasons)", "value": 0.52,
         "kind": "correlation"},
        {"label": "Turnover margin link to cover rate", "value": 0.45, "kind": "correlation",
         "delta": -0.07, "versus": "vs efficiency", "neutral": True},
        {"label": "Close-game win link to cover rate", "value": 0.49, "kind": "correlation",
         "delta": -0.03, "versus": "vs efficiency", "neutral": True},
    ])

    # Made-up team-seasons, each cloud drawn to show the spec's correlation.
    made_up = np.random.default_rng(11)
    cover_z = made_up.standard_normal(128)

    def cloud(r: float, middle: float, spread: float) -> pd.DataFrame:
        noise = made_up.standard_normal(128)
        x = r * cover_z + (1 - r**2) ** 0.5 * noise
        return pd.DataFrame({"x": middle + spread * x, "cover": 0.5 + 0.11 * cover_z})

    charts.headline(
        "Teams with better per-play efficiency covered more often (0.52)",
        "Net EPA per play (expected points added per pass or run, offense minus defense) "
        "against cover rate. One dot per team-season. The link numbers show how closely two "
        "measures move together: 0 = no link, 1 = perfect link.",
    )
    charts.show(charts.scatter(
        cloud(0.52, 0.0, 0.09), "x", "cover", "Net EPA per play", "Cover rate",
    ))

    charts.headline(
        "Turnovers (0.45) and close wins (0.49) track covering too",
        "Turnover margin per game, and win rate in games decided by eight points or fewer, "
        "against cover rate. One dot per team-season.",
    )
    left, right = st.columns(2)
    with left:
        charts.show(charts.scatter(
            cloud(0.45, 0.0, 0.5), "x", "cover", "Turnover margin per game", "Cover rate",
        ))
    with right:
        charts.show(charts.scatter(
            cloud(0.49, 0.5, 0.2), "x", "cover", "Close-game win rate", "Cover rate",
            x_kind="percent",
        ))

    charts.headline(
        "Only efficiency carried over every time: 0.32, 0.35, 0.34",
        "Carry-over from one season to the next (0 = not at all, 1 = perfectly).",
    )
    table([
        {"Measure": m, PAIRS[0]: a, PAIRS[1]: b, PAIRS[2]: c}
        for m, a, b, c in [
            ("Net EPA per play", "0.32", "0.35", "0.34"),
            ("Turnover margin per game", "0.13", "0.30", "-0.16"),
            ("Close-game win rate", "0.39", "-0.07", "0.07"),
        ]
    ])


SCREENS = {
    "Cover": cover,
    "1. How accurate is the market?": accuracy,
    "2. Where does the market get it wrong?": situations,
    "3. Which teams beat the market?": teams,
    "4. What explains it on the field?": on_field,
}

st.set_page_config(page_title="Beat the Line (mockup)", layout="wide")
st.warning("Mockup: made-up numbers")
SCREENS[st.sidebar.radio("Screen", list(SCREENS))]()
