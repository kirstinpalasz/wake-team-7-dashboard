"""Every headline, number tile, and chart on the dashboard, in one house style.

design.md states the style rules in words; this module is where they live in
code. Views call these helpers instead of drawing charts directly, so a view
built by any teammate, in any session, looks like the rest of the dashboard.
To change the look, change the rule in design.md and the matching line here
(and the theme in .streamlit/config.toml), never one view at a time.
In Make it yours the look is the team's to change: change it here and in
design.md in the same commit.

Number kinds: "money" ($1,234, or $5.65 under $10), "count" (1,234),
"percent" (12.3%, from a fraction such as 0.123), "points" (9.49),
"correlation" (-0.08).
"""

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

# The accent marks what the headline is about; everything else is neutral.
# Red is kept for a loss or a miss. The accent matches primaryColor in
# .streamlit/config.toml. Colors are Endzone Football's: Turf for the accent,
# Night for text, Chalk behind the charts.
ACCENT = "#1F7A4D"
NEUTRAL = "#B4BAC1"
NEGATIVE = "#B23B3B"
TEXT = "#0F1A14"
CHALK = "#F4F6F1"
BAND = "#E3E6E9"  # the shaded luck range behind a rate
DOT = "#6B7480"  # neutral gray for a dot, dark enough to read on the band

# d3 formats for chart labels, Python formats for headline numbers. Money
# under $10 keeps its cents: a $5.65 average order must not read as $6.
_D3 = {"money": "$,.0f", "count": ",.0f", "percent": ".1%", "cents": "$,.2f",
       "points": ".2f", "correlation": ".2f"}
_PY = {"money": "${:,.0f}", "count": "{:,.0f}", "percent": "{:.1%}", "cents": "${:,.2f}",
       "points": "{:.2f}", "correlation": "{:.2f}"}


def _kind(kind: str, largest: float) -> str:
    return "cents" if kind == "money" and abs(largest) < 10 else kind


def fmt(value, kind: str) -> str:
    """One number written the house way, for headlines and captions.
    "per100" is a profit per $100 bet with its sign: "+$19.62", "−$41.90"."""
    if kind == "per100":
        return f"{'+' if float(value) >= 0 else '−'}${abs(float(value)):,.2f}"
    return _PY[_kind(kind, float(value))].format(float(value))


def headline(takeaway: str, note: str = "") -> None:
    """A section's headline: the takeaway as a sentence, then what it measures.

    takeaway: the answer, with its number ("The South earns 35% of sales").
    note: the metric, its period, and its filters, from the spec.
    """
    st.subheader(takeaway)
    if note:
        st.caption(note)


def takeaway(sentence: str) -> None:
    """The one sentence a screen opens with: its main answer."""
    st.header(sentence)


def kpi_row(tiles: list[dict]) -> None:
    """A row of headline numbers, each against a comparison.

    Each tile is {"label", "value", "kind"} plus, optionally, "delta" (the
    change against the comparison, same kind, written to the same precision
    as the value) and "versus" (what it is compared with, such as "vs last
    year"). "of" writes a count out of a total ("0 of 6"). "neutral" keeps
    the change gray, for a change that is neither good nor bad. "note" puts
    plain words under the number in place of a change ("128 team-seasons").
    "tone" ("good" or "bad") shows that note in green or red.
    """
    for column, tile in zip(st.columns(len(tiles)), tiles):
        delta = None
        if tile.get("delta") is not None:
            sign = "+" if float(tile["delta"]) >= 0 else "-"
            precision = _kind(tile["kind"], float(tile["value"]))
            delta = sign + _PY[precision].format(abs(float(tile["delta"])))
            if tile.get("versus"):
                delta += f" {tile['versus']}"
        value = fmt(tile["value"], tile["kind"])
        if tile.get("of") is not None:
            value += f" of {fmt(tile['of'], tile['kind'])}"
        note = tile.get("note")
        tone = tile.get("tone")  # "good" or "bad": the note shows green or red
        if tone:
            # The note never starts with a minus, so "normal" shows it green
            # and "inverse" shows it red; the words still say which is which.
            color = "normal" if tone == "good" else "inverse"
        else:
            color = "off" if note or tile.get("neutral") else "normal"
        column.metric(
            tile["label"], value, note or delta,
            delta_color=color,
            delta_arrow="off" if note else "auto",
        )


