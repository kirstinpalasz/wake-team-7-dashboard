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
| 1 | Q1 and Q3: favorite cover rate by season, with its luck range | Dot and luck range, one row per season, with a 50% line | Shows at a glance whether any season is beyond chance |
| 1 | Q13: favorite cover rate, weeks 1 to 9 | Dot and luck range | Compares 2026 like with like |
| 1 | Q2: average miss in points | Line, scale from zero | Change over time, without making a 0.49-point change look steep |
| 2 | Q4 and Q6: situation cover rates and the furthest from 50% | Dot and luck range, six rows, furthest from 50% at the top | One picture answers both |
| 2 | Q5: same lean in each full season? | Table, with a "same side all three seasons?" column | Exact values |
| 3 | Q7: five best and five worst teams | Two ranked bar charts, game counts in the labels | Ranking by size |
| 3 | Q8: every team in every season | Table | 32 teams to look up |
| 3 | Q9: does it last? | Table, one row per pair of seasons | Three rows of exact values |
| 3 | Q14: each team as favorite and as underdog | Two dot charts side by side (spread cover rate vs 50%; moneyline profit per $100 vs $0), one row per team, favorite dot in the accent, underdog dot gray, joined by a thin line, legend on top. Spread rows by overall cover rate, best first, with that rate at the right end of each row; moneyline rows by overall profit per $100, most profitable first, with that overall figure at the right end of each row (green when positive, red when negative) | Compares two roles for 32 teams; the moneyline order answers "who made money" at a glance |
| 3 | Q15: one team, game by game | Team picker, then a line of the team's spread in date order with a dot per game: accent green covered, red did not cover, gray push; dashed line at 0 | Change over time, with each game's outcome on the line |
| 4 | Q10: cover rate against net EPA per play | Scatter plot, one dot per team-season | Two measures against each other |
| 4 | Q11: cover rate against turnover margin and close-game win rate | Two scatter plots side by side | Directly comparable with Q10 |
| 4 | Q12: which carries over more? | Table, three measures by three pairs of seasons, small sample marked | Exact values |

| Screen | Headline number tiles (comparison) |
|---|---|
| 1. How accurate is the market? | All-season favorite cover rate (vs 50%); 2026 rate (vs 2025 weeks 1 to 9); 2026 average miss (vs 2025); seasons outside their luck range (of 4) |
| 2. Where does the market get it wrong? | Home team cover rate (vs 50%); furthest situation's rate (vs 50%); situations outside their luck range (of 6); situations leaning the same way in all three full seasons (of 6) |
| 3. Which teams beat the market? | Best team's cover rate (vs 50%); worst team's cover rate (vs 50%); latest carry-over (vs the pair before); top-eight teams staying above 50% (vs the pair before). Second row, profit per $100 bet with the bet count below: moneyline most and least profitable team; spread (at −110) most and least profitable team; the "most" tiles' notes in green, the "least" tiles' in red (the words say which, too); a caption states the −110 price |
| 4. What explains it on the field? | Correlation with cover rate for net EPA per play; for turnover margin (vs net EPA); for close-game win rate (vs net EPA) |

The cover page has no charts; its three tiles are the tests behind the verdict.

### Drawings

Numbers are illustrative, at the default filters. Headlines are computed from
the data, so their wording changes with the filters.

#### Cover

```
Beat the Line
Database: endzone

[| AFTER FURTHER REVIEW - THE RULING ON "BEAT THE LINE"]   (green banner, yellow edge)

Don't launch: we found no betting pattern we can tell apart from luck.

What this does not prove: a small edge could still be hiding. Over all seasons,
a situation's cover rate has to sit 3.2 to 5.6 points from 50% before we can
tell it from luck.

[Replay angle 1         ] [Replay angle 2         ] [Replay angle 3              ]
[Seasons where favorites] [Game situations that   ] [Season pairs where winning  ]
[beat luck: 0 of 4      ] [beat luck: 0 of 6      ] [teams repeated: 0 of 3      ]

------------------------------------------------------------------------------
The question we were asked
[Stakeholder brief, word for word]

No filters or charts
```

#### 1. How accurate is the market?

