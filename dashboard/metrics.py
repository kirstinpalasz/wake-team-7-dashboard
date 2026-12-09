"""The data layer: one function for each figure the dashboard shows.

Each function takes the database engine and returns a small DataFrame. The
heavy work (joining, filtering, adding up) happens in SQL on the server, so
only the finished numbers travel to the app. Queries on the course server
stop after 30 seconds; aggregating in SQL keeps them well under that.

The screens in streamlit_app.py call these functions; the tests in tests/
call the same functions and check their answers against the database.

Add one function here for each figure your spec defines.
"""

import pandas as pd
import sqlalchemy
from sqlalchemy import text


def read_sql(engine: sqlalchemy.Engine, sql: str, params: dict | None = None) -> pd.DataFrame:
    """Run one read-only query and hand back the rows.

    Values from filters go in `params` (written `:name` in the SQL), never
    pasted into the SQL text.
    """
    with engine.connect() as conn:
        return pd.read_sql(text(sql), conn, params=params)


def about(engine: sqlalchemy.Engine) -> pd.DataFrame:
    """What this database is, in one row. Every course database has it."""
    return read_sql(engine, "SELECT display_name, description, granularity FROM meta.about")


# Every game type the spec counts: regular season and the four playoff rounds.
ALL_GAME_TYPES = ("REG", "WC", "DIV", "CON", "SB")
# Every season the spec counts; 2026 runs through week 9.
ALL_SEASONS = (2023, 2024, 2025, 2026)
# The Weeks filter's full span, first and last week: 1 to 18 are the regular
# season, 19 to 22 the playoffs.
ALL_WEEKS = (1, 22)
# The Game type filter's choices, in the order shown, and what each keeps.
GAME_TYPE_CHOICES = {
    "All games": ALL_GAME_TYPES,
    "Regular season only": ("REG",),
}


def game_types_for(choice: str) -> tuple[str, ...]:
    """The game types a Game type filter choice keeps (spec.md, Filters).

    "All games" keeps every game type the spec counts (ALL_GAME_TYPES);
    "Regular season only" keeps game_type 'REG'. Every screen passes the
    result to its metric functions as `game_types`.
    """
    return GAME_TYPE_CHOICES[choice]


def season_label(season: int) -> str:
    """How a season reads on screen; 2026 is a half-season and says so."""
    return "2026 (wk 1–9)" if season == 2026 else str(season)


def favorite_cover_rate(
    engine: sqlalchemy.Engine,
    game_types: tuple[str, ...] = ALL_GAME_TYPES,
    seasons: tuple[int, ...] = ALL_SEASONS,
    weeks: tuple[int, int] = ALL_WEEKS,
) -> pd.DataFrame:
    """Share of games each season in which the betting favorite covered.

    Home is the favorite when spread_line > 0 and covers when result >
    spread_line; away is the favorite when spread_line < 0 and covers when
    result < spread_line. Pushes (result = spread_line) are left out.
    One row per season: season, label, covers, games, cover_rate (a
    fraction) and the luck range, 50% +/- 1.96 x sqrt(0.25 / games).
    Only the seasons and weeks (first, last) chosen count.
    """
    return _favorite_covers(engine, game_types, None, seasons, weeks)


def _favorite_covers(
    engine: sqlalchemy.Engine,
    game_types: tuple[str, ...],
    last_week: int | None,
    seasons: tuple[int, ...] = ALL_SEASONS,
    weeks: tuple[int, int] = ALL_WEEKS,
) -> pd.DataFrame:
    """Favorite covers by season, optionally only up to `last_week` (inclusive)."""
    df = read_sql(
        engine,
        """
        SELECT season,
               count(*) FILTER (WHERE (spread_line > 0 AND result > spread_line)
                                   OR (spread_line < 0 AND result < spread_line)) AS covers,
               count(*) AS games
        FROM game
        WHERE result IS NOT NULL
          AND spread_line IS NOT NULL
          AND result <> spread_line
          AND game_type = ANY(:game_types)
          AND (CAST(:last_week AS int) IS NULL OR week <= :last_week)
          AND season = ANY(:seasons) AND week BETWEEN :week_lo AND :week_hi
        GROUP BY season
        ORDER BY season
        """,
        {**_filters(game_types, seasons, weeks), "last_week": last_week},
    )
    df["label"] = df["season"].map(season_label)
    df["cover_rate"] = df["covers"] / df["games"]
    half = 1.96 * (0.25 / df["games"]) ** 0.5
    df["luck_low"] = 0.5 - half
    df["luck_high"] = 0.5 + half
    return df[["season", "label", "covers", "games", "cover_rate", "luck_low", "luck_high"]]


