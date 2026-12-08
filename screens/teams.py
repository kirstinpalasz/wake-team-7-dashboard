"""Screen 3: Which teams beat the market?  (design.md, section 3)

Shows the five teams that covered most and least often, every team's cover
rate in every season, and whether beating the line carries over from one
season to the next. Numbers come from metrics.team_cover_rate,
metrics.team_cover_rate_by_season, metrics.team_cover_carry_over and
metrics.top_eight_hold; this page only arranges them.
"""

import pandas as pd
import streamlit as st

from dashboard import charts, db, filters, metrics

RANKED = 5  # teams in each of the best and worst charts
THIN = 10  # a season with fewer games is grayed out in the team-by-team table
# A carry-over below this, either way, reads as "near zero": 0.2 is the
# usual line below which a correlation counts as a weak link at most.
NEAR_ZERO = 0.2


# Cached for ten minutes: every viewer shares one answer.
@st.cache_data(ttl=600)
def load_teams(
    game_types: tuple[str, ...],
    seasons: tuple[int, ...] = metrics.ALL_SEASONS,
    weeks: tuple[int, int] = metrics.ALL_WEEKS,
) -> pd.DataFrame:
    return metrics.team_cover_rate(db.get_engine(), game_types, seasons, weeks)


@st.cache_data(ttl=600)
def load_team_games(
    team: str, game_types: tuple[str, ...], seasons: tuple[int, ...], weeks: tuple[int, int]
) -> pd.DataFrame:
    return metrics.team_games(db.get_engine(), team, game_types, seasons, weeks)


@st.cache_data(ttl=600)
def load_roles(
    game_types: tuple[str, ...], seasons: tuple[int, ...], weeks: tuple[int, int]
) -> pd.DataFrame:
    return metrics.team_role_results(db.get_engine(), game_types, seasons, weeks)


@st.cache_data(ttl=600)
def load_by_season(game_types: tuple[str, ...]) -> pd.DataFrame:
    return metrics.team_cover_rate_by_season(db.get_engine(), game_types)


@st.cache_data(ttl=600)
def load_records(game_types: tuple[str, ...]) -> pd.DataFrame:
    return metrics.team_records_by_season(db.get_engine(), game_types)


# Streamlit reads text between two dollar signs as a math formula, so every
# dollar sign in a headline or caption is written escaped.
DOLLAR = "\\$"


def money(value: float) -> str:
    """A profit per $100 bet without its sign, as "$10.37" (escaped)."""
    return f"{DOLLAR}{abs(value):,.2f}"


def did(value: float) -> str:
    """A profit as words: "lost $10.37" or "won $2.10"."""
    return f"{'lost' if value < 0 else 'won'} {money(value)}"


def role_table(roles: pd.DataFrame) -> pd.DataFrame:
    """One row per team (A to Z): cover rate, profit per $100 and game counts,
    as favorite and as underdog side by side, plus the overall figures over
    all the team's games, favorite and underdog together: overall_cover_rate
    (the team cover rate) and overall_per_100 (profit per $100)."""
    wide = roles.pivot(index="team", columns="role",
                       values=["cover_rate", "ats_games", "profit_per_100", "bets"])
    wide.columns = [f"{v}_{r.lower()}" for v, r in wide.columns]
    wide = wide.reindex(columns=[
        f"{v}_{r}" for v in ["cover_rate", "ats_games", "profit_per_100", "bets"]
        for r in ["favorite", "underdog"]
    ])
    total = roles.groupby("team")[
        ["covers", "ats_games", "profit", "spread_profit", "bets"]].sum()
    wide["overall_cover_rate"] = total["covers"] / total["ats_games"]
    wide["overall_per_100"] = total["profit"] / total["bets"]
    wide["overall_spread_per_100"] = total["spread_profit"] / total["bets"]
    wide["overall_bets"] = total["bets"]
    return wide.reset_index()


