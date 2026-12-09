"""The homepage: the ruling, the evidence behind it, and the brief.

Five sections, in order: the hero, After Further Review (the ruling), Review
the Play (four evidence cards that open the four screens), Make the Call (an
illustrative luck-range tool) and The Original Playbook (the stakeholder
brief, word for word). Every figure comes from dashboard/metrics.py, at the
screens' default filters. The styles below target this page's own containers,
so the four screens keep their look.
"""

from pathlib import Path

import pandas as pd
import streamlit as st

from dashboard import charts, db, metrics

BRIEF = Path(__file__).resolve().parent.parent / "briefs" / "stakeholder-email.md"
BRIEF_ANCHOR = "the-original-playbook"
WEAK = 0.2  # the same "near zero" line screens 3 and 4 use
EFFICIENCY = "net_epa_per_play"
SIGNAL = "#C8F031"  # Endzone's lime: edges only, never behind or as text
TURF_BAND = "#C5D3C8"  # the luck range here, darker so it reads as it resizes

STYLE = f"""<style>
/* The hero and the ruling fit together on one laptop screen. */
[data-testid="stMainBlockContainer"]:has(.st-key-hero) {{ padding-top: 4.75rem; }}
.st-key-hero {{
  background-color: {charts.TEXT};
  background-image: repeating-linear-gradient(90deg,
    rgba(255,255,255,0.09) 0 2px, transparent 2px 10%);
  border-bottom: 0.4rem solid {SIGNAL};
  border-radius: 0.6rem;
  padding: clamp(1.25rem, 2.5vw, 1.75rem) clamp(1.25rem, 3vw, 2.25rem);
}}
.st-key-hero h1 {{
  font-size: clamp(2.75rem, 7vw, 5rem); line-height: 1; padding: 0 0 0.5rem;
  text-transform: uppercase; letter-spacing: 0.01em;
}}
.st-key-hero h1, .st-key-hero p, .st-key-hero a, .st-key-hero code,
.st-key-ruling h2, .st-key-ruling p {{ color: #FFFFFF; }}
.st-key-hero code {{ background: transparent; padding: 0; font-size: 1em; }}
.st-key-hero a {{ text-decoration: underline; }}
.st-key-hero_question p {{ font-size: 1.15rem; }}
.st-key-ruling {{
  background: {charts.ACCENT};
  border-left: 0.8rem solid {SIGNAL};
  border-radius: 0.6rem;
  padding: 1.25rem clamp(1.25rem, 3vw, 2rem);
}}
.st-key-ruling h2 {{ font-size: clamp(1.6rem, 3vw, 2.4rem); line-height: 1.15; padding: 0 0 0.5rem; }}
.st-key-ruling_call p {{
  text-transform: uppercase; letter-spacing: 0.12em; font-weight: 700;
}}
[class*="st-key-angle_"] {{
  background: #FFFFFF; border-top: 0.3rem solid {charts.ACCENT};
  transition: transform 0.15s ease, box-shadow 0.15s ease;
}}
[class*="st-key-angle_"]:hover {{
  transform: translateY(-3px); box-shadow: 0 8px 20px rgba(15,26,20,0.14);
}}
[class*="st-key-angle_"] [data-testid="stMetricValue"] {{
  font-family: Oswald, sans-serif; font-weight: 700; font-size: 3rem; color: {charts.ACCENT};
}}
@media (prefers-reduced-motion: reduce) {{
  [class*="st-key-angle_"] {{ transition: none; }}
  [class*="st-key-angle_"]:hover {{ transform: none; }}
}}
.st-key-brief {{
  background: #FFFFFF; border-top: 0.3rem solid {charts.TEXT};
  padding: clamp(1.25rem, 4vw, 2.5rem); max-width: 60rem;
}}
.st-key-brief h1 {{ font-size: 1.5rem; }}
</style>"""


