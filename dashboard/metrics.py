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
        GROUP BY season
        ORDER BY season
        """,
        {"game_types": list(game_types)},
    )
    df["label"] = df["season"].map(season_label)
    df["cover_rate"] = df["covers"] / df["games"]
    half = 1.96 * (0.25 / df["games"]) ** 0.5
    df["luck_low"] = 0.5 - half
    df["luck_high"] = 0.5 + half
    return df[["season", "label", "covers", "games", "cover_rate", "luck_low", "luck_high"]]



# Team covers: one row per team per game, pushes left out. The home team
# covers when result > spread_line, the away team when result < spread_line.
TEAM_COVERS_SQL = """
    WITH team_covers AS (
        SELECT season, home_team AS team, (result > spread_line)::int AS covered
        FROM game
        WHERE result IS NOT NULL AND spread_line IS NOT NULL
          AND result <> spread_line AND game_type = ANY(:game_types)
        UNION ALL
        SELECT season, away_team AS team, (result < spread_line)::int AS covered
        FROM game
        WHERE result IS NOT NULL AND spread_line IS NOT NULL
          AND result <> spread_line AND game_type = ANY(:game_types)
    )
"""


def team_cover_rate(
    engine: sqlalchemy.Engine, game_types: tuple[str, ...] = ALL_GAME_TYPES
) -> pd.DataFrame:
    """Each team's cover rate over all seasons pooled (screen 3, question 7).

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
        {"game_types": list(game_types)},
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
        {"game_types": list(game_types)},
    )
    df["label"] = df["season"].map(season_label)
    df["cover_rate"] = df["covers"] / df["games"]
    return df[["team", "season", "label", "covers", "games", "cover_rate"]]
