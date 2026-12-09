"""The house style holds: the chart helpers draw what design.md promises.

These run without the database. They guard the rules every view relies on,
so a change to dashboard/charts.py that breaks one shows up here first.
"""

import pandas as pd
from streamlit.testing.v1 import AppTest

from dashboard import charts

REGIONS = pd.DataFrame(
    {"region": ["North", "South", "East", "West"], "sales": [80.0, 830.0, 380.0, 260.0]}
)


def test_numbers_are_written_the_house_way():
    assert charts.fmt(1234.4, "money") == "$1,234"
    assert charts.fmt(5.65, "money") == "$5.65"  # small amounts keep their cents
    assert charts.fmt(1234, "count") == "1,234"
    assert charts.fmt(0.1234, "percent") == "12.3%"


def test_ranked_bar_puts_the_largest_on_top_in_the_accent():
    fig = charts.ranked_bar(REGIONS, "region", "sales")
    bar = fig.data[0]
    assert fig.layout.yaxis.categoryorder == "total ascending"  # largest drawn on top
    assert list(bar.y) == ["South", "East", "West", "North"]
    assert list(bar.marker.color) == [charts.ACCENT] + [charts.NEUTRAL] * 3


def test_ranked_bar_can_highlight_another_item():
    fig = charts.ranked_bar(REGIONS, "region", "sales", highlight="North")
    colors = dict(zip(fig.data[0].y, fig.data[0].marker.color))
    assert colors["North"] == charts.ACCENT
    assert colors["South"] == charts.NEUTRAL


def test_ranked_bar_keeps_only_the_top_items():
    fig = charts.ranked_bar(REGIONS, "region", "sales", top=2)
    assert list(fig.data[0].y) == ["South", "East"]


def test_trend_line_labels_the_latest_value():
    months = pd.DataFrame(
        {"month": pd.to_datetime(["2026-02-01", "2026-01-01"]), "orders": [120, 100]}
    )
    fig = charts.trend_line(months, "month", "orders", kind="count")
    assert fig.layout.annotations[0].text == "120"


def test_kpi_row_shows_each_tile_with_its_comparison():
    def page():
        from dashboard import charts

        charts.kpi_row(
            [
                {"label": "Revenue", "value": 2328.6, "kind": "money", "delta": 12.9, "versus": "vs last year"},
                {"label": "Customers", "value": 59, "kind": "count"},
            ]
        )

    app = AppTest.from_function(page).run()
    assert [m.value for m in app.metric] == ["$2,329", "59"]
    assert app.metric[0].delta == "+$13 vs last year"


def test_season_names_all_stay_on_the_axis():
    seasons = ["2023", "2024", "2025", "2026 (wk 1–9)"]
    df = pd.DataFrame({"season": seasons, "rate": [0.52, 0.53, 0.49, 0.51], "games": [271, 281, 284, 130]})

    dots = charts.dot_range(df, "season", "rate", "games")
    line = charts.trend_line(df, "season", "rate", kind="percent")

    assert dots.layout.yaxis.type == "category"
    assert list(dots.layout.yaxis.categoryarray) == seasons[::-1]
    assert line.layout.xaxis.type == "category"
    assert list(line.data[0].x) == seasons


# --- Red-to-green gradient for rate tables (screen 3, season table) ---------

def test_rate_color_runs_red_through_white_to_green():
    """0% is the red end, 50% plain white, 100% the green end, and colors in
    between blend step by step (a higher rate is never redder)."""
    assert charts.rate_color(0.0) == charts.GRADIENT_LOW
    assert charts.rate_color(0.5) == charts.GRADIENT_MID
    assert charts.rate_color(1.0) == charts.GRADIENT_HIGH
    rgb = lambda c: tuple(int(c[i:i + 2], 16) for i in (1, 3, 5))  # noqa: E731
    # From 0% to 50% the cell whitens (green channel rises); from 50% to 100%
    # it greens (red channel falls). Never a step backwards.
    rising = [rgb(charts.rate_color(r / 20))[1] for r in range(11)]
    falling = [rgb(charts.rate_color(r / 20))[0] for r in range(10, 21)]
    assert rising == sorted(rising) and falling == sorted(falling, reverse=True)
    # Below 50% the cell leans red (red channel above green); above, green.
    lo, hi = rgb(charts.rate_color(0.3)), rgb(charts.rate_color(0.7))
    assert lo[0] > lo[1] and hi[1] > hi[0]
    # Out-of-range and missing values do not fail.
    assert charts.rate_color(1.5) == charts.GRADIENT_HIGH
    assert charts.rate_color(float("nan")) == ""


def test_gradient_table_colors_each_cell_by_its_rate():
    """The styled table keeps the text as shown and gives each cell the
    background for its own rate; the label column stays plain."""
    text = pd.DataFrame({"Team": ["DET", "TEN"], "2023": ["70.0% (20 games)", "20.0% (5 games)"]})
    rates = pd.DataFrame({"2023": [0.70, 0.20]})
    styled = charts.gradient_table(text, rates)
    html = styled.to_html()
    assert "70.0% (20 games)" in html and "20.0% (5 games)" in html
    for rate in (0.70, 0.20):
        assert f"background-color: {charts.rate_color(rate)}" in html
    css = styled._compute().ctx
    team_col = list(text.columns).index("Team")
    assert all(not css.get((r, team_col)) for r in range(len(text)))


