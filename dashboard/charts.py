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

import numpy as np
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

# Red-to-green scale for rate tables: 0% red, 50% plain white, 100% green.
# Light enough at both ends for dark text to stay readable on every cell.
GRADIENT_LOW = "#D9776F"
GRADIENT_MID = "#FFFFFF"
GRADIENT_HIGH = "#5FB389"

# Each team's primary color, for charts that name teams (the best and worst
# teams). The database holds no team colors; these are the teams' standard
# primary colors. A chart that uses them says which team each bar is, so the
# color is never the only label.
TEAM_COLORS = {
    "ARI": "#97233F", "ATL": "#A71930", "BAL": "#241773", "BUF": "#00338D",
    "CAR": "#0085CA", "CHI": "#0B162A", "CIN": "#FB4F14", "CLE": "#311D00",
    "DAL": "#003594", "DEN": "#FB4F14", "DET": "#0076B6", "GB": "#203731",
    "HOU": "#03202F", "IND": "#002C5F", "JAX": "#006778", "KC": "#E31837",
    "LA": "#003594", "LAC": "#0080C6", "LV": "#000000", "MIA": "#008E97",
    "MIN": "#4F2683", "NE": "#002244", "NO": "#D3BC8D", "NYG": "#0B2265",
    "NYJ": "#125740", "PHI": "#004C54", "PIT": "#FFB612", "SEA": "#002244",
    "SF": "#AA0000", "TB": "#D50A0A", "TEN": "#4B92DB", "WAS": "#5A1414",
}

# d3 formats for chart labels, Python formats for headline numbers. Money
# under $10 keeps its cents: a $5.65 average order must not read as $6.
_D3 = {"money": "$,.0f", "count": ",.0f", "percent": ".1%", "cents": "$,.2f",
       "points": ".2f", "correlation": ".2f"}
_PY = {"money": "${:,.0f}", "count": "{:,.0f}", "percent": "{:.1%}", "cents": "${:,.2f}",
       "points": "{:.2f}", "correlation": "{:.2f}"}


def _kind(kind: str, largest: float) -> str:
    return "cents" if kind == "money" and abs(largest) < 10 else kind


