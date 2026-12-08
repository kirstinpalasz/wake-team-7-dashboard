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
    return "2026 (through week 9)" if season == 2026 else str(season)


def favorite_cover_rate(
    engine: sqlalchemy.Engine, game_types: tuple[str, ...] = ALL_GAME_TYPES
) -> pd.DataFrame:
    """Share of games each season in which the betting favorite covered.

    Home is the favorite when spread_line > 0 and covers when result >
    spread_line; away is the favorite when spread_line < 0 and covers when
    result < spread_line. Pushes (result = spread_line) are left out.
    One row per season: season, label, covers, games, cover_rate (a
    fraction) and the luck range, 50% +/- 1.96 x sqrt(0.25 / games).
    """
    return _favorite_covers(engine, game_types, last_week=None)


def _favorite_covers(
    engine: sqlalchemy.Engine, game_types: tuple[str, ...], last_week: int | None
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
        GROUP BY season
        ORDER BY season
        """,
        {"game_types": list(game_types), "last_week": last_week},
    )
    df["label"] = df["season"].map(season_label)
    df["cover_rate"] = df["covers"] / df["games"]
    half = 1.96 * (0.25 / df["games"]) ** 0.5
    df["luck_low"] = 0.5 - half
    df["luck_high"] = 0.5 + half
    return df[["season", "label", "covers", "games", "cover_rate", "luck_low", "luck_high"]]


def weeks_1_9_cover_rate(
    engine: sqlalchemy.Engine, game_types: tuple[str, ...] = ALL_GAME_TYPES
) -> pd.DataFrame:
    """Favorite cover rate over weeks 1 to 9 of each season (screen 1, Q13).

    Same favorite covers as favorite_cover_rate, over games with week <= 9
    only; those are all regular season, so the game types chosen do not
    change it. Pushes are left out. One row per season: season, label,
    covers, games, cover_rate (a fraction) and the luck range,
    50% +/- 1.96 x sqrt(0.25 / games).
    """
    return _favorite_covers(engine, game_types, last_week=9)


def average_miss(
    engine: sqlalchemy.Engine, game_types: tuple[str, ...] = ALL_GAME_TYPES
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
        GROUP BY season
        ORDER BY season
        """,
        {"game_types": list(game_types)},
    )
    df["label"] = df["season"].map(season_label)
    df["average_miss"] = df["average_miss"].astype(float)
    return df[["season", "label", "games", "average_miss"]]


# Team covers: one row per team per game, pushes left out. The home team
# covers when result > spread_line, the away team when result < spread_line.
TEAM_COVERS_SQL = """
    WITH team_covers AS (
        SELECT season, home_team AS team, (result > spread_line)::int AS covered
        FROM game
        WHERE result IS NOT NULL AND spread_line IS NOT NULL
          AND result <> spread_line AND game_type = ANY(:game_types)
          AND season = ANY(:seasons)
        UNION ALL
        SELECT season, away_team AS team, (result < spread_line)::int AS covered
        FROM game
        WHERE result IS NOT NULL AND spread_line IS NOT NULL
          AND result <> spread_line AND game_type = ANY(:game_types)
          AND season = ANY(:seasons)
    )
"""


def team_cover_rate(
    engine: sqlalchemy.Engine,
    game_types: tuple[str, ...] = ALL_GAME_TYPES,
    seasons: tuple[int, ...] = ALL_SEASONS,
) -> pd.DataFrame:
    """Each team's cover rate over the chosen seasons pooled (screen 3, question 7).

    Team covers: the home team covers when result > spread_line, the away
    team when result < spread_line; one row per team per game, pushes
    (result = spread_line) left out. One row per team: team, covers, games
    and cover_rate (a fraction), highest cover rate first (ties by team).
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
        {"game_types": list(game_types), "seasons": list(seasons)},
    )
    df["cover_rate"] = df["covers"] / df["games"]
    return df[["team", "covers", "games", "cover_rate"]]


def team_cover_rate_by_season(
    engine: sqlalchemy.Engine, game_types: tuple[str, ...] = ALL_GAME_TYPES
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
        {"game_types": list(game_types), "seasons": list(ALL_SEASONS)},
    )
    df["label"] = df["season"].map(season_label)
    df["cover_rate"] = df["covers"] / df["games"]
    return df[["team", "season", "label", "covers", "games", "cover_rate"]]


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
        " AND season = ANY(:seasons)"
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
        {"game_types": list(game_types), "seasons": list(seasons)},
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
    engine: sqlalchemy.Engine, game_types: tuple[str, ...] = ALL_GAME_TYPES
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
    df = read_sql(engine, ON_FIELD_SQL, {"game_types": list(game_types)})
    df[measures] = df[measures].astype(float)  # SQL numerics arrive as Decimal
    covers = team_cover_rate_by_season(engine, game_types)
    df = df.merge(covers[["team", "season", "label", "cover_rate"]], on=["team", "season"])
    return df[["team", "season", "label", *measures, "cover_rate"]].sort_values(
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