def weeks_1_9_cover_rate(
    engine: sqlalchemy.Engine,
    game_types: tuple[str, ...] = ALL_GAME_TYPES,
    seasons: tuple[int, ...] = ALL_SEASONS,
) -> pd.DataFrame:
    """Favorite cover rate over weeks 1 to 9 of each season (screen 1, Q13).

    Same favorite covers as favorite_cover_rate, over games with week <= 9
    only; those are all regular season, so the game types chosen do not
    change it. Pushes are left out. One row per season: season, label,
    covers, games, cover_rate (a fraction) and the luck range,
    50% +/- 1.96 x sqrt(0.25 / games).
    """
    return _favorite_covers(engine, game_types, 9, seasons)


def average_miss(
    engine: sqlalchemy.Engine,
    game_types: tuple[str, ...] = ALL_GAME_TYPES,
    seasons: tuple[int, ...] = ALL_SEASONS,
    weeks: tuple[int, int] = ALL_WEEKS,
) -> pd.DataFrame:
    """How far the betting line misses the final margin, on average (screen 1, Q2).

    Mean of |result - spread_line| in points over every game with a result,
    pushes included (a miss of 0). One row per season: season, label, games
    and average_miss (points).
    """
    df = read_sql(
        engine,
        """
        SELECT season,
               count(*) AS games,
               avg(abs(result - spread_line)) AS average_miss
        FROM game
        WHERE result IS NOT NULL
          AND spread_line IS NOT NULL
          AND game_type = ANY(:game_types)
          AND season = ANY(:seasons) AND week BETWEEN :week_lo AND :week_hi
        GROUP BY season
        ORDER BY season
        """,
        _filters(game_types, seasons, weeks),
    )
    df["label"] = df["season"].map(season_label)
    df["average_miss"] = df["average_miss"].astype(float)
    return df[["season", "label", "games", "average_miss"]]


def line_misses(
    engine: sqlalchemy.Engine,
    game_types: tuple[str, ...] = ALL_GAME_TYPES,
    seasons: tuple[int, ...] = ALL_SEASONS,
    weeks: tuple[int, int] = ALL_WEEKS,
) -> pd.DataFrame:
    """Does the line miss in a consistent direction? (screen 1, Q2)

    For every game with a favorite (spread_line not 0), the favorite's final
    margin minus the spread: sign(spread_line) x (result - spread_line).
    Above 0 the favorite beat the line, below 0 the underdog did. Counted in
    2-point bins: one row per bin, bin_start (the bin covers bin_start to
    bin_start + 2, start included) and games. The mean miss, in points,
    is in df.attrs["mean"].
    """
    miss = "sign(spread_line) * (result - spread_line)"
    where = f"""FROM game
        WHERE result IS NOT NULL AND spread_line IS NOT NULL AND spread_line <> 0
          AND game_type = ANY(:game_types)
          AND season = ANY(:seasons) AND week BETWEEN :week_lo AND :week_hi"""
    params = _filters(game_types, seasons, weeks)
    df = read_sql(engine, f"""
        SELECT (floor(({miss}) / 2) * 2)::int AS bin_start, count(*) AS games
        {where}
        GROUP BY 1 ORDER BY 1
        """, params)
    mean = read_sql(engine, f"SELECT avg({miss}) AS mean {where}", params)["mean"].iloc[0]
    df.attrs["mean"] = float(mean) if mean is not None else float("nan")
    return df