def lasting_by_pair(by_season: pd.DataFrame) -> pd.DataFrame:
    """One row per pair of seasons: carry-over and top-eight hold together,
    both worked out from the one by-season table (no further queries)."""
    hold = metrics.top_eight_hold(db.get_engine(), by_season=by_season)
    hold = hold[["pair_label", "top_teams", "held"]]
    return metrics.carry_over(by_season, "cover_rate").merge(hold, on="pair_label")


def pct(rate: float) -> str:
    return charts.fmt(rate, "percent")


def with_games(text: str, games: int) -> str:
    """Any label with its game count, as "DET (61 games)"."""
    return f"{text} ({games:,} games)"


def season_table(by_season: pd.DataFrame, records: pd.DataFrame):
    """One row per team (A to Z), one column per season, cells "70.0% (20 games)"
    shaded red (0%) through white (50%) to green (100%) by cover rate, drawn
    as a chart so hovering a cell shows the team's record that season,
    straight up and against the spread. Seasons under THIN games are gray."""
    ats = records.rename(columns={"covers": "ats_covers"})  # by_season has its own covers
    both = by_season.merge(ats, on=["team", "season"], how="left")
    both["cell"] = [with_games(pct(r), g) for r, g in zip(both["cover_rate"], both["games"])]
    both["tip"] = [
        f"<b>{t} · {metrics.season_label(s)}</b><br>"
        f"Record: {w}-{l}" + (f"-{ti}" if ti else "") + "<br>"
        f"Against the spread: {c}-{m}-{p}<br>Covered {pct(r)} of {g} games (pushes left out)"
        for t, s, w, l, ti, c, m, p, r, g in zip(
            both["team"], both["season"], both["wins"], both["losses"], both["ties"],
            both["ats_covers"], both["misses"], both["pushes"], both["cover_rate"], both["games"])
    ]
    grid = {column: both.pivot(index="team", columns="season", values=column)
            for column in ("cell", "cover_rate", "tip", "games")}
    for frame in grid.values():
        frame.columns = [metrics.season_label(c) for c in frame.columns]
    thin = grid["games"].fillna(0) < THIN
    return charts.rate_grid(grid["cell"].fillna(""), grid["cover_rate"], grid["tip"].fillna(""),
                            thin, measure="team by season")


def pick_team(point: dict) -> None:
    """A click on a team in any chart picks it for the game-by-game chart.
    Bar labels read "DET (61 games)"; the team is the part before " (". """
    name = charts.clicked_name(point)
    if name:
        st.session_state["pick_team"] = name.split(" (")[0]


def team_bars(ranked: pd.DataFrame, focus: pd.Series, top: float, worst_first: bool = False):
def season_table(by_season: pd.DataFrame):
    """One row per team (A to Z), one column per season, cells "70.0% (20 games)",
    each tinted red (0%) through white (50%) to green (100%) by its cover rate."""
    cells = by_season.assign(cell=[
        with_games(pct(r), g) for r, g in zip(by_season["cover_rate"], by_season["games"])
    ])
    wide = cells.pivot(index="team", columns="season", values="cell").fillna("")
    rates = by_season.pivot(index="team", columns="season", values="cover_rate")
    wide.columns = rates.columns = [metrics.season_label(s) for s in wide.columns]
    wide = wide.rename_axis("Team").reset_index()
    return charts.gradient_table(wide, rates.reset_index(drop=True))


def team_bars(ranked: pd.DataFrame, focus: pd.Series, top: float):
    """One ranked bar chart of cover rates, each bar in its team's primary
    color (the label names the team). `top` fixes the axis so the best and
    worst charts share one scale. `focus` is the chart's headline team."""
    labels = [with_games(t, g) for t, g in zip(ranked["team"], ranked["games"])]
    data = pd.DataFrame({"team": labels, "rate": ranked["cover_rate"].to_numpy()})
    colors = {label: charts.TEAM_COLORS.get(team, charts.NEUTRAL)
              for label, team in zip(labels, ranked["team"])}
    fig = charts.ranked_bar(data, "team", "rate", kind="percent",
                            highlight=with_games(focus["team"], focus["games"]), colors=colors,
                            worst_first=worst_first)
                            highlight=with_games(focus["team"], focus["games"]), colors=colors)
    fig.update_xaxes(range=[0, top])
    return fig


