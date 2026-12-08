"""The Beat the Line dashboard. Run it with:  streamlit run streamlit_app.py

The app opens on the homepage (dashboard/home.py): the ruling, the evidence
behind it, and the stakeholder brief, word for word. The screens that answer the brief's questions are built
as design.md draws them, one Issue at a time.

Rule for a public app on a shared login: no box where a viewer can type SQL.
Filters (dropdowns, sliders, dates) pass values to the queries as parameters.
"""

from pathlib import Path

import streamlit as st

from dashboard import home

ROOT = Path(__file__).parent

st.set_page_config(
    page_title="Beat the Line",
    page_icon=str(ROOT / "assets" / "endzone_mark.png"),
    layout="wide",
)
# Endzone Football's logo, from its brand sheet, in the top-left corner.
st.logo(str(ROOT / "assets" / "endzone_logo.png"), size="large")


def cover() -> None:
    """The homepage (design.md, Cover); its cards open the four screens."""
    home.show({page.url_path: page for page in pages})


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