def _blend(a: str, b: str, share: float) -> str:
    """The color `share` of the way from a to b (both "#RRGGBB")."""
    ca = [int(a[i:i + 2], 16) for i in (1, 3, 5)]
    cb = [int(b[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x + (y - x) * share):02X}" for x, y in zip(ca, cb))


def rate_color(rate: float) -> str:
    """A rate's place on the red-to-green scale: GRADIENT_LOW at 0%,
    GRADIENT_MID at 50%, GRADIENT_HIGH at 100%, blended in between. Rates
    outside 0 to 1 take the nearer end; a missing rate gets no color ("")."""
    if rate is None or pd.isna(rate):
        return ""
    rate = min(max(float(rate), 0.0), 1.0)
    if rate <= 0.5:
        return _blend(GRADIENT_LOW, GRADIENT_MID, rate / 0.5)
    return _blend(GRADIENT_MID, GRADIENT_HIGH, (rate - 0.5) / 0.5)


def rate_text_color(rate: float) -> str:
    """The red-to-green scale for text, dark enough to read on the page:
    NEGATIVE red at 0%, DOT gray at 50%, the ACCENT green at 100%."""
    rate = min(max(float(rate), 0.0), 1.0)
    if rate <= 0.5:
        return _blend(NEGATIVE, DOT, rate / 0.5)
    return _blend(DOT, ACCENT, (rate - 0.5) / 0.5)


def spread_color(value: float, reference: float, reach: float) -> str:
    """A value's shade on a range of its own: GRADIENT_MID at `reference`,
    full GRADIENT_LOW or GRADIENT_HIGH at `reach` from it (or beyond), the
    rest in proportion. Use it where every value sits close to the
    reference, so the fixed 0%-to-100% scale would leave them all near white."""
    step = (value - reference) / (reach or 1.0)
    return rate_color(0.5 + max(-1.0, min(1.0, step)) * 0.5)


def gradient_table(text: pd.DataFrame, rates: pd.DataFrame, thin: pd.DataFrame | None = None):
    """A table to pass to st.dataframe: `text` as shown, each cell whose
    column is in `rates` tinted by its rate on the red-to-green scale (the
    rows of both line up). Other columns, such as a label, stay plain.
    `thin`, if given, is True for cells on too few games: they keep their
    text, in gray, with no tint."""
    def css(frame: pd.DataFrame) -> pd.DataFrame:
        out = pd.DataFrame("", index=frame.index, columns=frame.columns)
        for column in rates.columns:
            muted = thin[column] if thin is not None else [False] * len(rates)
            out[column] = [
                f"color: {NEUTRAL}" if m
                else f"background-color: {c}; color: {TEXT}" if (c := rate_color(r)) else ""
                for r, m in zip(rates[column], muted)
            ]
        return out
    return text.style.apply(css, axis=None)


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


def kpi_row(tiles: list[dict], prefix: str = "") -> None:
    """A row of headline numbers, each against a comparison.

    Each tile is {"label", "value", "kind"} plus, optionally, "delta" (the
    change against the comparison, same kind, written to the same precision
    as the value) and "versus" (what it is compared with, such as "vs last
    year"). "of" writes a count out of a total ("0 of 6"). "neutral" keeps
    the change gray, for a change that is neither good nor bad. "note" puts
    plain words under the number in place of a change ("128 team-seasons").
    "tone" ("good" or "bad") shows that note in green or red.
    "pts" writes the change in points: a percent change as percentage points
    ("+1.1 pts"), a points change with " pts" after it. "help" is the longer
    description, shown as the tile's tooltip. "good" shows the value in the
    accent color, for a value that is good news.
    """
    # Labels and notes wrap onto a second line rather than being cut off.
    _style("[data-testid='stMetricLabel'] div, [data-testid='stMetricDelta'] div"
           " { white-space: normal !important; overflow: visible !important; }")
    for i, (column, tile) in enumerate(zip(st.columns(len(tiles)), tiles)):
        delta = None
        if tile.get("delta") is not None:
            sign = "+" if float(tile["delta"]) >= 0 else "-"
            precision = _kind(tile["kind"], float(tile["value"]))
            if tile.get("pts") and tile["kind"] == "percent":
                shown = f"{abs(float(tile['delta'])) * 100:.1f}"
                # A change that rounds to zero carries no sign: "0.0 pts", not "-0.0".
                delta = f"{'' if float(shown) == 0 else sign}{shown} pts"
            else:
                delta = sign + _PY[precision].format(abs(float(tile["delta"])))
                if tile.get("pts"):
                    delta += " pts"
            if tile.get("versus"):
                delta += f" {tile['versus']}"
        # "text": the value is already written out, such as a range.
        value = tile["value"] if tile["kind"] == "text" else fmt(tile["value"], tile["kind"])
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
        if tile.get("good"):
            column = column.container(key=f"kpi_good_{prefix}{i}")
            _style(f".st-key-kpi_good_{prefix}{i} [data-testid='stMetricValue'] {{ color: {ACCENT}; }}")
        column.metric(
            tile["label"], value, note or delta,
            delta_color=color,
            delta_arrow="off" if note else "auto",
            help=tile.get("help"),
        )


def kpi_cards(cards: list[tuple[str, list[dict], str]]) -> None:
    """The headline numbers as white cards side by side, the same on every
    screen: each card is (title, tiles as kpi_row takes them, a one-line note
    under the numbers, or "")."""
    _style(f"""[class*="st-key-kpi_card_"] {{ background: #FFFFFF; border-top: 0.3rem solid {NEUTRAL}; }}
[class*="st-key-kpi_card_"] [data-testid="stMetricValue"] {{
  font-family: Oswald, sans-serif; font-weight: 700; font-size: 2.2rem;
}}""")
    for i, (box, (title, tiles, note)) in enumerate(zip(st.columns(len(cards)), cards)):
        with box.container(border=True, key=f"kpi_card_{i}", height="stretch"):
            st.subheader(title, anchor=False)
            # One number per line, so labels never crowd each other in a
            # narrow card (the sidebar takes room on every screen).
            for j, tile in enumerate(tiles):
                kpi_row([tile], prefix=f"{i}_{j}_")
            if note:
                st.caption(note)


def eyebrow(text: str) -> None:
    """A small label above a screen's opening sentence, naming its question."""
    _style(f".ez-eyebrow {{ color: {ACCENT}; font-size: 0.8rem; font-weight: 600;"
           " letter-spacing: 0.06em; margin-bottom: -0.6rem; }")
    st.markdown(f'<div class="ez-eyebrow">{text}</div>', unsafe_allow_html=True)


def takeaway_card(text: str) -> None:
    """What the answer means for the decision, in a light green card with a
    dark green left edge, under the screen's opening sentence."""
    _style(".ez-card { background: rgba(31, 122, 77, 0.10); border-left: 5px solid "
           f"{ACCENT}; border-radius: 4px; padding: 0.7rem 1rem; color: {TEXT}; }}")
    st.markdown(f'<div class="ez-card">{text}</div>', unsafe_allow_html=True)


def _style(css: str) -> None:
    """Add a CSS rule to the page (it takes no space on screen)."""
    st.html(f"<style>{css}</style>")


def ranked_bar(
    df: pd.DataFrame,
    label: str,
    value: str,
    kind: str = "money",
    highlight: str | None = None,
    top: int = 10,
    colors: dict[str, str] | None = None,
    worst_first: bool = False,
) -> go.Figure:
    """Items ranked by size: horizontal bars, largest at the top.

    The highlighted item (the largest, unless named) gets the accent color;
    the rest stay neutral. Given `colors` (item -> color), each bar takes its
    own color instead, neutral gray when it has none. Each bar carries its
    value, so the chart needs no axis numbers or gridlines. `worst_first`
    takes the smallest items instead and puts the smallest at the top.
    """
    data = df.nsmallest(top, value) if worst_first else df.nlargest(top, value)
    if colors is not None:
        colors = [colors.get(item, NEUTRAL) for item in data[label]]
    else:
        focus = highlight if highlight is not None else data.iloc[0][label]
        colors = [ACCENT if item == focus else NEUTRAL for item in data[label]]
    d3 = _D3[_kind(kind, data[value].abs().max())]
    fig = px.bar(data, x=value, y=label, orientation="h")
    fig.update_traces(
        marker_color=colors,
        texttemplate=f"%{{x:{d3}}}",
        textposition="outside",
        cliponaxis=False, customdata=[[item] for item in data[label]],
        hovertemplate=f"%{{y}}: %{{x:{d3}}}<extra></extra>",
    )
    order = "total descending" if worst_first else "total ascending"
    fig.update_yaxes(categoryorder=order, title=None)
    fig.update_xaxes(visible=False, rangemode="tozero")
    return _house(fig, height=max(240, 34 * len(data) + 60))


def trend_line(
    df: pd.DataFrame,
    date: str,
    value: str,
    kind: str = "money",
    from_zero: bool = False,
    label_all: bool = False,
    height: int = 320,
) -> go.Figure:
    """Change over time: one line in the accent color, the latest value labeled.

    from_zero starts the scale at zero, so a small change does not look steep.
    label_all labels every point instead of only the latest.
    """
    data = df.sort_values(date)
    d3 = _D3[_kind(kind, data[value].abs().max())]
    fig = px.line(data, x=date, y=value)
    fig.update_traces(
        line={"color": ACCENT, "width": 3},
        hovertemplate=f"%{{x}}: %{{y:{d3}}}<extra></extra>",
    )
    if label_all:
        fig.update_traces(
            mode="lines+markers+text", marker={"color": ACCENT, "size": 7},
            text=[fmt(v, kind) for v in data[value]], textposition="top center",
            textfont={"color": ACCENT, "size": 13}, cliponaxis=False,
        )
    else:
        last = data.iloc[-1]
        fig.add_annotation(
            x=last[date], y=last[value], text=fmt(last[value], kind),
            showarrow=False, xanchor="left", xshift=8, font={"color": ACCENT, "size": 14},
        )
    fig.update_xaxes(title=None, showgrid=False)
    if pd.api.types.is_string_dtype(data[date]):
        # Names such as "2023" and "2026 (wk 1–9)": without this the
        # axis reads them as numbers and drops the ones that are not.
        fig.update_xaxes(type="category", range=[-0.25, len(data) - 0.75])
    fig.update_yaxes(title=None, tickformat=d3, gridcolor="#ECEEF1")
    if from_zero:
        top = float(data[value].max()) * (1.3 if label_all else 1.05)
        fig.update_yaxes(range=[0, top])
    return _house(fig, height=height)


def luck_hover(names, rates, games, who: str, extra=None) -> list[str]:
    """Tooltips for a rate against its luck range, one per row: the name and
    games in bold, how many the side covered, the luck range and whether the
    rate sits inside it. `who` names the side ("Favorite", "Side").
    `extra`, if given, is one more line per row."""
    out = []
    for i, (name, rate, n) in enumerate(zip(names, rates, games)):
        half = 1.96 * (0.25 / n) ** 0.5
        low, high = 0.5 - half, 0.5 + half
        where = "inside" if low <= rate <= high else "outside"
        text = (f"<b>{name}</b><br>{who} covered {round(rate * n):,} of {n:,} ({rate:.1%})"
                f"<br>Luck range {low:.1%} to {high:.1%}: {where}")
        if extra is not None:
            text += f"<br>{extra[i]}"
        out.append(text)
    return out


def dot_range(
    df: pd.DataFrame,
    label: str,
    rate: str,
    games: str,
    highlight: list[str] | None = None,
    extra: list[str] | None = None,
) -> go.Figure:
    """Rates against chance: a dot per item over its shaded luck range.
    `extra`: one more tooltip line per item (such as its rate by season).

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
        cliponaxis=False, customdata=[[item] for item in df[label]],
        hovertext=luck_hover(df[label], df[rate], df[games], "Side", extra),
        hovertemplate="%{hovertext}<extra></extra>",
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


TOTAL_BOX = 72  # px: the width of every total box at the right of role_dots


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
    in the accent green, the underdog's in red, against a dashed
    reference line (50% for a cover rate, $0 for profit). A legend names the
    two dots, so color never carries the meaning alone. Rows keep the order
    they arrive in, first at the top. `games` names the columns holding each
    dot's game count, for the hover text. `total`, if given, names a column
    whose value is written at the right end of each row ("+$19.62"), under
    an "Overall" heading, in a box of one width (TOTAL_BOX) shaded white at
    the reference and red below or green above, deepest for the total
    furthest from it. `measure` is stored in the layout's meta so tests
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
        (underdog, "As underdog", NEGATIVE, games[1] if games else None),
    ]:
        extra = " (%{customdata[1]:,} games)" if count else ""
        fig.add_scatter(
            x=df[column], y=df[label], mode="markers", name=name,
            marker={"size": 10, "color": color},
            # Each dot carries its row's name, so a click can report it.
            customdata=list(zip(df[label], df[count] if count else [0] * len(df))),
            hovertemplate=f"{name}: %{{x:{d3}}}{extra}<extra></extra>",
        )
    fig.add_vline(x=reference, line={"color": TEXT, "width": 1, "dash": "dash"})
    fig.update_xaxes(tickformat=_D3[kind], showgrid=False, title=None)
    fig.update_yaxes(type="category", categoryorder="array",
                     categoryarray=list(df[label])[::-1], title=None)
    fig = _house(fig, height=max(240, 22 * len(df) + 80))
    fig.update_layout(
        showlegend=True, meta={"measure": measure}, hovermode="y unified",
        legend={"orientation": "h", "x": 0, "y": 1.0, "yanchor": "bottom"},
        margin={"l": 8, "r": TOTAL_BOX + 24 if total else 20, "t": 50, "b": 0},
    )
    if total:
        # Totals shade on this chart's own range: white at the reference (50%
        # or $0), full red or green for the total furthest from it, the rest
        # in proportion. Every box has one width, so the column lines up.
        reach = float((df[total] - reference).abs().max()) or 1.0
        for item, value in zip(df[label], df[total]):
            sign = "+" if value >= 0 else "−"
            text = f"{sign}${abs(value):,.2f}" if kind == "money" else fmt(value, kind)
            fig.add_annotation(
                x=1.0, xref="paper", xanchor="left", xshift=10, y=item, yref="y",
                text=text, showarrow=False, font={"color": TEXT, "size": 13},
                bgcolor=spread_color(value, reference, reach),
                width=TOTAL_BOX, align="center", borderpad=2,
            )
        fig.add_annotation(
            x=1.0, xref="paper", xanchor="left", xshift=10, y=1.0, yref="paper",
            yanchor="bottom", text="<b>Overall</b>", showarrow=False, font={"size": 13},
            width=TOTAL_BOX, align="center",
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
        margin={"l": 8, "r": 20, "t": 50, "b": 0},
    )
    return fig


def chance_dots(df: pd.DataFrame, label: str, rate: str, games: str, name: str) -> go.Figure:
    """Rates against chance, with a legend: a hollow gray dot per row over a
    light green band, its 95% chance range (50% +/- 1.96 x sqrt(0.25 /
    games)). Rows keep the order they arrive in, first at the top; a bold
    dashed line marks 50%, the coin flip. name is the dots' legend entry.
    """
    chance = 1.96 * (0.25 / df[games]) ** 0.5
    fig = go.Figure()
    fig.add_bar(
        y=df[label], x=2 * chance, base=0.5 - chance, orientation="h", width=0.55,
        marker={"color": ACCENT, "opacity": 0.2}, name="Range expected from chance",
        customdata=list(zip(0.5 - chance, 0.5 + chance, df[games])),
        hovertemplate="Chance range %{customdata[0]:.1%} to %{customdata[1]:.1%}"
        " (%{customdata[2]:,} games)<extra></extra>",
    )
    fig.add_scatter(
        y=df[label], x=df[rate], mode="markers+text", name=name,
        marker={"size": 15, "symbol": "circle-open", "color": DOT, "line": {"width": 2.5}},
        text=[fmt(v, "percent") for v in df[rate]], textposition="top center",
        textfont={"color": DOT}, cliponaxis=False,
        hovertext=luck_hover(df[label], df[rate], df[games], "Favorite"),
        hovertemplate="%{hovertext}<extra></extra>",
    )
    fig.add_vline(
        x=0.5, line={"color": TEXT, "width": 2.5, "dash": "dash"},
        annotation_text="Coin flip", annotation_position="top",
        annotation_font={"color": TEXT, "size": 13},
    )
    reach = max(float(chance.max()), float((df[rate] - 0.5).abs().max())) + 0.02
    fig.update_xaxes(range=[0.5 - reach, 0.5 + reach], tickformat=".0%", showgrid=False, title=None)
    fig.update_yaxes(
        type="category", categoryorder="array",
        categoryarray=list(df[label])[::-1], title=None,
    )
    _house(fig, height=max(300, 70 * len(df) + 110))
    fig.update_layout(
        showlegend=True, margin={"l": 8, "r": 60, "t": 30, "b": 0},
        legend={"orientation": "h", "yanchor": "top", "y": -0.12, "x": 0, "title": None,
                "entrywidth": 230, "entrywidthmode": "pixels"},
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
    color: str = ACCENT,
    highlight: pd.Series | None = None,
    trend: bool = False,
    level: float | None = None,
    level_name: str = "",
    height: int = 380,
    extra: str | None = None,
    click: str | None = None,
    faded: pd.Series | None = None,
) -> go.Figure:
    """Two measures against each other: one dot per row.

    extra: a column of more tooltip text (a line or two) per row.
    click: a column whose value a click on the dot reports (charts.show).
    faded: True for rows to show hollow and pale (a thin sample).

    highlight: True for the rows to pick out; the rest stay, in gray.
    trend adds the least-squares line through every row, highlighted or not.
    level draws a dashed line across the chart at that height.
    """
    fig = go.Figure()
    # Hover text in the axis titles' plain words, never column names.
    who = "<b>%{hovertext}</b><br>" if name else ""
    more = "<br>%{customdata[1]}" if extra else ""
    hover = (f"{who}{y_title}: %{{y:{_D3[y_kind]}}}<br>"
             f"{x_title}: %{{x:{_D3[x_kind]}}}{more}<extra></extra>")

    def dots(rows: pd.DataFrame, marker: dict) -> None:
        if rows.empty:
            return
        data = None
        if click or extra:
            data = list(zip(rows[click] if click else [""] * len(rows),
                            rows[extra] if extra else [""] * len(rows)))
        fig.add_scatter(
            x=rows[x], y=rows[y], mode="markers", marker=marker, customdata=data,
            hovertext=rows[name] if name else None, hovertemplate=hover,
        )

    thin = faded if faded is not None else pd.Series(False, index=df.index)
    pale = {"color": "rgba(0,0,0,0)", "size": 8, "line": {"color": NEUTRAL, "width": 1.5}}
    if highlight is None or not highlight.any():
        dots(df[~thin], {"color": color, "size": 9, "opacity": 0.65})
        dots(df[thin], pale)
    else:
        dots(df[~highlight & ~thin], {"color": NEUTRAL, "size": 8, "opacity": 0.6})
        dots(df[~highlight & thin], pale)
        dots(df[highlight], {"color": color, "size": 16, "line": {"color": TEXT, "width": 2}})
    if trend:
        slope, intercept = np.polyfit(df[x], df[y], 1)
        ends = [float(df[x].min()), float(df[x].max())]
        fig.add_scatter(
            x=ends, y=[intercept + slope * e for e in ends], mode="lines",
            line={"color": TEXT, "width": 2}, hoverinfo="skip",
        )
    if level is not None:
        fig.add_hline(
            y=level, line={"color": TEXT, "width": 1.5, "dash": "dash"},
            annotation_text=level_name, annotation_position="bottom right",
            annotation_font={"color": TEXT, "size": 12},
        )
    fig.update_xaxes(title=x_title, tickformat=_D3[x_kind], showgrid=False, zeroline=False)
    fig.update_yaxes(title=y_title, tickformat=".0%" if y_kind == "percent" else _D3[y_kind],
                     gridcolor="#ECEEF1")
    _house(fig, height=height)
    fig.update_layout(margin={"l": 8, "r": 10, "t": 10, "b": 0})
    return fig


def compare_lines(
    df: pd.DataFrame, x: str, y: str, series: str, colors: dict[str, str],
    level: float, level_name: str, height: int = 400,
) -> go.Figure:
    """A few correlations over the same steps, one line each, every point
    labeled. colors: series name -> color, in drawing order; the first is the
    one the headline is about and is drawn heavier. Each line also has its own
    dash and marker, so color never carries the meaning alone.
    """
    looks = [("solid", "circle"), ("dash", "square"), ("dot", "diamond")]
    highest = df.groupby(x)[y].transform("max")
    fig = go.Figure()
    for i, (item, color) in enumerate(colors.items()):
        rows = df[df[series] == item]
        dash, symbol = looks[i % len(looks)]
        fig.add_scatter(
            x=rows[x], y=rows[y], name=item, mode="lines+markers+text",
            line={"color": color, "width": 4 if i == 0 else 2.5, "dash": dash},
            marker={"color": color, "size": 11 if i == 0 else 9, "symbol": symbol},
            text=[fmt(v, "correlation") for v in rows[y]],
            # Above for the highest point of each step, below for the others.
            textposition=["top center" if v == h else "bottom center"
                          for v, h in zip(rows[y], highest[rows.index])],
            textfont={"color": color, "size": 14}, cliponaxis=False,
            hovertemplate=f"{item}<br>%{{x}}: %{{y:.2f}}<extra></extra>",
        )
    fig.add_hline(
        y=level, line={"color": TEXT, "width": 1.5, "dash": "dash"},
        annotation_text=level_name, annotation_position="bottom right",
        annotation_font={"color": TEXT, "size": 12},
    )
    steps = df[x].nunique()
    fig.update_xaxes(type="category", title=None, showgrid=False, range=[-0.25, steps - 0.75])
    fig.update_yaxes(
        title="Season-to-season correlation", tickformat=".1f", gridcolor="#ECEEF1",
        zerolinecolor=NEUTRAL,
        range=[min(0.0, float(df[y].min())) - 0.12, max(level, float(df[y].max())) + 0.12],
    )
    _house(fig, height=height)
    fig.update_layout(
        showlegend=True, margin={"l": 8, "r": 10, "t": 50, "b": 0},
        legend={"orientation": "h", "yanchor": "bottom", "y": 1.02, "x": 0, "title": None},
    )
    return fig


def rate_grid(cells: pd.DataFrame, rates: pd.DataFrame, tips: pd.DataFrame,
              thin: pd.DataFrame, measure: str) -> go.Figure:
    """A table drawn as a chart, so every cell can carry a tooltip: one row
    per index entry (first at the top), one column per column, each cell
    showing its text on the red-white-green rate scale (0%, 50%, 100%).
    Cells marked `thin` keep their text, in gray, with no shading. `tips`
    holds each cell's tooltip (HTML lines).
    `measure` goes in the layout's meta so tests can find the chart."""
    z = rates.where(~thin)
    fig = go.Figure(go.Heatmap(
        z=z.to_numpy(), x=list(cells.columns), y=list(cells.index),
        text=cells.to_numpy(), texttemplate="%{text}",
        textfont={"size": 13, "color": TEXT},
        customdata=tips.to_numpy(), hovertemplate="%{customdata}<extra></extra>",
        colorscale=[[0, GRADIENT_LOW], [0.5, GRADIENT_MID], [1, GRADIENT_HIGH]],
        zmin=0, zmax=1, showscale=False, xgap=2, ygap=2,
    ))
    # Thin cells: the text again in gray over the page color.
    rows, cols = thin.to_numpy().nonzero()
    for r, c in zip(rows, cols):
        fig.add_annotation(x=cells.columns[c], y=cells.index[r], text=cells.iat[r, c],
                           showarrow=False, font={"size": 13, "color": NEUTRAL},
                           bgcolor="white")
    fig.update_xaxes(side="top", showgrid=False, title=None, type="category")
    fig.update_yaxes(autorange="reversed", showgrid=False, title=None, type="category")
    fig = _house(fig, height=30 * len(cells) + 60)
    fig.update_layout(meta={"measure": measure}, margin={"l": 8, "r": 8, "t": 30, "b": 0},
                      plot_bgcolor="white")
    return fig


def histogram(df: pd.DataFrame, start: str, count: str, width: float, axis: str,
              mean: float | None = None) -> go.Figure:
    """How often each value range occurs: one bar per bin, from `start` to
    `start` + `width`, with a dashed line at 0 so a reader can see whether
    the bars lean to one side. `mean`, if given, is marked with a short
    labeled line. `axis` names the x-axis."""
    centers = df[start] + width / 2
    fig = go.Figure(go.Bar(
        x=centers, y=df[count], width=width * 0.92, marker_color=NEUTRAL,
        customdata=list(zip(df[start], df[start] + width)),
        hovertemplate=("<b>%{customdata[0]} to %{customdata[1]} points</b><br>"
                       "%{y:,} games<extra></extra>"),
    ))
    left = mean is not None and mean > 0  # keep the two labels on opposite sides
    fig.add_vline(x=0, line={"color": TEXT, "width": 1.5, "dash": "dash"},
                  annotation_text="0: line exactly right",
                  annotation_position="top left" if left else "top right",
                  annotation_font={"size": 12, "color": TEXT})
    if mean is not None:
        fig.add_vline(x=mean, line={"color": ACCENT, "width": 2},
                      annotation_text=f"average {mean:+.1f}",
                      annotation_position="top right" if left else "top left",
                      annotation_font={"size": 12, "color": ACCENT},
                      annotation_yshift=-20)  # a line below the 0 label, so they never overlap
    fig.update_xaxes(title=axis, showgrid=False, zeroline=False)
    fig.update_yaxes(title="Games", gridcolor="#ECEEF1")
    fig = _house(fig, height=300)
    fig.update_layout(margin={"l": 8, "r": 20, "t": 40, "b": 0}, bargap=0)
    return fig


def funnel(df: pd.DataFrame, label: str, rate: str, games: str, covers: str,
           outside: str) -> go.Figure:
    """A funnel plot: a dot per item at (games, cover rate) over the luck
    range, shaded as a funnel, 50% +/- 1.96 x sqrt(0.25 / games): wide at
    small samples, narrow at large ones. Dots beyond it get the accent color.
    Hover gives the record and luck range; the item's name rides in
    customdata[0] for clicks."""
    import numpy as np
    n = np.geomspace(max(5, df[games].min() * 0.8), df[games].max() * 1.25, 80)
    half = 1.96 * (0.25 / n) ** 0.5
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=n, y=0.5 + half, mode="lines", line={"width": 0},
                             hoverinfo="skip", showlegend=False))
    fig.add_trace(go.Scatter(
        x=n, y=0.5 - half, mode="lines", line={"width": 0}, fill="tonexty",
        fillcolor="rgba(31, 122, 77, 0.13)", hoverinfo="skip",
        name="Range expected from chance",
    ))
    misses = df[games] - df[covers]
    low = 0.5 - 1.96 * (0.25 / df[games]) ** 0.5
    fig.add_trace(go.Scatter(
        x=df[games], y=df[rate], mode="markers", name="One angle",
        marker={"size": 9, "opacity": 0.85, "line": {"width": 1, "color": "#FFFFFF"},
                "color": [ACCENT if o else NEUTRAL for o in df[outside]]},
        customdata=list(zip(df[label], df[covers], misses, low, 1 - low)),
        hovertemplate=("<b>%{customdata[0]}</b><br>Covered %{customdata[1]}, missed "
                       "%{customdata[2]} (%{y:.1%})<br>Luck range %{customdata[3]:.1%} to "
                       "%{customdata[4]:.1%}<extra></extra>"),
    ))
    fig.add_hline(y=0.5, line={"color": TEXT, "width": 1.2, "dash": "dash"})
    ticks = [t for t in (10, 25, 50, 100, 250, 500, 1000, 2500) if n[0] <= t <= n[-1]]
    fig.update_xaxes(type="log", title="Games in the angle (log scale)", showgrid=False,
                     tickvals=ticks, ticktext=[f"{t:,}" for t in ticks])
    fig.update_yaxes(tickformat=".0%", title="Cover rate", gridcolor="#ECEEF1")
    _house(fig, height=420)
    fig.update_layout(
        meta={"chart": "funnel"}, showlegend=True,
        margin={"l": 8, "r": 20, "t": 20, "b": 0},
        legend={"orientation": "h", "yanchor": "bottom", "y": 1.0, "x": 0, "title": None,
                "entrywidth": 230, "entrywidthmode": "pixels"},
    )
    return fig