# Cached for ten minutes: every viewer shares one answer.
@st.cache_data(ttl=600)
def load() -> dict:
    engine = db.get_engine()
    seasons = metrics.favorite_cover_rate(engine)
    situations = metrics.situation_cover_rate(engine)
    situations = situations[situations["season"].isna()]
    carry = metrics.team_cover_carry_over(engine)
    on_field = metrics.team_on_field_by_season(engine)
    links = metrics.cover_rate_links(engine, by_season=on_field).set_index("measure")["correlation"]
    steadiness = (
        metrics.on_field_carry_over(engine, by_season=on_field)
        .groupby("measure")["correlation"].min()
    )

    def outside(df):
        return int(((df["cover_rate"] < df["luck_low"]) | (df["cover_rate"] > df["luck_high"])).sum())

    # The same tests with 2026 (wk 1–9) left out, to show the ruling does not
    # hang on how a half-season is weighted.
    full = metrics.ALL_SEASONS[:-1]
    seasons_x = metrics.favorite_cover_rate(engine, metrics.ALL_GAME_TYPES, full)
    situations_x = metrics.situation_cover_rate(engine, metrics.ALL_GAME_TYPES, full)
    situations_x = situations_x[situations_x["season"].isna()]
    latest_share = float(seasons["games"].iloc[-1] / seasons["games"].sum())

    # How far from 50% an all-season rate must sit to stand out from luck.
    margins = (situations["luck_high"] - 0.5) * 100

    return {
        "margin_low": float(margins.min()), "margin_high": float(margins.max()),
        "seasons_outside": outside(seasons), "seasons": len(seasons),
        "situations_outside": outside(situations), "situations": len(situations),
        # The conclusion rests on the full-season pairs; the pair ending in
        # 2026 (wk 1–9) compares 17 games with 8 or 9, an early read only.
        "carry": [float(c) for c, to in zip(carry["correlation"], carry["to_season"])
                  if to < metrics.ALL_SEASONS[-1]],
        "carry_early": float(carry["correlation"].iloc[-1]),
        "carry_pairs": list(carry["pair_label"]),
        "latest_share": latest_share,
        "seasons_outside_x": outside(seasons_x), "seasons_x": len(seasons_x),
        "situations_outside_x": outside(situations_x), "situations_x": len(situations_x),
        "efficiency": float(links[EFFICIENCY]),
        # The predictive test, as In-Game Insights runs it at the defaults:
        # efficiency this season against cover rate the season after.
        "efficiency_next": float(
            metrics.next_season_pairs(on_field, on_field)
            .dropna(subset=[EFFICIENCY, "cover_rate"])
            .pipe(lambda d: d["cover_rate"].corr(d[EFFICIENCY]))
        ),
        # Strongest link with covering, and the steadiest from season to season?
        "efficiency_leads": bool(
            links.abs().idxmax() == EFFICIENCY and steadiness.idxmax() == EFFICIENCY
        ),
    }


def hero() -> None:
    with st.container(key="hero"):
        st.title("Beat the Line", anchor=False)
        with st.container(key="hero_question"):
            st.markdown(
                "Is there a consistent, repeatable betting market inefficiency that would "
                "justify launching a paid weekly report?"
            )
        st.markdown(
            "**Endzone Football** · Database: `endzone` · "
            f"[View Stakeholder Brief ↓](#{BRIEF_ANCHOR})"
        )


def ruling(v: dict, lasting: int) -> None:
    """The recommendation. It changes if any test shows something beyond luck."""
    clear = v["seasons_outside"] == 0 and v["situations_outside"] == 0 and lasting == 0
    with st.container(key="ruling"):
        with st.container(key="ruling_call"):
            st.markdown(":material/sports: After further review, the final ruling")
        if clear:
            st.header("Don't launch: we found no betting pattern we can tell apart from luck.",
                      anchor=False)
            meaning = ("Hold the request for budget and staff. No pattern we tested was "
                       "reliable and repeatable, so a weekly report would be selling noise.")
        else:
            st.header("Not settled: at least one test now shows something beyond luck.",
                      anchor=False)
            meaning = "Review the evidence below before asking for budget and staff."
        left, right = st.columns(2, gap="large")
        left.markdown(f"**What it means for the launch:** {meaning}")
        right.markdown(
            "**What this does not prove:** a small edge could still be hiding. Over all "
            f"seasons, a situation's cover rate has to sit {v['margin_low']:.1f} to "
            f"{v['margin_high']:.1f} points from 50% before we can tell it from luck."
        )
        handled_2026(v, clear)


