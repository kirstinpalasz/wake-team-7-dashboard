"""Acceptance tests for the screens, run with Streamlit's own test runner.

Each test opens the app the way a viewer does and reads what is on screen.
"""

from pathlib import Path

from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parent.parent
BRIEF = ROOT / "briefs" / "stakeholder-email.md"


def open_app() -> AppTest:
    at = AppTest.from_file(str(ROOT / "streamlit_app.py"), default_timeout=30)
    at.run()
    return at


def on_screen_text(at: AppTest) -> str:
    parts = [m.value for m in at.markdown] + [t.value for t in at.title]
    return "\n".join(parts)


def test_ac21_cover_page_shows_brief():
    """AC-21: the app opens on a cover page with the database name `endzone`
    and the stakeholder brief word for word, with no filters."""
    at = open_app()
    assert not at.exception, [e.value for e in at.exception]

    shown = on_screen_text(at)
    assert "endzone" in shown

    # Word for word: every line of the brief file appears on screen unchanged.
    lines = [ln.strip() for ln in BRIEF.read_text(encoding="utf-8").splitlines() if ln.strip()]
    missing = [ln for ln in lines if ln not in shown]
    assert not missing, f"Brief lines missing from the cover page: {missing[:3]}"

    # No filters: nothing for the viewer to choose.
    assert len(at.sidebar.selectbox) == 0
    assert len(at.sidebar.multiselect) == 0
    assert len(at.sidebar.slider) == 0
    assert len(at.selectbox) == 0
