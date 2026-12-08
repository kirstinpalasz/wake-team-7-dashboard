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

BRIEF = Path(__file__).parent / "briefs" / "stakeholder-email.md"

st.set_page_config(page_title="Beat the Line", layout="wide")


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
    st.Page(cover, title="Cover", url_path="cover", default=True),
    st.Page(
        "screens/accuracy.py",
        title="1. How accurate is the market?",
        url_path="accuracy",
    ),
    st.Page(
        "screens/situations.py",
        title="2. Where does the market get it wrong?",
        url_path="situations",
    ),
    st.Page(
        "screens/teams.py",
        title="3. Which teams beat the market?",
        url_path="teams",
    ),
    st.Page(
        "screens/on_field.py",
        title="4. What explains it on the field?",
        url_path="on-field",
    ),
]
st.navigation(pages).run()