def ranked_bar(
    df: pd.DataFrame,
    label: str,
    value: str,
    kind: str = "money",
    highlight: str | None = None,
    top: int = 10,
) -> go.Figure:
    """Items ranked by size: horizontal bars, largest at the top.

    The highlighted item (the largest, unless named) gets the accent color;
    the rest stay neutral. Each bar carries its value, so the chart needs no
    axis numbers or gridlines.
    """
    data = df.nlargest(top, value)
    focus = highlight if highlight is not None else data.iloc[0][label]
    colors = [ACCENT if item == focus else NEUTRAL for item in data[label]]
    d3 = _D3[_kind(kind, data[value].abs().max())]
    fig = px.bar(data, x=value, y=label, orientation="h")
    fig.update_traces(
        marker_color=colors,
        texttemplate=f"%{{x:{d3}}}",
        textposition="outside",
        cliponaxis=False,
        hovertemplate=f"%{{y}}: %{{x:{d3}}}<extra></extra>",
    )
    fig.update_yaxes(categoryorder="total ascending", title=None)
    fig.update_xaxes(visible=False, rangemode="tozero")
    return _house(fig, height=max(240, 34 * len(data) + 60))


def trend_line(
    df: pd.DataFrame, date: str, value: str, kind: str = "money", from_zero: bool = False
) -> go.Figure:
    """Change over time: one line in the accent color, the latest value labeled.

    from_zero starts the scale at zero, so a small change does not look steep.
    """
    data = df.sort_values(date)
    d3 = _D3[_kind(kind, data[value].abs().max())]
    fig = px.line(data, x=date, y=value)
    fig.update_traces(
        line={"color": ACCENT, "width": 3},
        hovertemplate=f"%{{x}}: %{{y:{d3}}}<extra></extra>",
    )
    last = data.iloc[-1]
    fig.add_annotation(
        x=last[date], y=last[value], text=fmt(last[value], kind),
        showarrow=False, xanchor="left", xshift=8, font={"color": ACCENT, "size": 14},
    )
    fig.update_xaxes(title=None, showgrid=False)
    if pd.api.types.is_string_dtype(data[date]):
        # Names such as "2023" and "2026 (through week 9)": without this the
        # axis reads them as numbers and drops the ones that are not.
        fig.update_xaxes(type="category", range=[-0.25, len(data) - 0.75])
    fig.update_yaxes(title=None, tickformat=d3, gridcolor="#ECEEF1")
    if from_zero:
        fig.update_yaxes(rangemode="tozero")
    return _house(fig, height=320)


def dot_range(
    df: pd.DataFrame,
    label: str,
    rate: str,
    games: str,
    highlight: list[str] | None = None,
) -> go.Figure:
    """Rates against chance: a dot per item over its shaded luck range.

    The luck range is 50% +/- 1.96 x sqrt(0.25 / games). Rows keep the order
    they arrive in, first at the top. Highlighted items get the accent color.
    """
    focus = highlight or []
    luck = 1.96 * (0.25 / df[games]) ** 0.5
    fig = go.Figure()
    fig.add_bar(
        y=df[label], x=2 * luck, base=0.5 - luck, orientation="h", width=0.5,
        marker_color=BAND, customdata=list(zip(0.5 - luck, 0.5 + luck, df[games])),
        hovertemplate="Luck range %{customdata[0]:.1%} to %{customdata[1]:.1%}"
        " (%{customdata[2]:,} games)<extra></extra>",
    )
    fig.add_scatter(
        y=df[label], x=df[rate], mode="markers+text",
        marker={"size": 14, "color": [ACCENT if i in focus else DOT for i in df[label]]},
        text=[fmt(v, "percent") for v in df[rate]], textposition="top center",
        cliponaxis=False, hovertemplate="%{y}: %{x:.1%}<extra></extra>",
    )
    fig.add_vline(x=0.5, line={"color": TEXT, "width": 1, "dash": "dash"})
    reach = max(float(luck.max()), float((df[rate] - 0.5).abs().max())) + 0.02
    fig.update_xaxes(range=[0.5 - reach, 0.5 + reach], tickformat=".0%", showgrid=False, title=None)
    # type="category" keeps a label such as "2023" from being read as a number.
    fig.update_yaxes(
        type="category", categoryorder="array",
        categoryarray=list(df[label])[::-1], title=None,
    )
    return _house(fig, height=max(240, 62 * len(df) + 60))


