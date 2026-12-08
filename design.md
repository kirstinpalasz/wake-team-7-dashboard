# Design

How the dashboard looks: each screen as drawn, and the style rules every
chart follows. `/dashkit:design` draws the screens from `spec.md` and builds
`mockup.py`; `/dashkit:review-dashboard` checks the finished app against this
file. The rules live in code in `dashboard/charts.py` and
`.streamlit/config.toml`; change a rule here and there together. Once the
dashboard is finished, the team makes the look its own in Make it yours
(`/dashkit:make-it-yours`).

---

## Screens

### Charts and headline numbers

| Screen | Question | Chart | Why |
|---|---|---|---|
| 1 | Q1 and Q3: favorite cover rate by season, with the chance range | A hollow gray dot per season over a light green chance band, with a dashed "Coin flip" line at 50% | Shows at a glance whether any season is beyond chance |
| 1 | Q13: favorite cover rate, weeks 1 to 9 | One sentence in the "How we weighted 2026*" note | Compares 2026 like with like without a second chart |
| 1 | Q2: average miss in points | Line, scale from zero | Change over time, without making a 0.49-point change look steep |
| 2 | Q4 and Q6: the situations furthest from 50% | Dot and luck range, the three of six situations furthest from 50%, furthest at the top | Shows the strongest-looking patterns are still within luck |
| 2 | Q5: same lean in each full season? | Table, with a "same side all three seasons?" column | Exact values |
| 3 | Q7: five best and five worst teams | Two ranked bar charts, game counts in the labels | Ranking by size |
| 3 | Q8: every team in every season | Table, each season cell shaded on a red-to-green scale by its cover rate: red at 0%, white at 50%, green at 100% (light tints, dark text) | 32 teams to look up; the shading shows good and bad seasons at a glance |
| 3 | Q9: does it last? | Table, one row per pair of seasons | Three rows of exact values |
| 3 | Q14: each team as favorite and as underdog | Two dot charts side by side (spread cover rate vs 50%; moneyline profit per $100 vs $0), one row per team, favorite dot in the accent, underdog dot gray, joined by a thin line, legend on top. Spread rows by overall cover rate, best first, with that rate at the right end of each row; moneyline rows by overall profit per $100, most profitable first, with that overall figure at the right end of each row (green when positive, red when negative) | Compares two roles for 32 teams; the moneyline order answers "who made money" at a glance |
| 3 | Q15: one team, game by game | Team picker, then a line of the team's spread in date order with a dot per game: accent green covered, red did not cover, gray push; dashed line at 0 | Change over time, with each game's outcome on the line |
| 4 | Q10 and Q11: cover rate against net EPA per play, turnover margin or close-game win rate | One scatter plot, one dot per team-season, with a choice of measure, a trend line and a team highlight | Compares the three measures on the same footing without three similar charts |
| 4 | Q12: which carries over more? | Three lines over three pairs of seasons, with a line at 0.20; table in an expander | Shows which measure holds steady; exact values stay available |

| Screen | Headline number tiles (comparison) |
|---|---|
| 1. Market Efficiency | All-season favorite cover rate (vs 50%, in pts); 2026* rate (vs the 2023–2025 rate weighted by games, in pts); 2026* average miss (vs 2025, in pts); seasons outside their chance range (of 4, green when 0). Short labels; the longer description is each tile's tooltip |
| 2. Where does the market get it wrong? | Home team cover rate (vs 50%); furthest situation's rate (vs 50%); situations outside their luck range (of 6); situations leaning the same way in all three full seasons (of 6) |
| 3. Which teams beat the market? | Three white cards in screen 4's style, side by side: "Does covering last?" (latest carry-over and top-eight teams staying above 50%, each "vs prior pair"); "Moneyline" (most and least profitable team per $100 bet, green and red chips); "Spread at −110" (the same for the spread). The best and worst cover rates are in the headline over the best/worst bars
| 4. What explains it on the field? | Correlation with cover rate for net EPA per play, turnover margin and close-game win rate, each with its carry-over |

The cover page has four evidence cards, one per screen, and one illustrative
chart (Make the Call) that uses no game data.

### Drawings

Numbers are illustrative, at the default filters. Headlines are computed from
the data, so their wording changes with the filters.

#### Cover

