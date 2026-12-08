"""The cover page's answer: three tests for a lasting pattern."""

import streamlit as st

from dashboard import charts, db, metrics


@st.cache_data(ttl=600)
def load() -> dict:
    engine = db.get_engine()
    seasons = metrics.favorite_cover_rate(engine)
    situations = metrics.situation_cover_rate(engine)
    situations = situations[situations["season"].isna()]
    carry = metrics.team_cover_carry_over(engine)

    def outside(df):
        return int(((df["cover_rate"] < df["luck_low"]) | (df["cover_rate"] > df["luck_high"])).sum())

    # How far from 50% an all-season rate must sit to stand out from luck.
    margins = (situations["luck_high"] - 0.5) * 100

    return {
        "margin_low": float(margins.min()), "margin_high": float(margins.max()),
        "seasons_outside": outside(seasons), "seasons": len(seasons),
        "situations_outside": outside(situations), "situations": len(situations),
        "carry": [float(c) for c in carry["correlation"]],
    }


def show() -> None:
    v = load()
    # 0.2: the same "near zero" line screen 3 uses.
    lasting = sum(abs(c) >= 0.2 for c in v["carry"])
    if v["seasons_outside"] == 0 and v["situations_outside"] == 0 and lasting == 0:
        st.header("Don't launch: we found no betting pattern we can tell apart from luck.")
    else:
        st.header("Not settled: at least one test now shows something beyond luck.")

    st.markdown(
        "**What this does not prove:** a small edge could still be hiding. Over all "
        f"seasons, a situation's cover rate has to sit {v['margin_low']:.1f} to "
        f"{v['margin_high']:.1f} points from 50% before we can tell it from luck."
    )

    tiles = [
        ("Seasons where favorites beat luck", f"{v['seasons_outside']} of {v['seasons']}",
         "2023 to 2026 (through week 9)"),
        ("Game situations that beat luck", f"{v['situations_outside']} of {v['situations']}",
         "Home, rest, division, indoors"),
        ("Season pairs where winning teams repeated", f"{lasting} of {len(v['carry'])}",
         "Carry-over: " + ", ".join(charts.fmt(c, "correlation") for c in v["carry"])
         + " (0 = no link)"),
    ]
    for column, (label, value, note) in zip(st.columns(len(tiles)), tiles):
        with column.container(border=True):
            st.metric(label, value)
            st.caption(note)