def role_dots(
    df: pd.DataFrame,
    label: str,
    favorite: str,
    underdog: str,
    kind: str,
    reference: float,
    measure: str,
    games: tuple[str, str] | None = None,
    total: str | None = None,
) -> go.Figure:
    """One row per item, two dots joined by a thin line: the favorite's value
    in the accent color, the underdog's in neutral gray, against a dashed
    reference line (50% for a cover rate, $0 for profit). A legend names the
    two dots, so color never carries the meaning alone. Rows keep the order
    they arrive in, first at the top. `games` names the columns holding each
    dot's game count, for the hover text. `total`, if given, names a column
    whose value is written at the right end of each row ("+$19.62"), under
    an "Overall" heading. `measure` is stored in the layout's meta so tests
    can tell the charts apart.
    """
    d3 = _D3["cents" if kind == "money" else kind]
    xs, ys = [], []
    for item, a, b in zip(df[label], df[favorite], df[underdog]):
        xs += [a, b, None]
        ys += [item, item, None]
    fig = go.Figure()
    fig.add_scatter(x=xs, y=ys, mode="lines", line={"color": NEUTRAL, "width": 2},
                    hoverinfo="skip", showlegend=False)
    for column, name, color, count in [
        (favorite, "As favorite", ACCENT, games[0] if games else None),
        (underdog, "As underdog", DOT, games[1] if games else None),
    ]:
        extra = " (%{customdata:,} games)" if count else ""
        fig.add_scatter(
            x=df[column], y=df[label], mode="markers", name=name,
            marker={"size": 10, "color": color},
            customdata=df[count] if count else None,
            hovertemplate=f"%{{y}} {name.lower()}: %{{x:{d3}}}{extra}<extra></extra>",
        )
    fig.add_vline(x=reference, line={"color": TEXT, "width": 1, "dash": "dash"})
    fig.update_xaxes(tickformat=_D3[kind], showgrid=False, title=None)
    fig.update_yaxes(type="category", categoryorder="array",
                     categoryarray=list(df[label])[::-1], title=None)
    fig = _house(fig, height=max(240, 22 * len(df) + 80))
    fig.update_layout(
        showlegend=True, meta={"measure": measure},
        legend={"orientation": "h", "x": 0, "y": 1.0, "yanchor": "bottom"},
        margin={"l": 0, "r": 80 if total else 20, "t": 30, "b": 0},
    )
    if total:
        for item, value in zip(df[label], df[total]):
            sign = "+" if value >= 0 else "−"
            text = f"{sign}${abs(value):,.2f}" if kind == "money" else fmt(value, kind)
            fig.add_annotation(
                x=1.0, xref="paper", xanchor="left", xshift=10, y=item, yref="y",
                text=text, showarrow=False,
                font={"color": ACCENT if value >= 0 else NEGATIVE, "size": 13},
            )
        fig.add_annotation(
            x=1.0, xref="paper", xanchor="left", xshift=10, y=1.0, yref="paper",
            yanchor="bottom", text="<b>Overall</b>", showarrow=False, font={"size": 13},
        )
    return fig


