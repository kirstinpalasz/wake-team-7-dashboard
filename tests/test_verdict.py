"""The cover page's verdict: every number equals an independent SQL answer."""

from conftest import scalar
from test_app import open_app

PLAYED = ("result IS NOT NULL AND spread_line IS NOT NULL AND result <> spread_line "
          "AND game_type IN ('REG','WC','DIV','CON','SB')")
# Margin by which the home side beat the line (positive = home covered).
H = "(result - spread_line)"
DOG = f"(CASE WHEN spread_line < 0 THEN {H} ELSE -{H} END)"

SITUATIONS = f"""
    SELECT s.name, count(*) AS n, avg((s.margin > 0)::int) AS rate
    FROM game g CROSS JOIN LATERAL (VALUES
        ('home', {H}, location <> 'Neutral'),
        ('rest', CASE WHEN home_rest < away_rest THEN {H} ELSE -{H} END, home_rest <> away_rest),
        ('div', {DOG}, div_game = 1),
        ('nondiv', {DOG}, div_game = 0),
        ('in', {H}, location <> 'Neutral' AND roof IN ('dome','closed')),
        ('out', {H}, location <> 'Neutral' AND roof IN ('outdoors','open'))
    ) AS s(name, margin, keep)
    WHERE s.keep AND {PLAYED}
    GROUP BY s.name
"""


def tiles(at):
    return [m.value for m in at.metric]


def test_cover_verdict_counts_match_sql(engine):
    seasons = scalar(engine, f"""
        SELECT count(*) FILTER (WHERE abs(rate - 0.5) > 1.96 * sqrt(0.25 / n))
               || ' of ' || count(*)
        FROM (SELECT count(*) AS n, avg((sign(spread_line) * {H} > 0)::int) AS rate
              FROM game WHERE {PLAYED} GROUP BY season) s""")
    situations = scalar(engine, f"""
        SELECT count(*) FILTER (WHERE abs(rate - 0.5) > 1.96 * sqrt(0.25 / n))
               || ' of ' || count(*) FROM ({SITUATIONS}) s""")

    at = open_app()
    assert not at.exception, [e.value for e in at.exception]
    assert tiles(at)[:2] == [seasons, situations]


def test_cover_carry_over_matches_sql(engine):
    sql = f"""
        WITH t AS (
            SELECT season, home_team AS team, {H} AS m FROM game WHERE {PLAYED}
            UNION ALL
            SELECT season, away_team, -{H} FROM game WHERE {PLAYED}),
        r AS (SELECT season, team, avg((m > 0)::int)::float AS rate FROM t GROUP BY season, team)
        SELECT string_agg(to_char(c, 'FM990.00'), ', ' ORDER BY season),
               (array_agg(to_char(c, 'FM990.00') ORDER BY season DESC))[2]
        FROM (SELECT a.season, corr(a.rate, b.rate)::numeric AS c
              FROM r a JOIN r b ON b.team = a.team AND b.season = a.season + 1
              GROUP BY a.season) p"""
    from sqlalchemy import text
    with engine.connect() as conn:
        rates, latest = conn.execute(text(sql)).one()

    at = open_app()
    # The card shows the latest full-season pair (2024 to 2025); the pair
    # ending in 2026 (wk 1–9) is named as an early read.
    full = rates.split(", ")
    assert tiles(at)[2] == latest == full[1]
    note = [c.value for c in at.caption if c.value.startswith("Carry-over, full seasons")]
    assert len(note) == 1
    assert f"2023 to 2024 {full[0]}, 2024 to 2025 {full[1]}" in note[0]
    assert f"Early read, 2025 to 2026 (wk 1–9): {full[2]}" in note[0]


def test_cover_limit_range_matches_sql(engine):
    low, high = [
        scalar(engine, f"SELECT {agg}(196 * sqrt(0.25 / n)) FROM ({SITUATIONS}) s")
        for agg in ("min", "max")
    ]
    shown = "\n".join(m.value for m in open_app().markdown)
    assert f"{float(low):.1f} to {float(high):.1f} points" in shown


def test_cover_headline_says_do_not_launch(engine):
    at = open_app()
    assert any(h.value.startswith("Don't launch") for h in at.header)