def handled_2026(v: dict, clear: bool) -> None:
    """How the half-season was weighted, and the ruling re-run without it."""
    latest = metrics.season_label(metrics.ALL_SEASONS[-1])
    clear_x = (v["seasons_outside_x"] == 0 and v["situations_outside_x"] == 0
               and sum(abs(c) >= WEAK for c in v["carry"]) == 0)
    carry = " and ".join(f"{c:.2f}" for c in v["carry"])
    holds = ("The ruling does not depend on how 2026 is weighted." if clear_x == clear
             else "Without 2026 the ruling would change: weigh it with care.")
    st.markdown(
        f"**How we handled {latest}.** We have only weeks 1–9 of 2026, so it carries "
        f"about {v['latest_share']:.0%} of the pooled results: each game counts once, rather "
        "than giving a half season the same weight as a full one. When we compare 2026 with "
        "earlier years, we compare it with the same nine weeks of those years, and its "
        "figures are marked as provisional with wider luck ranges. "
        f"With 2026 left out: {v['seasons_outside_x']} of {v['seasons_x']} seasons and "
        f"{v['situations_outside_x']} of {v['situations_x']} situations outside the luck "
        f"range; carry-over {carry}. {holds}"
    )


def evidence(v: dict, lasting: int) -> list[dict]:
    """The four cards. Each takeaway holds only while its numbers support it."""
    return [
        {
            "page": "accuracy", "icon": "scoreboard", "title": "Market Efficiencies",
            "label": "Seasons outside the luck range",
            "value": f"{v['seasons_outside']} of {v['seasons']}",
            "takeaway": (
                "The betting market shows no meaningful seasonal inefficiency beyond what "
                "chance could explain." if v["seasons_outside"] == 0
                else "At least one season sits further from 50% than chance explains."
            ),
            "note": "Favorite cover rate, 2023 to 2026 (wk 1–9)",
            "button": "Explore Market Efficiencies",
        },
        {
            "page": "situations", "icon": "sports_football", "title": "Opportunities for Bettors",
            "label": "Game situations outside the luck range",
            "value": f"{v['situations_outside']} of {v['situations']}",
            "takeaway": (
                "Common betting situations do not reveal a consistent advantage."
                if v["situations_outside"] == 0
                else "At least one situation sits further from 50% than chance explains."
            ),
            "note": "Home field, rest, division games, indoors and outdoors",
            "button": "Explore Betting Opportunities",
        },
        {
            "page": "teams", "icon": "groups", "title": "Team-Level Breakdown",
            "label": "Season-to-season carry-over, latest full pair",
            "value": charts.fmt(v["carry"][-1], "correlation"),
            "takeaway": (
                "Teams that beat the line in one season are not reliably the same teams that "
                "beat it the next." if lasting == 0
                else "At least one pair of seasons shows more than a weak carry-over."
            ),
            "note": "Carry-over, full seasons: " + ", ".join(
                        f"{p} {charts.fmt(c, 'correlation')}"
                        for p, c in zip(v["carry_pairs"], v["carry"]))
                    + f" (0 = no link). Early read, {v['carry_pairs'][-1]}: "
                    + f"{charts.fmt(v['carry_early'], 'correlation')}, a small sample.",
            "button": "Explore Team Performance",
        },
        {
            "page": "on-field", "icon": "query_stats", "title": "In-Game Insights",
            "label": "Correlation: per-play efficiency and cover rate",
            "value": charts.fmt(v["efficiency"], "correlation"),
            "takeaway": (
                "Per-play efficiency goes with covering in the same season, but it did not "
                f"predict next season's covers ({charts.fmt(v['efficiency_next'], 'correlation')}), "
                "so it is not a reliable betting advantage."
            ),
            "note": "0 = no link, 1 = perfect link",
            "button": "Explore In-Game Insights",
        },
    ]