# Team covers: one row per team per game, pushes left out. The home team
# covers when result > spread_line, the away team when result < spread_line.
TEAM_COVERS_SQL = """
    WITH team_covers AS (
        SELECT season, home_team AS team, (result > spread_line)::int AS covered
        FROM game
        WHERE result IS NOT NULL AND spread_line IS NOT NULL
          AND result <> spread_line AND game_type = ANY(:game_types)
          AND season = ANY(:seasons) AND week BETWEEN :week_lo AND :week_hi
        UNION ALL
        SELECT season, away_team AS team, (result < spread_line)::int AS covered
        FROM game
        WHERE result IS NOT NULL AND spread_line IS NOT NULL
          AND result <> spread_line AND game_type = ANY(:game_types)
          AND season = ANY(:seasons) AND week BETWEEN :week_lo AND :week_hi
    )
"""


def _filters(
    game_types: tuple[str, ...], seasons: tuple[int, ...], weeks: tuple[int, int]
) -> dict:
    """The filter values every team query takes, as query parameters."""
    return {"game_types": list(game_types), "seasons": list(seasons),
            "week_lo": int(weeks[0]), "week_hi": int(weeks[1])}


def team_cover_rate(
    engine: sqlalchemy.Engine,
    game_types: tuple[str, ...] = ALL_GAME_TYPES,
    seasons: tuple[int, ...] = ALL_SEASONS,
    weeks: tuple[int, int] = ALL_WEEKS,
) -> pd.DataFrame:
    """Each team's cover rate over the chosen seasons pooled (screen 3, question 7).

    Team covers: the home team covers when result > spread_line, the away
    team when result < spread_line; one row per team per game, pushes
    (result = spread_line) left out. `weeks` keeps games from the first to
    the last week given. One row per team: team, covers, games and
    cover_rate (a fraction), highest cover rate first (ties by team).
    """
    df = read_sql(
        engine,
        TEAM_COVERS_SQL
        + """
        SELECT team, sum(covered) AS covers, count(*) AS games
        FROM team_covers
        GROUP BY team
        ORDER BY sum(covered)::float / count(*) DESC, team
        """,
        _filters(game_types, seasons, weeks),
    )
    df["cover_rate"] = df["covers"] / df["games"]
    return df[["team", "covers", "games", "cover_rate"]]


# What a winning $100 spread bet pays at the standard -110 price, the usual
# sportsbook price; the database records the spread but not its odds.
SPREAD_WIN = 100 * 100 / 110

# Each team's side of each game, as favorite or underdog. The favorite is the
# side the spread favors (home when spread_line > 0, away when < 0; no game
# has a spread of 0). covered is NULL on a push. profit is what $100 on the
# team's moneyline returned: the American odds' payout on a win (odds on
# $100 when positive, 100 x 100 / |odds| when negative), -100 on a loss and
# 0 on a tie.
TEAM_SIDES_SQL = """
    WITH sides AS (
        SELECT home_team AS team, spread_line > 0 AS favorite, home_moneyline AS odds,
               CASE WHEN result = spread_line THEN NULL
                    ELSE (result > spread_line)::int END AS covered,
               sign(result) AS outcome
        FROM game
        WHERE result IS NOT NULL AND spread_line IS NOT NULL
          AND game_type = ANY(:game_types) AND season = ANY(:seasons)
          AND week BETWEEN :week_lo AND :week_hi
        UNION ALL
        SELECT away_team, spread_line < 0, away_moneyline,
               CASE WHEN result = spread_line THEN NULL
                    ELSE (result < spread_line)::int END,
               -sign(result)
        FROM game
        WHERE result IS NOT NULL AND spread_line IS NOT NULL
          AND game_type = ANY(:game_types) AND season = ANY(:seasons)
          AND week BETWEEN :week_lo AND :week_hi
    ),
    bets AS (
        SELECT team, favorite, covered,
               CASE WHEN outcome = 0 THEN 0
                    WHEN outcome < 0 THEN -100
                    WHEN odds > 0 THEN odds
                    ELSE 10000.0 / abs(odds) END AS profit
        FROM sides
    )
"""