def test_ranked_bar_takes_item_colors():
    """Given a color per item, each bar takes its own color; items without
    one fall back to the neutral gray."""
    colors = {"South": "#123456", "East": "#ABCDEF"}
    fig = charts.ranked_bar(REGIONS, "region", "sales", colors=colors)
    bar = fig.data[0]
    shown = dict(zip(bar.y, bar.marker.color))
    assert shown["South"] == "#123456" and shown["East"] == "#ABCDEF"
    assert shown["West"] == charts.NEUTRAL


def test_every_team_has_a_color():
    """All 32 teams in the data have a primary color, written #RRGGBB."""
    teams = ["ARI", "ATL", "BAL", "BUF", "CAR", "CHI", "CIN", "CLE", "DAL", "DEN",
             "DET", "GB", "HOU", "IND", "JAX", "KC", "LA", "LAC", "LV", "MIA", "MIN",
             "NE", "NO", "NYG", "NYJ", "PHI", "PIT", "SEA", "SF", "TB", "TEN", "WAS"]
    for team in teams:
        color = charts.TEAM_COLORS[team]
        assert len(color) == 7 and color.startswith("#"), team


def test_rate_text_color_runs_red_through_gray_to_green():
    """For text: red at 0%, gray at 50%, green at 100%, dark enough to read."""
    assert charts.rate_text_color(0.0) == charts.NEGATIVE
    assert charts.rate_text_color(0.5) == charts.DOT
    assert charts.rate_text_color(1.0) == charts.ACCENT


# --- Beat the Line fixes: room for labels, one tooltip style, worst first ---

def test_every_chart_leaves_room_for_labels_and_shares_one_tooltip():
    """No chart pins its left margin to 0 (long labels were cut off): the
    axes grow to fit their labels, and every tooltip is the same white box."""
    fig = charts.ranked_bar(REGIONS, "region", "sales")
    assert fig.layout.margin.l >= 8
    assert fig.layout.yaxis.automargin and fig.layout.xaxis.automargin
    assert fig.layout.hoverlabel.bgcolor == "white"
    assert fig.layout.hoverlabel.font.color == charts.TEXT


def test_ranked_bar_worst_first():
    """worst_first takes the smallest items and puts the smallest on top."""
    fig = charts.ranked_bar(REGIONS, "region", "sales", top=2, worst_first=True)
    assert set(fig.data[0].y) == {"North", "West"}
    assert fig.layout.yaxis.categoryorder == "total descending"


def test_gradient_table_mutes_thin_cells():
    """A cell marked thin keeps its text but gets gray type and no tint."""
    text = pd.DataFrame({"Team": ["A", "B"], "2023": ["70.0% (20 games)", "11.1% (9 games)"]})
    rates = pd.DataFrame({"2023": [0.7, 0.111]})
    thin = pd.DataFrame({"2023": [False, True]})
    styles = charts.gradient_table(text, rates, thin)._compute().ctx
    first = dict(styles[(0, 1)])
    second = dict(styles[(1, 1)])
    assert first["background-color"] == charts.rate_color(0.7)
    assert "background-color" not in second and second["color"] == charts.NEUTRAL


def test_spread_color_stretches_to_the_range():
    """A value's shade on a range of its own: white at the reference, full
    red or green at `reach` from it, the rest in proportion."""
    assert charts.spread_color(0.462, 0.5, 0.038) == charts.GRADIENT_LOW
    assert charts.spread_color(0.538, 0.5, 0.038) == charts.GRADIENT_HIGH
    assert charts.spread_color(0.5, 0.5, 0.038) == charts.GRADIENT_MID
    near, far = charts.spread_color(0.498, 0.5, 0.038), charts.spread_color(0.462, 0.5, 0.038)
    assert sum(int(near[i:i + 2], 16) for i in (1, 3, 5)) > sum(int(far[i:i + 2], 16) for i in (1, 3, 5))


def test_histogram_reference_labels_sit_at_different_heights():
    """With the average close to 0, the two line labels must not overlap:
    the average's label sits a line below the 0 label."""
    bins = pd.DataFrame({"bin_start": [-2, 0], "games": [10, 12]})
    fig = charts.histogram(bins, "bin_start", "games", 2, "x", mean=0.7)
    notes = {a.text: a for a in fig.layout.annotations}
    zero, avg = notes["0: line exactly right"], notes["average +0.7"]
    assert (zero.yshift or 0) != (avg.yshift or 0)


def test_chance_dots_legend_entries_spaced():
    """The legend gives each entry room, so the two names don't run together."""
    df = pd.DataFrame({"row": ["2023"], "rate": [0.5], "n": [271]})
    fig = charts.chance_dots(df, "row", "rate", "n", name="Favorite cover rate")
    assert fig.layout.legend.entrywidth and fig.layout.legend.entrywidth >= 200