```
[HERO: dark field, faint yard lines, lime bottom edge]
BEAT THE LINE
Is there a consistent, repeatable betting market inefficiency that would
justify launching a paid weekly report?
Endzone Football - Database: endzone - View Stakeholder Brief (jumps to the brief)

[RULING: turf green panel, lime left edge]
AFTER FURTHER REVIEW, THE FINAL RULING
Don't launch: we found no betting pattern we can tell apart from luck.
What it means for the launch      | What this does not prove (3.2 to 5.6 points)

Review the Play
[Replay angle 1: Market Efficiencies ] [Replay angle 2: Opportunities for Bettors]
[0 of 4 seasons outside luck, button ] [0 of 6 situations outside luck, button   ]
[Replay angle 3: Team-Level Breakdown] [Replay angle 4: In-Game Insights         ]
[Latest carry-over -0.01, button     ] [Efficiency link 0.52, button             ]

Make the Call (illustrative; uses no game data)
[Cover rate slider: 55%]   [dot over its luck range, 50% line, fixed scale]
[Games slider: 130     ]   [Within / Outside the luck range, in words     ]

The Original Playbook
[Stakeholder brief, word for word, in an email-style box, never collapsed]

No filters: the two sliders move a made-up example, not the data
```

#### 1. Market Efficiency

```
SIDEBAR: none (collapsed); Game type sits on the page under the tiles

QUESTION 1 · How well does the betting market predict games?        (eyebrow)
TAKEAWAY: No season's favorite cover rate is further from 50% than chance explains.
[So what: Favorites cover about half the time every season. The market isn't
 systematically wrong about favorites, so there's no edge here to sell.]   (light green card, dark green left edge)

[Favorites cover       ] [Favorites cover (2026*)  ] [Avg miss, 2026* (pts)] [Seasons outside     ]
[(all seasons) 51.1%   ] [51.5%                    ] [9.49                 ] [chance range 0 of 4 ]  (green)
[+1.1 pts vs 50%       ] [+0.5 pts vs 2023–25 avg  ] [-0.18 pts vs 2025    ]
Game type: (o) All games  ( ) Regular season only
   --- everything above is visible without scrolling at 1280x720 ---

A. Every season lands inside the chance range.
   (Q1, Q3 - a dot per season over the chance band, "Coin flip" at 50%)
How we weighted 2026*: 2026* has 130 of 966 games, so it counts for about 13% of
   the overall cover rate, weighted by games. Its wider chance band shows it is
   less certain than a full season. Compared like for like over weeks 1–9, ... (Q13)
B. Lines miss by about 10 points a game, but not in any consistent direction.
   (Q2 - line from zero, half height, every point labeled)

*2026 = weeks 1–9 only, all regular season.                        (footnote)
Next: Where does the market get it wrong? →                          (page link)
```