def team_role_results(
    engine: sqlalchemy.Engine,
    game_types: tuple[str, ...] = ALL_GAME_TYPES,
    seasons: tuple[int, ...] = ALL_SEASONS,
    weeks: tuple[int, int] = ALL_WEEKS,
) -> pd.DataFrame:
    """Each team's results as the favorite and as the underdog (screen 3, question 14).

    Against the spread: covers and ats_games (pushes left out) and
    cover_rate, plus spread_profit and spread_profit_per_100 at the standard
    -110 price (SPREAD_WIN). On the moneyline: bets (every game, ties
    included), profit (total dollars on $100 a bet) and profit_per_100.
    One row per team per
    role ("Favorite", "Underdog"), ordered by team then role; empty when the
    filters leave no games.
    """
    df = read_sql(
        engine,
        TEAM_SIDES_SQL
        + """
        SELECT team, CASE WHEN favorite THEN 'Favorite' ELSE 'Underdog' END AS role,
               coalesce(sum(covered), 0) AS covers, count(covered) AS ats_games,
               count(*) AS bets, sum(profit) AS profit
        FROM bets
        GROUP BY team, favorite
        ORDER BY team, favorite DESC
        """,
        _filters(game_types, seasons, weeks),
    )
    df["profit"] = df["profit"].astype(float)
    df["cover_rate"] = df["covers"] / df["ats_games"].where(df["ats_games"] > 0)
    df["profit_per_100"] = df["profit"] / df["bets"]
    # Against the spread at the standard price (the database holds no spread
    # odds): a cover pays SPREAD_WIN on $100, a miss costs $100, a push $0.
    misses = df["ats_games"] - df["covers"]
    df["spread_profit"] = (df["covers"] * SPREAD_WIN - misses * 100).astype(float)
    df["spread_profit_per_100"] = df["spread_profit"] / df["bets"]
    return df[["team", "role", "covers", "ats_games", "cover_rate", "bets",
               "profit", "profit_per_100", "spread_profit", "spread_profit_per_100"]]


def team_games(
    engine: sqlalchemy.Engine,
    team: str,
    game_types: tuple[str, ...] = ALL_GAME_TYPES,
    seasons: tuple[int, ...] = ALL_SEASONS,
    weeks: tuple[int, int] = ALL_WEEKS,
) -> pd.DataFrame:
    """One team's games, one row per game in date order (screen 3, question 15).

    spread is the line from the team's side, as a bettor reads it: negative
    when favored (-6.5 = giving 6.5 points), positive when the underdog.
    margin is the team's points minus its opponent's. covered is 1 when
    margin + spread > 0, 0 when below, and missing on a push. Columns:
    season, week, gameday, label ("2023 wk 1"), opponent, home, spread,
    margin, covered.
    """
    df = read_sql(
        engine,
        """
        SELECT season, week, gameday,
               CASE WHEN home_team = :team THEN away_team ELSE home_team END AS opponent,
               home_team = :team AS home,
               CASE WHEN home_team = :team THEN -spread_line ELSE spread_line END AS spread,
               CASE WHEN home_team = :team THEN result ELSE -result END AS margin
        FROM game
        WHERE :team IN (home_team, away_team)
          AND result IS NOT NULL AND spread_line IS NOT NULL
          AND game_type = ANY(:game_types) AND season = ANY(:seasons)
          AND week BETWEEN :week_lo AND :week_hi
        ORDER BY gameday, game_id
        """,
        {**_filters(game_types, seasons, weeks), "team": team},
    )
    df["spread"] = df["spread"].astype(float)
    edge = df["margin"] + df["spread"]
    df["covered"] = (edge > 0).astype(float).where(edge != 0)
    df["label"] = [f"{s} wk {w}" for s, w in zip(df["season"], df["week"])]
    return df[["season", "week", "gameday", "label", "opponent", "home",
               "spread", "margin", "covered"]]