def spread_line(df: pd.DataFrame) -> go.Figure:
    """One team's spread game by game: a thin gray line through the games in
    date order, a dot per game in the accent color where the team covered,
    red where it did not and gray on a push, and a dashed line at 0 (a pick).
    Expects team_games' columns. A legend names the three dots, so color
    never carries the meaning alone.
    """
    hover = [
        f"{label} {'vs' if home else 'at'} {opp}: spread {spread:+.1f}, "
        f"{'won' if margin > 0 else 'lost' if margin < 0 else 'tied'} by {abs(margin)}"
        for label, home, opp, spread, margin in zip(
            df["label"], df["home"], df["opponent"], df["spread"], df["margin"])
    ]
    fig = go.Figure()
    fig.add_scatter(x=df["label"], y=df["spread"], mode="lines",
                    line={"color": NEUTRAL, "width": 2}, hoverinfo="skip", showlegend=False)
    outcome = df["covered"]
    for name, keep, color in [
        ("Covered", outcome == 1, ACCENT),
        ("Did not cover", outcome == 0, NEGATIVE),
        ("Push", outcome.isna(), DOT),
    ]:
        fig.add_scatter(
            x=df.loc[keep, "label"], y=df.loc[keep, "spread"], mode="markers", name=name,
            marker={"size": 9, "color": color},
            text=[h for h, k in zip(hover, keep) if k],
            hovertemplate=f"%{{text}} ({name.lower()})<extra></extra>",
        )
    fig.add_hline(y=0, line={"color": TEXT, "width": 1, "dash": "dash"})
    # Label every sixth week (1, 7, 13, 19) so the axis stays readable; every
    # game keeps its dot and its hover text.
    ticks = [label for label, week in zip(df["label"], df["week"]) if week % 6 == 1]
    fig.update_xaxes(type="category", categoryorder="array", categoryarray=list(df["label"]),
                     tickmode="array", tickvals=ticks, ticktext=ticks,
                     showgrid=False, title=None, tickangle=-45)
    fig.update_yaxes(title="Spread (negative = favored)", tickformat="+.1f",
                     gridcolor="#ECEEF1", zeroline=False)
    fig = _house(fig, height=380)
    fig.update_layout(
        showlegend=True, meta={"measure": "team spread"},
        legend={"orientation": "h", "x": 0, "y": 1.0, "yanchor": "bottom"},
        margin={"l": 0, "r": 20, "t": 30, "b": 0},
    )
    return fig


def scatter(
    df: pd.DataFrame,
    x: str,
    y: str,
    x_title: str,
    y_title: str,
    x_kind: str = "points",
    y_kind: str = "percent",
    name: str | None = None,
) -> go.Figure:
    """Two measures against each other: one accent dot per row."""
    fig = px.scatter(df, x=x, y=y, hover_name=name)
    # Hover text in the axis titles' plain words, never column names.
    who = "<b>%{hovertext}</b><br>" if name else ""
    fig.update_traces(
        marker={"color": ACCENT, "size": 8, "opacity": 0.65},
        hovertemplate=f"{who}{x_title}: %{{x:{_D3[x_kind]}}}<br>"
        f"{y_title}: %{{y:{_D3[y_kind]}}}<extra></extra>",
    )
    fig.update_xaxes(title=x_title, tickformat=_D3[x_kind], showgrid=False)
    fig.update_yaxes(title=y_title, tickformat=_D3[y_kind], gridcolor="#ECEEF1")
    return _house(fig, height=380)


def show(fig: go.Figure) -> None:
    """Put a chart on the page, full width, without the toolbar."""
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})


def nothing_to_show(what: str = "these filters") -> None:
    """The note shown when a filter leaves no rows."""
    st.info(f"No data for {what}. Widen the filters to see results.")


def _house(fig: go.Figure, height: int) -> go.Figure:
    fig.update_layout(
        height=height,
        margin={"l": 0, "r": 60, "t": 10, "b": 0},
        plot_bgcolor=CHALK,
        paper_bgcolor=CHALK,
        font={"color": TEXT, "size": 14},
        showlegend=False,
    )
    return fig