game_types, seasons, weeks, span = filters.all_three()  # the sidebar, as on every screen
games = filters.games_words(game_types)
every_season = f"{metrics.ALL_SEASONS[0]} to {metrics.season_label(metrics.ALL_SEASONS[-1])}"
teams = load_teams(game_types, seasons, weeks)  # highest cover rate first; follows the filters
min_games = st.sidebar.slider(
    "Minimum games per team", 0, max(1, int(teams["games"].max()) if not teams.empty else 1), 0,
    help="Leave out teams with fewer games under these filters, so a handful of games "
         "can't put a team at the top or bottom.")
teams = teams[teams["games"] >= min_games]
if teams.empty:
    charts.nothing_to_show("these games, seasons and weeks")
    st.stop()
roles = load_roles(game_types, seasons, weeks)
# The season-by-season figures below always keep every season and week.
filters.not_applied("The season-by-season table and the carry-over keep every season and week.")
best, worst = teams.iloc[0], teams.iloc[-1]
by_season = load_by_season(game_types)
lasting = lasting_by_pair(by_season)  # oldest pair first
latest, before = lasting.iloc[-1], lasting.iloc[-2]

# League-wide moneyline result per $100, by role (the header and section D use it).
by_role = roles.groupby("role")[["profit", "bets"]].sum()
fav_ml = by_role.loc["Favorite", "profit"] / by_role.loc["Favorite", "bets"]
dog_ml = by_role.loc["Underdog", "profit"] / by_role.loc["Underdog", "bets"]

# The conclusion rests on the full-season pairs; the pair ending in 2026
# (wk 1–9) compares 17 games with 8 or 9 and is only an early read.
full_pairs = lasting[lasting["to_season"] < metrics.ALL_SEASONS[-1]]
near_zero = bool((full_pairs["correlation"].abs() < NEAR_ZERO).all())
near_zero = bool((lasting["correlation"].abs() < NEAR_ZERO).all())
charts.eyebrow("QUESTION 3 · Which teams beat the market?")
if near_zero:
    charts.takeaway("Beating the line one season has said almost nothing about the next.")
    charts.takeaway_card(
        # The card is HTML, where a dollar sign is written &#36; (not escaped).
        "<b>So what:</b> The teams that beat the line one season don't keep doing it, "
        f"and backing underdogs on the moneyline {did(dog_ml).replace(DOLLAR, '&#36;')} "
        "per &#36;100 bet. "
        "Following hot teams is not an edge to sell."
    )
else:
    strongest = lasting.loc[lasting["correlation"].abs().idxmax()]
    charts.takeaway(
        "Beating the line one season carried over to the next most from "
        f"{strongest['pair_label']} ({charts.fmt(strongest['correlation'], 'correlation')})."
    )
    charts.takeaway_card(
        "<b>So what:</b> Some teams' covering carried over between seasons. Check that "
        "it holds across every pair of seasons before treating a team as an edge."
    )

# Three cards: whether covering lasts (carry-over, top 8), then the most and
# least profitable teams on the moneyline, then on the spread (at the
# standard -110 price). Profit is per $100 bet, over the filters.
wide = role_table(roles)
wide = wide[wide["team"].isin(teams["team"])]  # the minimum games applies here too


def profit_tiles(column: str, bet: str) -> list[dict]:
    """The most and least profitable team on `column` (ties by team)."""
    ranked = wide.sort_values([column, "team"], ascending=[False, True])
    out = []
    for which, row in [("most", ranked.iloc[0]), ("least", ranked.iloc[-1])]:
        out.append({"label": f"{which.capitalize()} profitable: {row['team']}",
                    "value": row[column], "kind": "per100",
                    "tone": "good" if which == "most" else "bad",
                    "note": f"per {DOLLAR}100 bet, {int(row['overall_bets'])} bets"})
    return out