def team_cover_rate_by_season(
    engine: sqlalchemy.Engine,
    game_types: tuple[str, ...] = ALL_GAME_TYPES,
    weeks: tuple[int, int] = ALL_WEEKS,
) -> pd.DataFrame:
    """Each team's cover rate in each season (screen 3, question 8).

    Same team covers as team_cover_rate, split by game.season. One row per
    team per season: team, season, label, covers, games and cover_rate
    (a fraction), ordered by team then season.
    """
    df = read_sql(
        engine,
        TEAM_COVERS_SQL
        + """
        SELECT team, season, sum(covered) AS covers, count(*) AS games
        FROM team_covers
        GROUP BY team, season
        ORDER BY team, season
        """,
        _filters(game_types, ALL_SEASONS, weeks),
    )
    df["label"] = df["season"].map(season_label)
    df["cover_rate"] = df["covers"] / df["games"]
    return df[["team", "season", "label", "covers", "games", "cover_rate"]]


def team_records_by_season(
    engine: sqlalchemy.Engine, game_types: tuple[str, ...] = ALL_GAME_TYPES
) -> pd.DataFrame:
    """Each team's record in each season, straight up and against the spread
    (screen 3's team-by-season tooltips).

    From the team's side, its margin is result at home and -result away: a
    win above 0, a loss below, a tie at 0. Against the spread, its margin
    minus the line (result - spread_line at home, the reverse away): a cover
    above 0, a miss below, a push at 0. One row per team per season: team,
    season, wins, losses, ties, covers, misses, pushes.
    """
    return read_sql(engine, """
        WITH sides AS (
            SELECT season, home_team AS team, result AS margin,
                   result - spread_line AS ats
            FROM game WHERE result IS NOT NULL AND game_type = ANY(:game_types)
            UNION ALL
            SELECT season, away_team, -result, spread_line - result
            FROM game WHERE result IS NOT NULL AND game_type = ANY(:game_types)
        )
        SELECT team, season,
               count(*) FILTER (WHERE margin > 0) AS wins,
               count(*) FILTER (WHERE margin < 0) AS losses,
               count(*) FILTER (WHERE margin = 0) AS ties,
               count(*) FILTER (WHERE ats > 0) AS covers,
               count(*) FILTER (WHERE ats < 0) AS misses,
               count(*) FILTER (WHERE ats = 0) AS pushes
        FROM sides GROUP BY team, season ORDER BY team, season
        """, {"game_types": list(game_types)})


# The four situations the brief names, as six rates, in the order screen 2
# shows them. Each row: the situation's name, the games it covers (SQL), and
# the singled-out side's margin over the spread (positive = covered).
HOME_MARGIN = "result - spread_line"
UNDERDOG_MARGIN = "-sign(spread_line) * (result - spread_line)"
SITUATIONS = [
    ("Home team", "location = 'Home'", HOME_MARGIN),
    (
        "Team on shorter rest",
        "home_rest <> away_rest",
        "CASE WHEN home_rest < away_rest THEN result - spread_line ELSE spread_line - result END",
    ),
    ("Underdog in division games", "div_game = 1", UNDERDOG_MARGIN),
    ("Underdog in non-division games", "div_game = 0", UNDERDOG_MARGIN),
    ("Home team indoors", "location = 'Home' AND roof IN ('dome', 'closed')", HOME_MARGIN),
    ("Home team outdoors", "location = 'Home' AND roof IN ('outdoors', 'open')", HOME_MARGIN),
]


