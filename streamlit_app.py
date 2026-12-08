"""The Beat the Line dashboard. Run it with:  streamlit run streamlit_app.py

The app opens on the cover page: the database's name and the stakeholder
brief, word for word. The screens that answer the brief's questions are built
as design.md draws them, one Issue at a time.

Rule for a public app on a shared login: no box where a viewer can type SQL.
Filters (dropdowns, sliders, dates) pass values to the queries as parameters.
"""

from pathlib import Path

import streamlit as st

from dashboard import verdict

ROOT = Path(__file__).parent
BRIEF = ROOT / "briefs" / "stakeholder-email.md"

st.set_page_config(
    page_title="Beat the Line",
    page_icon=str(ROOT / "assets" / "endzone_mark.png"),
    layout="wide",
)
# Endzone Football's logo, from its brand sheet, in the top-left corner.
st.logo(str(ROOT / "assets" / "endzone_logo.png"), size="large")


def cover() -> None:
    """The cover page: no filters, tiles or charts (design.md, Cover)."""
    st.title("Beat the Line")
    st.markdown("Database: `endzone`")
    verdict.show()
    st.divider()
    st.subheader("The question we were asked")
    # Two trailing spaces keep the brief's own line breaks (From, To, Subject).
    st.markdown(BRIEF.read_text(encoding="utf-8").replace("\n", "  \n"))


pages = [
    st.Page(cover, title="Home", url_path="cover", default=True),
    st.Page(
        "screens/accuracy.py",
        title="Market Efficiencies",
        url_path="accuracy",
    ),
    st.Page(
        "screens/situations.py",
        title="Opportunities for Bettors",
        url_path="situations",
    ),
    st.Page(
        "screens/teams.py",
        title="Team-Level Breakdown",
        url_path="teams",
    ),
    st.Page(
        "screens/on_field.py",
        title="In-Game Insights",
        url_path="on-field",
    ),
]
st.navigation(pages, position="top").run()