```
SIDEBAR: Game type (All games)

TAKEAWAY: No season's favorite cover rate is further from 50% than luck explains.

[Favorite cover rate,    ] [Favorite cover rate,        ] [2026 avg miss 9.49] [Outside luck range]
[all seasons 51.1%       ] [2026 (through week 9) 51.5% ] [vs 2025: -0.18    ] [0 of 4            ]
[vs 50%: +1.1 (966 games)] [vs 2025 wks 1-9: -3.3       ]

A. Favorites covered 48.6% to 52.7% by season, all within luck    (Q1, Q3 - dot and luck range)
B. Over weeks 1-9, 2026 is lowest at 51.5%, still within luck     (Q13 - dot and luck range)
C. The market's average miss edged down from 9.98 to 9.49 points  (Q2 - line from zero)
```

#### 2. Where does the market get it wrong?

```
SIDEBAR: Game type (All games), Seasons (all)

TAKEAWAY: No game situation shows a pattern beyond chance.

[Home team 49.7%] [Furthest: 47.2% ] [Outside luck range] [Same lean all 3 seasons]
[vs 50%: -0.3   ] [vs 50%: -2.8    ] [0 of 6            ] [0 of 6                 ]

A. Furthest from 50%: non-division underdogs and indoor home      (Q4, Q6 - dot and luck range)
   teams, tied at 47.2%, both within luck
   Note: picking the most extreme of six rates is a lenient test
B. No situation leans the same way in all three full seasons      (Q5 - table)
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

TAKEAWAY: Covering goes with better play and with luck, but per-play efficiency
carries over most steadily.

[Efficiency link 0.52] [Turnover link 0.45  ] [Close-game link 0.49]
[128 team-seasons    ] [vs efficiency: -0.07] [vs efficiency: -0.03]

A. Teams with better per-play efficiency covered more often (0.52)  (Q10 - scatter)
   Caption explains the scale: 0 = no link, 1 = perfect link
B. Turnovers (0.45) and close wins (0.49) track covering too        (Q11 - two scatters)
C. Only efficiency carried over every time: 0.32, 0.35, 0.34        (Q12 - table)
```

---

## Make it yours

We wanted Jaxon's leadership group to see the answer within 10 seconds and
trust it. So the cover now leads with our ruling, "Don't launch", styled as a
referee's review: the three tests behind it are the replay angles, in turf
green with a penalty-flag yellow edge. To earn trust with people who know
betting, it also says plainly what we did not prove. If any test ever shows
something beyond luck, the headline changes to "Not settled".

---

## Style rules

These are the house style. Until Make it yours, change a rule only for a
reason the stakeholder gives; in Make it yours the look is the team's to
change, with this file updated in the same commit.

### Page

- Each screen opens with one sentence stating the main takeaway, then a row
  of three or four headline numbers (`charts.kpi_row`), each shown against a
  comparison: last year, a target, or the average.
- Then one section per framed question, in the order the stakeholder's
  decision needs them.
- Filters sit in the sidebar and apply to the whole screen. Their defaults
  are the ones `spec.md` sets: all games and all seasons.
- The cover page, where the app opens, is the exception to the rules above:
  it has no filters or charts. It shows the database's name, the review
  banner, the verdict, what the verdict does not prove, the three tests behind
  it, and the stakeholder brief, word for word (`dashboard/verdict.py`).

### Choosing a chart

| The question compares | Chart | Helper |
|---|---|---|
| Items ranked by size | Horizontal bars, largest at the top | `charts.ranked_bar` |
| Change over time | A line | `charts.trend_line` |
| Shares of a whole (up to five parts) | Horizontal bars of percentages, not a pie | `charts.ranked_bar(kind="percent")` |
| Exact values someone will look up | A table | `st.dataframe` |
| A rate against what chance alone would produce | A dot per item over its shaded luck range, with a 50% line | `charts.dot_range` |
| Two measures against each other | A scatter plot, the correlation stated in the headline | `charts.scatter` |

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
- Signal lime (#C8F031) appears only as the edge of the cover's banner, never behind or as text.
- Nothing decorative on charts: no 3-D, no background images, gridlines only where
  reading a value needs them.

### When there is nothing to show

- A filter that leaves no rows shows a short note (`charts.nothing_to_show`)
  in place of an error or an empty chart.