def situation_cover_rate(
    engine: sqlalchemy.Engine,
    game_types: tuple[str, ...] = ALL_GAME_TYPES,
    seasons: tuple[int, ...] = ALL_SEASONS,
    weeks: tuple[int, int] = ALL_WEEKS,
) -> pd.DataFrame:
    """How often the side each situation singles out covered the spread.

    One row per situation per season, then one per situation for all seasons
    combined (season is empty, season_label "All seasons"). Pushes are left
    out. Columns: situation, season, season_label, covers, games, cover_rate
    (a fraction) and the luck range, 50% +/- 1.96 x sqrt(0.25 / games).
    The SQL below is built only from the fixed SITUATIONS list; viewer
    choices arrive as parameters.
    """
    sides = "\n        UNION ALL\n".join(
        f"SELECT {i} AS ord, '{name}' AS situation, season, ({margin}) AS margin"
        f" FROM game WHERE {where} AND game_type = ANY(:game_types)"
        " AND season = ANY(:seasons) AND week BETWEEN :week_lo AND :week_hi"
        " AND result IS NOT NULL AND spread_line IS NOT NULL"
        for i, (name, where, margin) in enumerate(SITUATIONS)
    )
    df = read_sql(
        engine,
        f"""
        WITH sides AS (
        {sides}
        )
        SELECT ord, situation, season,
               count(*) FILTER (WHERE margin > 0) AS covers,
               count(*) AS games
        FROM sides
        WHERE margin <> 0
        GROUP BY GROUPING SETS ((ord, situation, season), (ord, situation))
        ORDER BY season IS NULL, season, ord
        """,
        _filters(game_types, seasons, weeks),
    )
    df["season"] = df["season"].astype("Int64")
    df["season_label"] = [
        "All seasons" if pd.isna(s) else season_label(int(s)) for s in df["season"]
    ]
    df["cover_rate"] = df["covers"] / df["games"]
    half = 1.96 * (0.25 / df["games"]) ** 0.5
    df["luck_low"] = 0.5 - half
    df["luck_high"] = 0.5 + half
    cols = ["situation", "season", "season_label", "covers", "games",
            "cover_rate", "luck_low", "luck_high"]
    return df[cols].reset_index(drop=True)


def furthest_from_even(df: pd.DataFrame, tie: float = 0.001) -> pd.DataFrame:
    """The rows whose cover rate sits furthest from 50%.

    Compares unrounded rates; any row within `tie` (0.1 points) of the
    largest gap counts as tied for furthest. Furthest first.
    """
    gap = (df["cover_rate"] - 0.5).abs()
    return df.loc[gap >= gap.max() - tie].assign(_gap=gap).sort_values(
        "_gap", ascending=False
    ).drop(columns="_gap")


# Back-to-back season pairs; the last one ends in the half-season of 2026.
SEASON_PAIRS = [(2023, 2024), (2024, 2025), (2025, 2026)]


def pair_label(from_season: int, to_season: int) -> str:
    """How a pair of seasons reads on screen, e.g. "2023 to 2024"."""
    return f"{season_label(from_season)} to {season_label(to_season)}"


def carry_over(by_season: pd.DataFrame, measure: str) -> pd.DataFrame:
    """Year-to-year carry-over of one team measure (spec, questions 9 and 12).

    `by_season` has one row per team per season, with columns team, season
    and `measure`. For each back-to-back pair, the Pearson correlation
    (-1 to 1) across the teams present in both seasons. One row per pair:
    from_season, to_season, pair_label, correlation, teams, small_sample
    (True for the pair that ends in the half-season of 2026).
    """
    wide = by_season.pivot(index="team", columns="season", values=measure)
    rows = []
    for f, t in SEASON_PAIRS:
        both = wide[[f, t]].dropna()
        rows.append({
            "from_season": f,
            "to_season": t,
            "pair_label": pair_label(f, t),
            "correlation": both[f].corr(both[t]),
            "teams": len(both),
            "small_sample": t == 2026,
        })
    return pd.DataFrame(rows)


def team_cover_carry_over(
    engine: sqlalchemy.Engine, game_types: tuple[str, ...] = ALL_GAME_TYPES
) -> pd.DataFrame:
    """Does a team's cover rate in one season predict the next? (screen 3, Q9)"""
    return carry_over(team_cover_rate_by_season(engine, game_types), "cover_rate")


