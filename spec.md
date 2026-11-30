# Spec: Beat the Line

The source of truth for what the dashboard builds. Written from
`briefs/stakeholder-email.md` with `/dashkit:spec`.

## Stakeholder and decision

- **Reader:** Jaxon Smith, Director of Betting Products, Endzone Football.
- **Audience in the room:** Endzone's leadership group, some of whom know the
  betting world well. Jaxon will show them the dashboard, so it is built for
  them too: every figure must survive an expert's question, especially how
  the half-season of 2026 is weighed against the three full seasons.
- **Decision:** At the leadership meeting on Wednesday, December 9, 2026,
  whether Endzone launches a paid weekly "Beat the Line" report that tells
  subscribers which kinds of NFL games the betting market tends to misjudge,
  and so whether to ask for its budget and staff.
- **What the dashboard must show for that decision:** whether there is a real,
  lasting pattern in how the market misjudges games (2023 through week 9 of
  2026), or only noise. A finding that the pattern does not last from one
  season to the next is a valid answer and points toward not launching.

## Framed questions

A team **covers** when it beats the betting line: the favorite wins by more
than the spread, or the underdog loses by less than the spread (or wins).
If the market were perfectly accurate, favorites would cover in 50% of games.

**Brief question 1: How well does the betting market predict NFL games, and
has that changed from season to season?**

1. In each season (2023, 2024, 2025, and 2026 through week 9), in what share
   of games did the favorite cover the spread, and how far is that from 50%?
