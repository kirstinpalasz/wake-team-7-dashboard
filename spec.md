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

## Data sources

## Screens and interactions

## Acceptance criteria

## Out of scope