def top_eight_hold(
    engine: sqlalchemy.Engine,
    game_types: tuple[str, ...] = ALL_GAME_TYPES,
    by_season: pd.DataFrame | None = None,
) -> pd.DataFrame:
    """Of the eight teams that covered most often in a season, how many were
    above 50% the next season (screen 3, Q9). Teams tied for eighth place
    are all included, so top_teams can exceed eight. One row per pair:
    from_season, to_season, pair_label, top_teams, held, small_sample.

    by_season: team_cover_rate_by_season's result, when the caller already
    has it, to save a second trip to the database.
    """
    if by_season is None:
        by_season = team_cover_rate_by_season(engine, game_types)
    wide = by_season.pivot(index="team", columns="season", values="cover_rate")
    rows = []
    for f, t in SEASON_PAIRS:
        eighth = wide[f].nlargest(8).min()
        top = wide.loc[wide[f] >= eighth]
        rows.append({
            "from_season": f,
            "to_season": t,
            "pair_label": pair_label(f, t),
            "top_teams": len(top),
            "held": int((top[t] > 0.5).sum()),
            "small_sample": t == 2026,
        })
    return pd.DataFrame(rows)


# On-field measures (screen 4, questions 10 to 12). The three measures the
# spec defines, in the order screen 4 shows them: column name, on-screen name.
ON_FIELD_MEASURES = [
    ("net_epa_per_play", "Net EPA per play"),
    ("turnover_margin_per_game", "Turnover margin per game"),
    ("close_game_win_rate", "Close-game win rate"),
]


# One row per team per season with the three on-field measures, each built
# from the spec's wording. Plays take their season and game type from game.
ON_FIELD_SQL = """
    WITH games AS (
        SELECT game_id, season, home_team, away_team, result
        FROM game
        WHERE result IS NOT NULL AND game_type = ANY(:game_types)
          AND week BETWEEN :week_lo AND :week_hi
    ), real_plays AS (
        SELECT g.season, p.posteam, p.defteam, p.epa
        FROM play p JOIN games g USING (game_id)
        WHERE p.play_type IN ('pass', 'run') AND p.epa IS NOT NULL
    ), offense AS (
        SELECT season, posteam AS team, avg(epa) AS epa
        FROM real_plays GROUP BY season, posteam
    ), defense AS (
        SELECT season, defteam AS team, avg(epa) AS epa
        FROM real_plays GROUP BY season, defteam
    ), turnovers AS (
        -- interception and fumble_lost are blank only on plays with neither
        SELECT g.season, p.posteam, p.defteam,
               coalesce(p.interception, 0) + coalesce(p.fumble_lost, 0) AS n
        FROM play p JOIN games g USING (game_id)
    ), giveaways AS (
        SELECT season, posteam AS team, sum(n) AS n
        FROM turnovers WHERE posteam IS NOT NULL GROUP BY season, posteam
    ), takeaways AS (
        SELECT season, defteam AS team, sum(n) AS n
        FROM turnovers WHERE defteam IS NOT NULL GROUP BY season, defteam
    ), team_games AS (
        -- one row per team per game; margin is the team's points minus its opponent's
        SELECT season, home_team AS team, result AS margin FROM games
        UNION ALL
        SELECT season, away_team AS team, -result AS margin FROM games
    ), played AS (
        SELECT season, team, count(*) AS games,
               sum(CASE WHEN margin > 0 THEN 1.0 WHEN margin = 0 THEN 0.5 ELSE 0 END)
                   FILTER (WHERE abs(margin) <= 8) AS close_wins,
               count(*) FILTER (WHERE abs(margin) <= 8) AS close_games
        FROM team_games GROUP BY season, team
    )
    SELECT pl.team, pl.season,
           o.epa - d.epa AS net_epa_per_play,
           (coalesce(take.n, 0) - coalesce(give.n, 0))::float / pl.games
               AS turnover_margin_per_game,
           pl.close_wins / nullif(pl.close_games, 0) AS close_game_win_rate
    FROM played pl
    JOIN offense o ON o.season = pl.season AND o.team = pl.team
    JOIN defense d ON d.season = pl.season AND d.team = pl.team
    LEFT JOIN giveaways give ON give.season = pl.season AND give.team = pl.team
    LEFT JOIN takeaways take ON take.season = pl.season AND take.team = pl.team
"""


