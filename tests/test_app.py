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


# --- Issue #18: screen 2, Where does the market get it wrong? --------------

import base64
import json
import re

import numpy as np

import pytest

SCREEN2 = ROOT / "screens" / "situations.py"


@pytest.fixture(scope="module")
def screen2(engine):
    """Screen 2 as a viewer sees it at the defaults (all games, all seasons)."""
    at = AppTest.from_file(str(SCREEN2), default_timeout=60)
    at.run()
    assert not at.exception, [e.value for e in at.exception]
    return at


def chart_spec(at: AppTest) -> dict:
    charts = at.get("plotly_chart")
    assert len(charts) == 1, "screen 2 draws one chart"
    return json.loads(charts[0].proto.spec)


def values(arr) -> list[float]:
    """A chart's numbers, whether plotly wrote them as a list or packed them."""
    if isinstance(arr, dict):
        return np.frombuffer(base64.b64decode(arr["bdata"]), dtype=arr["dtype"]).tolist()
    return list(arr)


def chart_rates(at: AppTest) -> dict[str, float]:
    """situation label -> the dot's rate, read from the drawn chart."""
    dots = [t for t in chart_spec(at)["data"] if t["type"] == "scatter"][0]
    return dict(zip(dots["y"], values(dots["x"])))


def test_ac7_screen2_situation_rates(screen2):
    """AC-7: home team 49.7% (939); shorter rest 47.4% (365); underdog in
    division games 52.1% (330) and non-division 47.2% (636); home indoors
    47.2% (303) and outdoors 50.9% (636)."""
    expected = {
        "Home team (939 games)": 0.497,
        "Team on shorter rest (365 games)": 0.474,
        "Underdog, division games (330 games)": 0.521,
        "Underdog, non-division games (636 games)": 0.472,
        "Home team, indoors (303 games)": 0.472,
        "Home team, outdoors (636 games)": 0.509,
    }
    shown = chart_rates(screen2)
    assert set(shown) == set(expected)
    for label, rate in expected.items():
        assert round(shown[label], 3) == rate, label
    home_tile = [m for m in screen2.metric if m.label == "Home team cover rate"][0]
    assert home_tile.value == "49.7%"


def test_ac9_screen2_same_lean_table(screen2):
    """AC-9: no situation covers on the same side of 50% in all three of 2023,
    2024 and 2025 (shorter rest reads 48.0%, 56.0%, 45.5%)."""
    tables = screen2.dataframe
    assert len(tables) == 1
    t = tables[0].value
    assert list(t["Situation"]) == [
        "Home team", "Team on shorter rest", "Underdog, division games",
        "Underdog, non-division games", "Home team, indoors", "Home team, outdoors",
    ]
    assert (t["Same side all three seasons?"] == "No").all()
    rest = t[t["Situation"] == "Team on shorter rest"].iloc[0]
    assert (rest["2023"], rest["2024"], rest["2025"]) == ("48.0%", "56.0%", "45.5%")
    tile = [m for m in screen2.metric if m.label == "Same lean in all three full seasons"][0]
    assert tile.value == "0 of 6"


def test_ac10_screen2_names_tie(screen2):
    """AC-10: nothing lies outside its luck range, and the two furthest from
    50% are named as tied: non-division underdogs (47.17%, 636 games, +/-3.9)
    and indoor home teams (47.19%, 303 games, +/-5.6)."""
    tile = [m for m in screen2.metric if m.label == "Situations outside their luck range"][0]
    assert tile.value == "0 of 6"
    furthest = [m for m in screen2.metric if m.label == "Furthest situation from 50%"][0]
    assert furthest.value == "47.2%"
    headline = " ".join(s.value for s in screen2.subheader)
    assert "non-division" in headline and "indoor" in headline and "tied" in headline
    # Highlighted (accent) dots are exactly the two tied situations.
    dots = [t for t in chart_spec(screen2)["data"] if t["type"] == "scatter"][0]
    accent = {y for y, c in zip(dots["y"], dots["marker"]["color"]) if c == "#1F5FA8"}
    assert accent == {"Underdog, non-division games (636 games)", "Home team, indoors (303 games)"}
    # Luck ranges: 636 games -> +/-3.9 points, 303 games -> +/-5.6 points.
    bars = [t for t in chart_spec(screen2)["data"] if t["type"] == "bar"][0]
    half = dict(zip(bars["y"], [w / 2 * 100 for w in values(bars["x"])]))
    assert round(half["Underdog, non-division games (636 games)"], 1) == 3.9
    assert round(half["Home team, indoors (303 games)"], 1) == 5.6


def test_ac20_screen2_2026_label(screen2):
    """AC-20: wherever screen 2 shows 2026, it reads '2026 (through week 9)'."""
    text = " ".join(
        [m.value for m in screen2.markdown] + [c.value for c in screen2.caption]
        + [s.value for s in screen2.subheader] + [h.value for h in screen2.header]
    )
    assert "2026" in text, "the all-seasons figures must say they include 2026"
    assert not re.search(r"2026(?! \(through week 9\))", text)
