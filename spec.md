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

13. Over the same stretch of each season, weeks 1 to 9, in what share of
    games did the favorite cover, season by season? This sets 2026 next to
    the first nine weeks of 2023, 2024 and 2025, so the half-season is
    compared like with like. (Added after review; numbered 13 so the other
    numbers stay as they are.)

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
   that gap outside its luck range? Picking the most extreme of six rates
   and then checking it against a 95% band is a lenient test, so the screen
   says so: if even the most extreme situation stays inside its luck range,
   no situation shows a pattern beyond chance.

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
14. As the favorite and as the underdog, how often did each team cover the
    spread, and what would $100 on its moneyline have won or lost per bet?
15. For one team picked by the viewer, what was its spread in each game, in
    date order, and did it cover?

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
  ±5.8 to ±6.1 points for a full season (the game count differs by season
  and game type) and ±8.6 points for 2026.
- **Real plays** are rows of `play` with `play_type` in ('pass', 'run') and
  a non-missing `epa`. Penalties, timeouts, kicks, kneels, spikes and
  markers are left out (database issue 1).

| Metric | Formula | Granularity | Filters | Source |
|---|---|---|---|---|
| Favorite cover rate (Q1, Q3) | Games where the favorite covered ÷ games. Home is favorite when `spread_line > 0` and covers when `result > spread_line`; away is favorite when `spread_line < 0` and covers when `result < spread_line` | One row per season, and one for all seasons | Pushes excluded | `game.season`, `spread_line`, `result` |
| First-nine-weeks favorite cover rate (Q13) | Favorite cover rate, as above, over games with `week` ≤ 9 | One row per season | Pushes excluded; weeks 1 to 9 only (all regular season, so Game type does not change it) | `game.season`, `week`, `spread_line`, `result` |
| Average miss (Q2) | Mean of \|`result` − `spread_line`\| in points | One row per season | All games with a result | `game.season`, `spread_line`, `result` |
| Luck range (Q3, Q6) | 50% ± 1.96 × √(0.25 / *n*), *n* = games in the rate | One row per rate shown | Same games as the rate | Derived from the game count |
| Team covers | For the home team, covered when `result > spread_line`; for the away team, covered when `result < spread_line` | One row per team per game (two per game) | Pushes excluded | `game.home_team`, `away_team`, `spread_line`, `result` |
| Situation cover rate (Q4, Q5, Q6) | Games where the singled-out side covered ÷ games in the situation. **Home field:** home team, neutral sites left out. **Short rest:** the team with fewer rest days; games with equal rest left out. **Division:** the underdog, in division games and in non-division games. **Indoors vs outdoors:** the home team, indoors (`roof` dome or closed) and outdoors (`roof` outdoors or open), neutral sites left out | One row per situation per season, and one per situation for all seasons | Pushes excluded | `game.location`, `home_rest`, `away_rest`, `div_game`, `roof`, `spread_line`, `result` |
| Team cover rate (Q7, Q8, Q9) | Team's covered games ÷ team's games | One row per team per season, and one per team for all seasons | Pushes excluded | Team covers |
| Year-to-year carry-over (Q9, Q12) | Correlation (Pearson, −1 to 1) across the 32 teams between a measure in one season and the same measure the next season | One row per pair of back-to-back seasons per measure | Pairs 2023–24, 2024–25, 2025–26; 2025–26 marked as a small sample | Team cover rate; net EPA per play; turnover margin per game; close-game win rate |
| Top-eight hold rate (Q9) | Of the eight teams with the highest cover rate in a season, how many had a cover rate above 50% the next season | One row per pair of back-to-back seasons | Ties at eighth place all included | Team cover rate |
| Team role (Q14) | The favorite is the side the spread favors: home when `spread_line > 0`, away when `spread_line < 0`; the other side is the underdog | One row per team per game | None | `game.spread_line` |
| Cover rate by role (Q14) | Team covers (as above) ÷ team's games, split by role | One row per team per role | Pushes excluded | Team covers, team role |
| Moneyline profit per $100 (Q14) | Mean, over the team's games in the role, of what $100 on its moneyline returned: on a win, the odds when positive or 100 × 100 ÷ \|odds\| when negative; −$100 on a loss; $0 on a tie | One row per team per role, one per role for all teams, and one per team for both roles together (overall, which orders the chart) | Ties count as $0; every game has both moneylines | `game.home_moneyline`, `away_moneyline`, `result`, team role |
| Spread profit per $100 (Q14) | Mean, over the team's games, of what $100 against the spread returned at the standard −110 price (the database records spreads but not their odds): $90.91 on a cover, −$100 on a miss, $0 on a push | One row per team per role, and one per team for both roles together | Pushes count as $0 | Team covers, team role |
| Team spread by game (Q15) | The line from the team's side: −`spread_line` at home, `spread_line` away (negative = favored); covered when the team's margin + its spread > 0 | One row per game of the picked team, in `gameday` order | Pushes shown but left out of the rate | `game.gameday`, `home_team`, `away_team`, `spread_line`, `result` |
| Net EPA per play (Q10, Q12) | Mean `epa` on the team's real plays on offense (`posteam` = team) minus mean `epa` on its opponents' real plays (`defteam` = team) | One row per team per season | Real plays only | `play.game_id`, `posteam`, `defteam`, `play_type`, `epa`; `game.season` |
| Turnover margin per game (Q11, Q12) | (Takeaways − giveaways) ÷ games played. Giveaways: sum of `interception` + `fumble_lost` on plays where `posteam` = team; takeaways: the same where `defteam` = team. All play types count | One row per team per season | None beyond the season | `play.posteam`, `defteam`, `interception`, `fumble_lost`; `game.season` |
| Close-game win rate (Q11, Q12) | Wins ÷ games among the team's games decided by eight points or fewer (\|`result`\| ≤ 8); a tie counts as half a win | One row per team per season | Close games only (540 of 991) | `game.home_team`, `away_team`, `result`, `season` |
| Cover rate vs on-field measure (Q10, Q11) | Correlation (Pearson) across team-seasons between team cover rate and each of net EPA per play, turnover margin per game and close-game win rate | One row per measure | All team-seasons, 2026 included | Team cover rate and the three measures |