On this page only (Make it yours, #49): 2026 reads "2026*" with the footnote
in place of "2026 (through week 9)", and "chance" replaces "luck".

#### 2. Where does the market get it wrong?

```
SIDEBAR: Game type (All games), Seasons (all)

TAKEAWAY: No game situation shows a pattern beyond chance.

[Home team 49.7%] [Furthest: 47.2% ] [Outside luck range] [Same lean all 3 seasons]
[vs 50%: -0.3   ] [vs 50%: -2.8    ] [0 of 6            ] [0 of 6                 ]

A. Furthest from 50%: non-division underdogs and indoor home      (Q4, Q6 - dot and luck range)
   teams, tied at 47.2%, both within luck
   Chart: only the three of six furthest from 50%
   Note: picking the most extreme of six rates is a lenient test
B. No situation leans the same way in all three full seasons      (Q5 - table, all six)
   Caption adds, when true: Even the three furthest from 50% switch sides from season to season.
```

#### 3. Which teams beat the market?

```
SIDEBAR: Game type (All games), Seasons (all), Weeks (1 to 22)

TAKEAWAY: Beating the line one season has said almost nothing about the next.

[Best: DET 60.7%] [Worst: TEN 35.1%] [Carry-over 2025-26: -0.01] [Top 8 still >50%: 4 of 8]
[vs 50%: +10.7  ] [vs 50%: -14.9   ] [vs 2024-25: +0.07       ] [vs 2024-25: +1         ]

A. DET covered most (60.7%), TEN least (35.1%)         (Q7 - two ranked bars, side by side)
D. On the moneyline, backing underdogs lost $10.37 per  (Q14 - two dot charts side by side:
   $100 bet; backing favorites lost $0.38                  spread vs 50%, moneyline vs $0)
E. [Team: DET v]                                        (Q15 - picker, then the line below)
   DET covered 37 of 61 games (60.7%), favored in 51 of 63
   (spread by game, green = covered, red = did not, gray = push)
B. Carry-over stayed near zero: 0.10, -0.08, -0.01     (Q9 - table, 2025-26 "small sample")
C. Team by team: DET fell from 70.0% in 2023 (20 games) (Q8 - table, all four seasons)
   to 42.9% in 2026 (through week 9) (7 games)
```

#### 4. What explains it on the field?

```
SIDEBAR: Game type (All games)

QUESTION 4 · What explains it on the field?                          (eyebrow)
What separates teams that beat the line?
[The short answer: efficient play, turnovers and close wins all go with covering,
 but only per-play efficiency carried over in every season pair.]    (light green card)

[Per-play efficiency 0.52 ] [Turnover margin 0.45     ] [Close-game win rate 0.49 ]
[bar from 0 to 1          ] [bar from 0 to 1          ] [bar from 0 to 1          ]
[carried over every pair  ] [carried over 1 of 3 pairs] [carried over 1 of 3 pairs]
 (green edge and number)     (gray)                      (gray)

A. Teams with better per-play efficiency covered more often (0.52)   (Q10, Q11 - one scatter)
   Measure (o) Efficiency ( ) Turnovers ( ) Close games | Highlight a team | Trend line on/off
   Dashed line at 50%; the headline, statistic and definition follow the measure
B. Only efficiency carried over every time: 0.32, 0.35, 0.34         (Q12 - three lines)
   Dashed line at 0.20; last pair marked as a small sample; exact values in an expander

[WHAT IT MEANS FOR THE LAUNCH                                        (dark panel, green edge)
 Efficiency is a lead to research, not an edge to sell.
 What we found | What it does not show (same-season links, prediction not tested)]
```

On this page only (Make it yours, #55): the screen opens with its question and
a short answer, and each measure keeps one color on every chart: turf green for
efficiency, gray for turnovers, muted tan (#8F7045) for close games, with its
own dash and marker.

---

## Make it yours

We wanted Jaxon's leadership group to see the answer within 10 seconds and
trust it. So the cover now leads with our ruling, "Don't launch", styled as a
referee's review, in turf green with a lime edge. Four replay angles give the
evidence and open the screens behind it, and Make the Call lets a reader see
how easily luck can look like an edge. To earn trust with people who know
betting, it also says plainly what we did not prove. If any test ever shows
something beyond luck, the headline changes to "Not settled".

---

## Style rules

These are the house style. Until Make it yours, change a rule only for a
reason the stakeholder gives; in Make it yours the look is the team's to
change, with this file updated in the same commit.

### Page

- Each of the four screens opens the same way: its question above
  (`charts.eyebrow`, "QUESTION n · ..."), one sentence stating the main
  takeaway, and a green "So what" box saying what it means for the decision
  (`charts.takeaway_card`). Then a row of three or four headline numbers
  (`charts.kpi_row`), each shown against a comparison: last year, a target,
  or the average.
- Then one section per framed question, in the order the stakeholder's
  decision needs them.
- Filters sit in the sidebar and apply to the whole screen. Their defaults
  are the ones `spec.md` sets: all games and all seasons.
- The cover page, where the app opens, is the exception to the rules above:
  it has no filters. In order, it shows the hero with the database's name, the
  ruling and what it does not prove, four evidence cards that open the four
  screens, the illustrative luck-range tool, and the stakeholder brief, word
  for word (`dashboard/home.py`).

### Choosing a chart

| The question compares | Chart | Helper |
|---|---|---|
| Items ranked by size | Horizontal bars, largest at the top | `charts.ranked_bar` |
| Change over time | A line | `charts.trend_line` |
| Shares of a whole (up to five parts) | Horizontal bars of percentages, not a pie | `charts.ranked_bar(kind="percent")` |
| Exact values someone will look up | A table | `st.dataframe` |
| A rate against what chance alone would produce | A dot per item over its shaded luck range, with a 50% line | `charts.dot_range` |
| Two measures against each other | A scatter plot, the correlation stated in the headline | `charts.scatter` |
| A few correlations over the same steps | One line each, every point labeled, with a reference line | `charts.compare_lines` |

Anything else (a distribution, two measures against each other): agree on
the chart with the team before building it, and add a row here.

### Words

- Every section's headline states its takeaway with the number, computed
  from the data: "The South earns 35% of sales", not "Sales by region"
  (`charts.headline`).
- Under the headline, one caption: the metric, its period, and its filters,
  as `spec.md` defines them.
- Labels in plain words, never column names: "Revenue", not
  `total_revenue`. Sentence case.

### Numbers

- Money in whole dollars ($1,234), with cents under $10 ($5.65); counts
  with separators (1,234); percentages to one decimal (12.3%); points and
  correlations to two (9.49, -0.08).
- Bars start at zero.

### Color

- The palette is Endzone Football's brand: Night (#0F1A14) for text, Chalk
  (#F4F6F1) for the page and chart backgrounds, Oswald for headings and Inter
  for everything else. The Endzone logo sits in the top-left corner.
- One accent color, Endzone turf green (#1F7A4D), for what the headline is about; neutral gray for
  everything else; red only for a loss or a miss.
- A category keeps the same color on every chart.
- Color never carries a meaning alone: the headline or a label says it too.
- Signal lime (#C8F031) appears only as the edge of the cover's hero and ruling panels, never behind or as text.
- Nothing decorative on charts: no 3-D, no background images, gridlines only where
  reading a value needs them.

### When there is nothing to show

- A filter that leaves no rows shows a short note (`charts.nothing_to_show`)
  in place of an error or an empty chart.