def show(fig: go.Figure, key: str | None = None, on_click=None):
    """Put a chart on the page, full width, without the toolbar. Given
    `on_click` (a function), clicking a point calls it with the point, a
    dict whose "customdata" names what was clicked; `key` is then required."""
    if on_click is None:
        return st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})

    def clicked() -> None:
        points = st.session_state[key].selection.points
        if points:
            on_click(points[0])

    return st.plotly_chart(fig, width="stretch", config={"displayModeBar": False},
                           key=key, on_select=clicked, selection_mode="points")


def clicked_name(point: dict) -> str | None:
    """The name a clicked point carries in its customdata (first value)."""
    data = point.get("customdata")
    if isinstance(data, (list, tuple)):
        data = data[0] if data else None
    return None if data is None else str(data)


def nothing_to_show(what: str = "these filters") -> None:
    """The note shown when a filter leaves no rows."""
    st.info(f"No data for {what}. Widen the filters to see results.")


def _house(fig: go.Figure, height: int) -> go.Figure:
    fig.update_layout(
        height=height,
        margin={"l": 8, "r": 60, "t": 10, "b": 0},
        plot_bgcolor=CHALK,
        paper_bgcolor=CHALK,
        font={"color": TEXT, "size": 14},
        showlegend=False,
        # One tooltip style on every chart: a plain white box.
        hoverlabel={"bgcolor": "white", "bordercolor": "#D0D5DA",
                    "font": {"size": 13, "color": TEXT}, "align": "left"},
    )
    # Axes grow to fit their labels, so long names are never cut off.
    fig.update_xaxes(automargin=True)
    fig.update_yaxes(automargin=True)
    return fig