def review_the_play(cards: list[dict], pages: dict) -> None:
    st.header("Review the Play", anchor=False)
    st.markdown("Four replay angles behind the ruling. Open any one to see the full evidence.")
    for start in (0, 2):
        for offset, column in enumerate(st.columns(2)):
            angle, card = start + offset + 1, cards[start + offset]
            with column.container(border=True, key=f"angle_{angle}", height="stretch"):
                st.markdown(f":material/{card['icon']}: **Replay angle {angle}**")
                st.subheader(card["title"], anchor=False)
                st.metric(card["label"], card["value"])
                st.markdown(card["takeaway"])
                st.caption(card["note"])
                if st.button(card["button"], key=f"open_{angle}", type="primary",
                             icon=":material/arrow_forward:", icon_position="right"):
                    st.switch_page(pages[card["page"]])


@st.fragment  # moving a slider redraws this section only
def make_the_call() -> None:
    """A made-up cover rate against the spec's luck range. Uses no game data."""
    st.header("Make the Call", anchor=False)
    st.markdown("Would you call it skill or luck? Set a cover rate and a number of games.")
    controls, picture = st.columns([1, 2], gap="large")
    with controls:
        percent = st.slider("Hypothetical cover rate", 30.0, 70.0, 55.0, 0.5,
                            format="%.1f%%", key="call_rate")
        games = st.slider("Number of games", 20, 1000, 130, 10, key="call_games")
    rate = percent / 100
    half = 1.96 * (0.25 / games) ** 0.5  # spec.md, Luck range
    low, high = charts.fmt(0.5 - half, "percent"), charts.fmt(0.5 + half, "percent")
    within = 0.5 - half <= rate <= 0.5 + half
    row = f"{percent:.1f}% over {games:,} games"
    with picture:
        fig = charts.dot_range(
            pd.DataFrame({"row": [row], "rate": [rate], "games": [games]}),
            "row", "rate", "games", highlight=[] if within else [row],
        )
        # A fixed scale, so the shaded range visibly narrows as games are added.
        fig.update_xaxes(range=[0.25, 0.75])
        fig.update_yaxes(showticklabels=False)
        fig.update_traces(marker_color=TURF_BAND, selector={"type": "bar"})
        fig.update_layout(height=170, margin={"l": 10, "r": 10})
        charts.show(fig)
        st.markdown(
            f"**{'Within' if within else 'Outside'} the luck range.** Over {games:,} games, "
            f"a 50% record lands between {low} and {high} about 95% of the time, so "
            f"{percent:.1f}% "
            + ("could reasonably be chance." if within
               else "is hard to put down to chance alone.")
        )
    st.caption(
        "Illustrative statistical tool: the inputs are made up. It is not a prediction, and "
        "a result outside the luck range is not evidence of profitability. Shaded band: the "
        "luck range. Dashed line: 50%."
    )


def playbook() -> None:
    st.header("The Original Playbook", anchor=BRIEF_ANCHOR)
    with st.container(border=True, key="brief"):
        # Two trailing spaces keep the brief's own line breaks (From, To, Subject).
        st.markdown(BRIEF.read_text(encoding="utf-8").replace("\n", "  \n"))


def show(pages: dict) -> None:
    """The whole homepage. pages: url path -> st.Page, for the cards' buttons."""
    st.html(STYLE)
    hero()
    v = load()
    lasting = sum(abs(c) >= WEAK for c in v["carry"])
    ruling(v, lasting)
    st.space("small")
    review_the_play(evidence(v, lasting), pages)
    st.space("small")
    make_the_call()
    st.space("small")
    playbook()