2. In each season, by how many points did the actual final margin miss the
   spread, on average (the size of the market's misses, not their direction)?
3. Do the seasons' favorite cover rates differ by more than chance alone
   would explain? Each season's rate is shown with its luck range: the band
   a perfectly accurate market would still produce over that season's number
   of games, so the 136-game 2026 season shows a wider band than a full
   season.

**Brief question 2: Are there game situations where the market is
consistently wrong?**

4. For each of four situations, how often does the side it singles out cover
   the spread, against 50%, and over how many games?
   - **Home field:** the home team.
   - **Short rest:** the team with fewer rest days than its opponent.
   - **Division rivalry:** the underdog in division games, next to the
     underdog in non-division games.
   - **Indoors vs outdoors:** the home team in indoor games (dome or closed
     roof), next to the home team in outdoor games.
5. Does each situation lean the same way in every full season (2023, 2024,
   2025)?
6. Which situation sits furthest from 50% over all seasons combined, and is
   that gap outside its luck range?

**Brief question 3: Which teams have beaten the market most often, which
have disappointed most, and are they the same from year to year?**

7. Over 2023 through 2026 combined, which five teams covered most often and
   which five least often, and over how many games each?
8. What was each team's cover rate in each season, side by side?
9. Between each pair of back-to-back seasons (2023 to 2024, 2024 to 2025,
   2025 to 2026), does a team's cover rate in one season predict its rate in
   the next? Of the eight teams that covered most often in a season, how
   many stayed above 50% the next season? The 2025 to 2026 pair rests on
   eight or nine games per team and is marked as a small sample.

**Brief question 4: What happens on the field that explains it: better play
per snap, or luck such as turnovers and close finishes?**

10. For each team and season, do teams with higher cover rates also have
    higher per-play efficiency (net EPA per play: offense's expected points
    added per real pass or run play, minus the defense's allowed)?
11. For each team and season, do teams with higher cover rates also have a
    higher turnover margin per game (takeaways minus giveaways, counting
    interceptions and lost fumbles) or a higher win rate in close games
    (decided by eight points or fewer)?
12. From one season to the next, which carries over more: a team's per-play
    efficiency, or its turnover margin and close-game win rate?

## Metric definitions

**Rules that apply to every metric**

- **Games:** regular season and playoffs (`game_type` in REG, WC, DIV, CON,
  SB). 2026 has no playoff games yet; screens say so.
- **Season** is `game.season` (the year the season starts), never the
  calendar year of `gameday`, so January and February games stay in their
  season.
- **Pushes** (`result = spread_line`, 25 games) count neither as a cover nor
  as a miss, and are left out of every cover rate. There are no games with a
  spread of 0.
- **Weighting of 2026:** by game. Each game counts once, whatever its season.
  Per-season figures are rates, never totals, so the half-season of 2026
  does not look half as tall; all-season figures pool the games, so 2026's
  136 games carry about 14% of the weight rather than a full season's 25%.
  Every 2026 label reads "2026 (through week 9)".
- **Luck range** for a cover rate over *n* games: 50% ± 1.96 × √(0.25 / *n*),
  the band a perfectly accurate market would produce 95% of the time. About
  ±5.8 points for a full season and ±8.6 points for 2026.
- **Real plays** are rows of `play` with `play_type` in ('pass', 'run') and
  a non-missing `epa`. Penalties, timeouts, kicks, kneels, spikes and
  markers are left out (database issue 1).

| Metric | Formula | Granularity | Filters | Source |
|---|---|---|---|---|
| Favorite cover rate (Q1, Q3) | Games where the favorite covered ÷ games. Home is favorite when `spread_line > 0` and covers when `result > spread_line`; away is favorite when `spread_line < 0` and covers when `result < spread_line` | One row per season, and one for all seasons | Pushes excluded | `game.season`, `spread_line`, `result` |
| Average miss (Q2) | Mean of \|`result` − `spread_line`\| in points | One row per season | All games with a result | `game.season`, `spread_line`, `result` |
| Luck range (Q3, Q6) | 50% ± 1.96 × √(0.25 / *n*), *n* = games in the rate | One row per rate shown | Same games as the rate | Derived from the game count |
| Team covers | For the home team, covered when `result > spread_line`; for the away team, covered when `result < spread_line` | One row per team per game (two per game) | Pushes excluded | `game.home_team`, `away_team`, `spread_line`, `result` |
| Situation cover rate (Q4, Q5, Q6) | Games where the singled-out side covered ÷ games in the situation. **Home field:** home team, neutral sites left out. **Short rest:** the team with fewer rest days; games with equal rest left out. **Division:** the underdog, in division games and in non-division games. **Indoors vs outdoors:** the home team, indoors (`roof` dome or closed) and outdoors (`roof` outdoors or open), neutral sites left out | One row per situation per season, and one per situation for all seasons | Pushes excluded | `game.location`, `home_rest`, `away_rest`, `div_game`, `roof`, `spread_line`, `result` |
| Team cover rate (Q7, Q8, Q9) | Team's covered games ÷ team's games | One row per team per season, and one per team for all seasons | Pushes excluded | Team covers |
| Year-to-year carry-over (Q9, Q12) | Correlation (Pearson, −1 to 1) across the 32 teams between a measure in one season and the same measure the next season | One row per pair of back-to-back seasons per measure | Pairs 2023–24, 2024–25, 2025–26; 2025–26 marked as a small sample | Team cover rate; net EPA per play; turnover margin per game; close-game win rate |
| Top-eight hold rate (Q9) | Of the eight teams with the highest cover rate in a season, how many had a cover rate above 50% the next season | One row per pair of back-to-back seasons | Ties at eighth place all included | Team cover rate |
| Net EPA per play (Q10, Q12) | Mean `epa` on the team's real plays on offense (`posteam` = team) minus mean `epa` on its opponents' real plays (`defteam` = team) | One row per team per season | Real plays only | `play.game_id`, `posteam`, `defteam`, `play_type`, `epa`; `game.season` |
| Turnover margin per game (Q11, Q12) | (Takeaways − giveaways) ÷ games played. Giveaways: sum of `interception` + `fumble_lost` on plays where `posteam` = team; takeaways: the same where `defteam` = team. All play types count | One row per team per season | None beyond the season | `play.posteam`, `defteam`, `interception`, `fumble_lost`; `game.season` |
| Close-game win rate (Q11, Q12) | Wins ÷ games among the team's games decided by eight points or fewer (\|`result`\| ≤ 8); a tie counts as half a win | One row per team per season | Close games only (540 of 991) | `game.home_team`, `away_team`, `result`, `season` |
| Cover rate vs on-field measure (Q10, Q11) | Correlation (Pearson) across team-seasons between team cover rate and each of net EPA per play, turnover margin per game and close-game win rate | One row per measure | All team-seasons, 2026 included | Team cover rate and the three measures |

## Data sources

All tables are in the `endzone` database on the course server. Each column
below was confirmed by a read-only query on 2026-11-30.

| Table | One row per | Columns used |
|---|---|---|
| `game` | Game (991 rows: 285 in each of 2023 to 2025, 136 in 2026) | `game_id`, `season`, `week`, `game_type`, `home_team`, `away_team`, `location`, `roof`, `home_rest`, `away_rest`, `div_game`, `spread_line`, `result` |
| `play` | Play row within a game (171,750 rows; about 12.7% are not real plays) | `game_id`, `posteam`, `defteam`, `play_type`, `epa`, `interception`, `fumble_lost` |
| `team` | Team abbreviation (36 rows; LAR, OAK, SD and STL have no games) | `team_abbr`, `team_name` (for labels only) |

Known issues from the database guide that shape these definitions: rows that
are not plays (issue 1), the nine-week 2026 season (issue 2), seasons that
cross the calendar year (issue 3), and the four extra team abbreviations
(issue 4).

## Screens and interactions

A cover page and four screens, one per brief question, in the brief's order.
Filters sit in the sidebar and apply to the whole screen.

| Screen | Answers | Filters (default first) |
|---|---|---|
| **Cover** | None: the database's name and the stakeholder brief, word for word | None |
| **1. How accurate is the market?** | Q1, Q2, Q3 | Game type: All games / Regular season only |
| **2. Where does the market get it wrong?** | Q4, Q5, Q6 | Game type: All games / Regular season only. Seasons: multi-select of 2023, 2024, 2025, 2026 (through week 9), all selected |
| **3. Which teams beat the market?** | Q7, Q8, Q9 | Game type: All games / Regular season only. Seasons: multi-select, all selected |
| **4. What explains it on the field?** | Q10, Q11, Q12 | Game type: All games / Regular season only |

- **Game type** narrows every figure on the screen. "Regular season only"
  keeps `game_type = 'REG'`.
- **Seasons** narrows the all-season figures (Q4, Q6, Q7). The figures that
  compare seasons with one another (Q5, Q8, Q9) always show every season,
  since dropping one would break the comparison.
- Every 2026 label reads "2026 (through week 9)", and every all-season
  figure states how many games it rests on.

## Acceptance criteria

## Out of scope
