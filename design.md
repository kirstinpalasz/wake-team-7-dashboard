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
| 1 | Q2: average miss in points | Line | Change over time |
| 2 | Q4 and Q6: situation cover rates and the furthest from 50% | Dot and luck range, six rows, furthest from 50% at the top | One picture answers both |
| 2 | Q5: same lean in each full season? | Table, with a "same side all three seasons?" column | Exact values |
| 3 | Q7: five best and five worst teams | Two ranked bar charts, game counts in the labels | Ranking by size |
| 3 | Q8: every team in every season | Table | 32 teams to look up |
| 3 | Q9: does it last? | Table, one row per pair of seasons | Three rows of exact values |
| 4 | Q10: cover rate against net EPA per play | Scatter plot, one dot per team-season | Two measures against each other |
| 4 | Q11: cover rate against turnover margin and close-game win rate | Two scatter plots side by side | Directly comparable with Q10 |
| 4 | Q12: which carries over more? | Table, three measures by three pairs of seasons, small sample marked | Exact values |

| Screen | Headline number tiles (comparison) |
|---|---|
| 1. How accurate is the market? | All-season favorite cover rate (vs 50%); 2026 rate (vs 2025 weeks 1 to 9); 2026 average miss (vs 2025); seasons outside their luck range (of 4) |
| 2. Where does the market get it wrong? | Home team cover rate (vs 50%); furthest situation's rate (vs 50%); situations outside their luck range (of 6); situations leaning the same way in all three full seasons (of 6) |
| 3. Which teams beat the market? | Best team's cover rate (vs 50%); worst team's cover rate (vs 50%); latest carry-over (vs the pair before); top-eight teams staying above 50% (vs the pair before) |
| 4. What explains it on the field? | Correlation with cover rate for net EPA per play; for turnover margin (vs net EPA); for close-game win rate (vs net EPA) |

The cover page has no charts or tiles.

---

## Make it yours

<What your team made its own, and why, in a few sentences, in your own words. Written at the end of /dashkit:make-it-yours.>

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
  it shows the database's name and the stakeholder brief, word for word, and
  needs no takeaway, headline numbers, or filters. How it looks is the
  team's, from Make it yours.

### Choosing a chart

| The question compares | Chart | Helper |
|---|---|---|
| Items ranked by size | Horizontal bars, largest at the top | `charts.ranked_bar` |
| Change over time | A line | `charts.trend_line` |
| Shares of a whole (up to five parts) | Horizontal bars of percentages, not a pie | `charts.ranked_bar(kind="percent")` |
| Exact values someone will look up | A table | `st.dataframe` |
| A rate against what chance alone would produce | A dot per item over its shaded luck range, with a 50% line | Added with the mockup |
| Two measures against each other | A scatter plot, the correlation stated in the headline | Added with the mockup |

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
  with separators (1,234); percentages to one decimal (12.3%).
- Bars start at zero.

### Color

- One accent color for what the headline is about; neutral gray for
  everything else; red only for a loss or a miss.
- A category keeps the same color on every chart.
- Color never carries a meaning alone: the headline or a label says it too.
- Nothing decorative: no 3-D, no background images, gridlines only where
  reading a value needs them.

### When there is nothing to show

- A filter that leaves no rows shows a short note (`charts.nothing_to_show`)
  in place of an error or an empty chart.