## Data sources

All tables are in the `endzone` database on the course server. Each column
below was confirmed by a read-only query on 2026-11-30.

| Table | One row per | Columns used |
|---|---|---|
| `game` | Game (991 rows: 285 in each of 2023 to 2025, 136 in 2026) | `game_id`, `season`, `week`, `game_type`, `home_team`, `away_team`, `location`, `roof`, `home_rest`, `away_rest`, `div_game`, `spread_line`, `result`, `gameday`, `home_moneyline`, `away_moneyline` |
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
| **1. How accurate is the market?** | Q1, Q2, Q3, Q13 | Game type: All games / Regular season only |
| **2. Where does the market get it wrong?** | Q4, Q5, Q6 | Game type: All games / Regular season only. Seasons: multi-select of 2023, 2024, 2025, 2026 (through week 9), all selected |
| **3. Which teams beat the market?** | Q7, Q8, Q9, Q14, Q15 | Game type: All games / Regular season only. Seasons: multi-select, all selected. Weeks: range slider, 1 to 22 (all weeks). Team (on the page, above the Q15 chart): one team, the best team by default |
| **4. What explains it on the field?** | Q10, Q11, Q12 | Game type: All games / Regular season only |

- **Game type** narrows every figure on the screen. "Regular season only"
  keeps `game_type = 'REG'`.
- **Seasons** narrows the all-season figures (Q4, Q6, Q7). The figures that
  compare seasons with one another (Q5, Q8, Q9) always show every season,
  since dropping one would break the comparison.
- **Weeks** (screen 3) keeps games from the first to the last week chosen
  (weeks 19 to 22 are the playoffs). Like Seasons, it narrows the all-season
  figures (Q7, Q14, Q15) and leaves the season comparisons (Q8, Q9) whole.
  When the filters leave no games, the screen says so.
- **Team** (screen 3) is the one control outside the sidebar: it sits above
  the chart it drives (Q15) and changes nothing else on the screen.
- Every 2026 label reads "2026 (through week 9)", and every all-season
  figure states how many games it rests on.

## Acceptance criteria