CARDS = [
    ("Does covering last?", [
        {"label": "Carry-over, latest pair", "value": latest["correlation"],
         "kind": "correlation", "delta": latest["correlation"] - before["correlation"],
         "versus": "vs prior pair", "neutral": True},
        {"label": "Top 8 still above 50%", "value": latest["held"],
         "of": latest["top_teams"], "kind": "count",
         "delta": latest["held"] - before["held"], "versus": "vs prior pair",
         "neutral": True},
    ], f"How closely one season's cover rates match the next ({latest['pair_label']})."),
    ("Moneyline", profit_tiles("overall_per_100", "Moneyline"),
     f"Teams ranked by profit per {DOLLAR}100 bet on their moneyline."),
    ("Spread at −110", profit_tiles("overall_spread_per_100", "Spread"),
     f"Teams ranked by profit per {DOLLAR}100 bet against the spread."),
]
charts.kpi_cards(CARDS)
# Three cards in the style of screen 4's: white, a gray top border.
st.html(f"""<style>
[class*="st-key-team_card_"] {{ background: #FFFFFF; border-top: 0.3rem solid {charts.NEUTRAL}; }}
[class*="st-key-team_card_"] [data-testid="stMetricValue"] {{
  font-family: Oswald, sans-serif; font-weight: 700; font-size: 2.2rem;
}}
</style>""")
for i, (box, (title, tiles, note)) in enumerate(zip(st.columns(3), CARDS)):
    with box.container(border=True, key=f"team_card_{i}", height="stretch"):
        st.subheader(title, anchor=False)
        charts.kpi_row(tiles)
        st.caption(note)
st.caption(
    f"Profit per {DOLLAR}100 bet over every game the team played, {span}, {games}. "
    f"Spread bets are priced at the standard -110 (a win pays {DOLLAR}90.91), since "
    "the database records the spread but not its odds; pushes and ties return the stake."
)

# A. Best and worst teams.
charts.headline(
    f"{best['team']} covered most ({pct(best['cover_rate'])}), "
    f"{worst['team']} least ({pct(worst['cover_rate'])})",
    f"Share of its games each team covered the spread, {span}, "
    f"{games}, pushes left out. Each label gives the team's games.",
)
top = best["cover_rate"] * 1.2  # headroom for the value printed past each bar
left, right = st.columns(2)
with left:
    st.markdown(f"**{RANKED} teams that covered most often**")
    charts.show(team_bars(teams.head(RANKED), best, top), key="best_bars", on_click=pick_team)
with right:
    st.markdown(f"**{RANKED} teams that covered least often**")
    charts.show(team_bars(teams.tail(RANKED), worst, top, worst_first=True),
                key="worst_bars", on_click=pick_team)

# D. As favorite and as underdog: the spread and the moneyline side by side.
charts.headline(
    f"On the moneyline, backing underdogs {did(dog_ml)} per {DOLLAR}100 bet; "
    f"backing favorites {did(fav_ml)}",
    f"Each team as the favorite and as the underdog, {span}, {games}. Left: share "
    f"of its games the team covered the spread, pushes left out. Right: what {DOLLAR}100 "
    "on the team's moneyline won or lost per bet on average, ties returned. The "
    "favorite is the side the spread favors. Teams have between "
    f"{int(roles['bets'].min())} and {int(roles['bets'].max())} games in a role; "
    "with few games a figure swings widely, so treat single teams with care.",
)
left, right = st.columns(2)
with left:
    st.markdown("**Against the spread: share of games covered, best first**")
    # Sorted by overall cover rate, ties by team; the overall rate sits at the right.
    by_cover = wide.sort_values(["overall_cover_rate", "team"], ascending=[False, True])
    charts.show(charts.role_dots(
        by_cover, "team", "cover_rate_favorite", "cover_rate_underdog", kind="percent",
        reference=0.5, measure="spread", games=("ats_games_favorite", "ats_games_underdog"),
        total="overall_cover_rate",
    ), key="spread_dots", on_click=pick_team)