def team_on_field_by_season(
    engine: sqlalchemy.Engine,
    game_types: tuple[str, ...] = ALL_GAME_TYPES,
    weeks: tuple[int, int] = ALL_WEEKS,
) -> pd.DataFrame:
    """Each team's on-field measures and cover rate in each season (screen 4).

    Net EPA per play: mean epa on the team's real plays on offense
    (posteam = team) minus mean epa on its opponents' real plays
    (defteam = team); real plays have play_type in ('pass', 'run') and a
    non-missing epa. Turnover margin per game: (takeaways - giveaways) /
    games played, where giveaways are interception + fumble_lost on plays
    with posteam = team and takeaways the same with defteam = team, all play
    types. Close-game win rate: wins / games among the team's games with
    |result| <= 8, a tie counting as half a win. Cover rate as in
    team_cover_rate_by_season. Season is game.season.

    One row per team per season: team, season, label, net_epa_per_play,
    turnover_margin_per_game, close_game_win_rate and cover_rate (fractions
    for the rates), ordered by team then season.
    """
    measures = [column for column, _ in ON_FIELD_MEASURES]
    df = read_sql(engine, ON_FIELD_SQL, _filters(game_types, ALL_SEASONS, weeks))
    df[measures] = df[measures].astype(float)  # SQL numerics arrive as Decimal
    covers = team_cover_rate_by_season(engine, game_types, weeks)
    df = df.merge(covers[["team", "season", "label", "games", "cover_rate"]], on=["team", "season"])
    return df[["team", "season", "label", "games", *measures, "cover_rate"]].sort_values(
        ["team", "season"], ignore_index=True
    )


def cover_rate_links(
    engine: sqlalchemy.Engine,
    game_types: tuple[str, ...] = ALL_GAME_TYPES,
    by_season: pd.DataFrame | None = None,
) -> pd.DataFrame:
    """How strongly each on-field measure goes with covering (screen 4, Q10, Q11).

    The Pearson correlation (-1 to 1), across all team-seasons (2026
    included), between team cover rate and each measure in
    ON_FIELD_MEASURES. One row per measure, in that order: measure (column
    name), label (on-screen name), correlation and team_seasons (rows used).

    by_season: team_on_field_by_season's result, when the caller already has
    it, to save a second trip to the database.
    """
    if by_season is None:
        by_season = team_on_field_by_season(engine, game_types)
    rows = []
    for column, label in ON_FIELD_MEASURES:
        both = by_season[["cover_rate", column]].dropna()
        rows.append({
            "measure": column,
            "label": label,
            "correlation": both["cover_rate"].corr(both[column]),
            "team_seasons": len(both),
        })
    return pd.DataFrame(rows)


def on_field_carry_over(
    engine: sqlalchemy.Engine,
    game_types: tuple[str, ...] = ALL_GAME_TYPES,
    by_season: pd.DataFrame | None = None,
) -> pd.DataFrame:
    """Which on-field measure carries over from one season to the next?
    (screen 4, Q12): skill repeats, luck does not.

    For each measure in ON_FIELD_MEASURES, in that order, its year-to-year
    carry-over as carry_over() computes it: the Pearson correlation (-1 to
    1) across the teams present in both seasons of each back-to-back pair.
    One row per measure per pair, pairs in season order: measure (column
    name), label (on-screen name), from_season, to_season, pair_label,
    correlation, teams and small_sample.

    When by_season is given, game_types is ignored: pass a by_season built
    with the same game_types, or the figures will match the wrong filter.

    by_season: team_on_field_by_season's result, when the caller already has
    it, to save a second trip to the database.
    """
    if by_season is None:
        by_season = team_on_field_by_season(engine, game_types)
    frames = [
        carry_over(by_season, column).assign(measure=column, label=label)
        for column, label in ON_FIELD_MEASURES
    ]
    df = pd.concat(frames, ignore_index=True)
    return df[[
        "measure", "label", "from_season", "to_season", "pair_label",
        "correlation", "teams", "small_sample",
    ]]