Values come from read-only queries on 2026-11-30. Rates are rounded to one
decimal place, correlations to two. "All games" is the default Game type and
"all seasons" the default Seasons selection.

- **AC-1** (question 1): Given all games, when screen 1 loads, then the favorite cover rate reads 52.0% for 2023 (271 games), 52.7% for 2024 (281), 48.6% for 2025 (284) and 51.5% for 2026 (through week 9) (130).
- **AC-2** (question 1): Given Regular season only, when screen 1 loads, then the favorite cover rate reads 53.1% for 2023 (258 games), 53.4% for 2024 (268), 48.3% for 2025 (271) and 51.5% for 2026 (through week 9) (130).
- **AC-3** (question 1): Given all games in 2023, when the favorite cover rate is computed, then it rests on 271 games: the 285 games of the season less its 14 pushes.
- **AC-4** (question 2): Given all games, when screen 1 loads, then the average miss reads 9.98 points for 2023, 9.70 for 2024, 9.67 for 2025 and 9.49 for 2026 (through week 9).
- **AC-5** (question 3): Given all games, when screen 1 loads, then each season's luck range is 50% ± 1.96 × √(0.25 / n): ±6.0 points for 2023 (271 games) and ±8.6 points for 2026 (130 games), and the 2026 band is wider than every full season's.
- **AC-6** (question 3): Given all games, when screen 1 loads, then every season's favorite cover rate lies inside its luck range.
- **AC-7** (question 4): Given all games and all seasons, when screen 2 loads, then the cover rates read: home team 49.7% (939 games); team on shorter rest 47.4% (365); underdog in division games 52.1% (330) next to underdog in non-division games 47.2% (636); home team indoors 47.2% (303) next to home team outdoors 50.9% (636).
- **AC-8** (question 4): Given all games and only 2023 selected under Seasons, when screen 2 loads, then the home team's cover rate reads 49.8%.
- **AC-9** (question 5): Given all games, when screen 2 loads, then no situation's side covers on the same side of 50% in all three of 2023, 2024 and 2025 (for example, the team on shorter rest reads 48.0%, 56.0%, 45.5%).
- **AC-10** (question 6): Given all games and all seasons, when screen 2 loads, then no situation lies outside its luck range, and the screen names the two furthest from 50% as tied: the underdog in non-division games (47.17%, 636 games, luck range ±3.9 points) and the home team indoors (47.19%, 303 games, ±5.6 points). "Furthest" compares unrounded rates; two gaps within 0.1 points of each other count as a tie.
- **AC-11** (question 7): Given all games and all seasons, when screen 3 loads, then the five teams that covered most often are DET 60.7% (61 games), JAX 60.0% (60), LA 60.0% (65), PIT 59.0% (61) and CHI 58.9% (56), and the five least often are TEN 35.1% (57), ATL 38.3% (60), NYJ 39.7% (58), NO 43.1% (58) and CAR 44.8% (58).
- **AC-12** (question 7): Given Regular season only and all seasons, when screen 3 loads, then the team that covered most often is PIT at 62.1% (58 games).
- **AC-13** (question 8): Given all games, when screen 3 loads, then DET's cover rate reads 70.0% for 2023 (20 games), 70.6% for 2024 (17), 47.1% for 2025 (17) and 42.9% for 2026 (through week 9) (7).
- **AC-14** (question 8): Given only 2026 selected under Seasons, when screen 3 loads, then the season-by-season table still shows all four seasons.
- **AC-15** (question 9): Given all games, when screen 3 loads, then the year-to-year carry-over of team cover rate reads 0.10 for 2023 to 2024, −0.08 for 2024 to 2025 and −0.01 for 2025 to 2026, and the 2025 to 2026 pair is marked as a small sample.
- **AC-16** (question 9): Given all games, when screen 3 loads, then of the eight teams that covered most often in a season, the number above 50% the next season reads 5 of 8 (2023 to 2024), 3 of 8 (2024 to 2025) and 4 of 8 (2025 to 2026).
- **AC-17** (question 10): Given all games, when screen 4 loads, then the correlation between team cover rate and net EPA per play reads 0.52 over 128 team-seasons.
- **AC-18** (question 11): Given all games, when screen 4 loads, then the correlation between team cover rate and turnover margin per game reads 0.45, and with close-game win rate reads 0.49, over 128 team-seasons.
- **AC-19** (question 12): Given all games, when screen 4 loads, then year-to-year carry-over reads, for 2023 to 2024, 2024 to 2025 and 2025 to 2026: net EPA per play 0.32, 0.35, 0.34; turnover margin per game 0.13, 0.30, −0.16; close-game win rate 0.39, −0.07, 0.07.
- **AC-20** (question 1): Given any screen, when it shows a 2026 figure, then its label reads "2026 (through week 9)".
- **AC-21** (question 1): Given the app opens, when the cover page loads, then it shows the database name `endzone` and the stakeholder brief word for word, with no filters.
- **AC-22** (question 13): Given any game type, when screen 1 loads, then the weeks 1 to 9 favorite cover rate reads 53.9% for 2023 (128 games), 53.7% for 2024 (136), 54.8% for 2025 (135) and 51.5% for 2026 (through week 9) (130).
- **AC-23** (question 13): Given any game type, when screen 1 loads, then every season's weeks 1 to 9 rate lies inside its luck range (±8.4 to ±8.7 points).
- **AC-24** (question 7): Given all games, all seasons and weeks 1 to 9 under Weeks, when screen 3 loads, then the team that covered most often is DET at 67.7% (31 games) and least often NO at 29.4% (34).
- **AC-25** (question 14): Given all games, all seasons and all weeks, when screen 3 loads, then favorites covered 51.1% and underdogs 48.9% (966 games each), and the headline reads that backing underdogs on the moneyline lost $10.37 per $100 bet and backing favorites lost $0.38 (991 bets each).
- **AC-26** (question 14): Given all games, all seasons and all weeks, when screen 3 loads, then CHI covered 65.0% as the favorite (20 games), GB 59.3% as the underdog (27), $100 on PIT's moneyline as the underdog won $34.48 per bet (33 bets), and on TEN's as the favorite lost $68.11 (10 bets).
- **AC-27** (question 15): Given all games, all seasons and all weeks, when screen 3 loads, then the Team picker shows DET, and its chart shows 63 games: 37 covered (green), 24 did not (red) and 2 pushes (gray); its first game, 2023 week 1 at KC, had DET getting 4.0 points.
- **AC-28** (question 14): Given all games, all seasons and all weeks, when screen 3 loads, then the moneyline chart lists teams by overall profit per $100 (favorite and underdog games together), most profitable first, with each team's overall figure at the right end of its row: PIT +$19.62 (62 bets) at the top and NYJ −$41.90 (60) at the bottom.
- **AC-29** (question 14): Given all games, all seasons and all weeks, when screen 3 loads, then the spread chart lists teams by overall cover rate (the AC-11 rate), best first, with each team's rate at the right end of its row: DET 60.7% at the top and TEN 35.1% at the bottom.
- **AC-30** (question 14): Given all games, all seasons and all weeks, when screen 3 loads, then a second row of tiles reads, per $100 bet: moneyline most profitable PIT +$19.62 (62 bets), least NYJ −$41.90 (60); spread at −110 most profitable DET +$15.30 (63), least TEN −$31.90 (59).

## Out of scope

1. **Predicting future games or recommending bets.** The decision is whether
   to launch the report, not which side to take this week.
2. **Totals (over/under), and moneylines beyond Q14.** The brief asks about
   beating the spread; `total_line` stays unused, and the moneyline columns
   are used only for the favorite and underdog comparison (Q14).
3. **Searching for new situations.** Only the four the brief names: home
   field, short rest, division rivalry, indoors vs outdoors. Testing many
   more would surface chance patterns that an expert would rightly dismiss.
4. **Player-level analysis.** The questions are about teams and games.
5. **Weather and playing surface.** `temp` and `wind` are missing for 42% of
   games, and `surface` is often blank (database issue 6).
6. **Line movement.** The database holds one line per game, not its opening
   and closing values.
7. **Typing SQL or uploading data.** Viewers use the filters only.
8. **The report's business case** (price, market size, cost). The dashboard
   answers whether a lasting pattern exists; the budget case is Jaxon's.