with right:
    st.markdown("**Moneyline: profit per $100 bet, most profitable first**")
    # Sorted by overall profit, ties by team; the overall figure sits at the right.
    by_profit = wide.sort_values(["overall_per_100", "team"], ascending=[False, True])
    charts.show(charts.role_dots(
        by_profit, "team", "profit_per_100_favorite", "profit_per_100_underdog", kind="money",
        reference=0, measure="moneyline", games=("bets_favorite", "bets_underdog"),
        total="overall_per_100",
    ), key="moneyline_dots", on_click=pick_team)

# E. One team, game by game. The picker opens on the best team; clicking a
# team in any chart above picks it here.
names = sorted(teams["team"])
if st.session_state.get("pick_team") not in names:
    st.session_state["pick_team"] = best["team"]
team = st.selectbox("Team", names, key="pick_team",
                    help="Or click a team in any chart above.")
one = load_team_games(team, game_types, seasons, weeks)
covered, missed = int((one["covered"] == 1).sum()), int((one["covered"] == 0).sum())
pushes, favored = int(one["covered"].isna().sum()), int((one["spread"] < 0).sum())
if covered + missed == 0:
    charts.nothing_to_show(f"{team} under these filters (every game was a push)")
else:
    charts.headline(
        f"{team} covered {covered} of {covered + missed} games "
        f"({pct(covered / (covered + missed))}), favored in {favored} of {len(one)}",
        f"{team}'s spread in each game, {span}, {games}, from {team}'s side: below 0 "
        "it was favored (-6.5 = giving 6.5 points), above 0 it was the underdog. "
        f"Green: covered; red: did not cover; gray: push ({pushes}), left out of the rate.",
    )
    charts.show(charts.spread_line(one))

# B. Does it last?
rates = ", ".join(charts.fmt(c, "correlation") for c in lasting["correlation"])
charts.headline(
    f"Carry-over stayed near zero: {rates}" if near_zero
    else f"Carry-over of team cover rate by pair of seasons: {rates}",
    "Carry-over: how closely the 32 teams' cover rates in one season line up with "
    f"the next (0 = no link, 1 = perfect link), {every_season}, {games}. Top 8: of the eight teams that "
    "covered most often in the first season, how many covered more than 50% in "
    "the next (ties for eighth all count). The pair ending in 2026 (wk 1–9) rests on "
    "eight or nine games per team, so it is an early read only: the two full-season "
    "pairs carry the conclusion.",
)
st.dataframe(
    pd.DataFrame({
        "Seasons": lasting["pair_label"],
        "Carry-over": [charts.fmt(c, "correlation") for c in lasting["correlation"]],
        "Top 8 still above 50%": [f"{h} of {n}" for h, n in zip(lasting["held"], lasting["top_teams"])],
        "Note": ["Small sample" if small else "" for small in lasting["small_sample"]],
    }),
    hide_index=True, width="stretch", height="content",
)

# C. Team by team, following the best team from its first season to its latest.
best_seasons = by_season[by_season["team"] == best["team"]].sort_values("season")
first, last = best_seasons.iloc[0], best_seasons.iloc[-1]
start = with_games(f"{pct(first['cover_rate'])} in {first['label']}", first["games"])
end = with_games(f"{pct(last['cover_rate'])} in {last['label']}", last["games"])
if pct(first["cover_rate"]) == pct(last["cover_rate"]):  # same once rounded
    story = f"held at {pct(last['cover_rate'])} from {first['label']} to {last['label']}"
else:
    move = "fell" if last["cover_rate"] < first["cover_rate"] else "rose"
    story = f"{move} from {start} to {end}"
charts.headline(
    f"Team by team: {best['team']} {story}",
    f"Share of its games each team covered the spread in each season, {every_season}, "
    f"{games}, pushes left out; each team's games in that season are shown in parentheses. "
    f"Gray, unshaded cells: fewer than {THIN} games, too few to read much into. Hover a "
    "cell for the team's record that season, straight up and against the spread.",
)
charts.show(season_table(by_season, load_records(game_types)))
