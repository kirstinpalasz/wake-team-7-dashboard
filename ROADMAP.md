# Roadmap

Phases in critical-path order: each one needs the one before it. Every task
is a GitHub Issue small enough to finish in one fresh session, with its
acceptance criteria and the tests that prove it.

| Phase | Goal | Issues |
|---|---|---|
| 1. Data connection | The app reads the team's database, locally and on Community Cloud | |
| 2. Data layer | Every metric in the spec has a tested function in `dashboard/metrics.py` | |
| 3. Views | Each stakeholder question has a screen section that answers it, built as `design.md` draws it | |
| 4. Filters | The interactions the spec lists work, and the numbers still reconcile | |
| 5. Polish and deploy | The app follows every rule in `design.md`; `mockup.py` is gone; the live app link is in the README | |
| 6. Make it yours | The team makes the dashboard its own, starting from a cover page; every test still passes. | |

## Critical path

<Which Issues block which; filled in from the spec.>

---

## Dashboard review

When the dashboard is finished, a Pitch Lead (or the Pitch Lead side-quest holder) runs the final review. Each fix
becomes a GitHub Issue labeled `phase-1` through `phase-6`, for the phase it
belongs to, and each review adds one line below.

<Filled in by /dashkit:review-dashboard: one line per review, "- YYYY-MM-DD: fixes in #n, #n".>

## Task draft

| # | Phase | Task | AC IDs | Tests | Depends on | Assignee |
|---|---|---|---|---|---|---|
| T1 (#8) | 1 | Connect to `endzone` and deploy a hello-world app | Task criteria: app shows "Connected to endzone" locally; app is live on Community Cloud; link is in the README | Tests: none new; the full suite stays green | — | joeyvaughan |
| T2 (#9) | 2 | Favorite cover rate by season, with luck range | AC-1, AC-3, AC-5, AC-6 | `test_ac1_favorite_cover_rate_reconciles`, `test_ac3_cover_rate_excludes_pushes`, `test_ac5_luck_range_width`, `test_ac6_seasons_inside_luck_range` | T1 | joeyvaughan |
| T3 (#10) | 2 | Weeks 1–9 cover rate and average miss | AC-4, AC-22, AC-23 | `test_ac4_average_miss_reconciles`, `test_ac22_weeks_1_9_rate_reconciles`, `test_ac23_weeks_1_9_inside_luck_range` | T2 | christineliu0221-tech |
| T4 (#11) | 2 | Situation cover rates | AC-7, AC-9, AC-10 | `test_ac7_situation_rates_reconcile`, `test_ac9_no_situation_same_lean`, `test_ac10_furthest_situations_tied` | T2 | joeyvaughan |
| T5 (#12) | 2 | Team cover rates, overall and by season | AC-11, AC-13 | `test_ac11_best_worst_teams_reconcile`, `test_ac13_det_by_season_reconciles` | T1 | christineliu0221-tech |
| T6 (#13) | 2 | Team carry-over and top-eight hold rate | AC-15, AC-16 | `test_ac15_cover_carryover_reconciles`, `test_ac16_top_eight_hold_reconciles` | T5 | joeyvaughan |
| T7 (#14) | 2 | On-field measures and their link to covering | AC-17, AC-18 | `test_ac17_epa_link_reconciles`, `test_ac18_turnover_close_game_links_reconcile` | T5 | christineliu0221-tech |
| T8 (#15) | 2 | Carry-over of the on-field measures | AC-19 | `test_ac19_onfield_carryover_reconciles` | T7 | brycegilmore |
| T9 (#16) | 3 | Cover page | AC-21 | `test_ac21_cover_page_shows_brief` | T1 | cobydarer |
| T10 (#17) | 3 | Screen 1: How accurate is the market? | AC-1, AC-4, AC-6, AC-20, AC-22 | `test_ac1_screen1_shows_cover_rates`, `test_ac4_screen1_shows_average_miss`, `test_ac6_screen1_luck_ranges`, `test_ac20_screen1_2026_label`, `test_ac22_screen1_weeks_1_9` | T2, T3 | brycegilmore |
| T11 (#18) | 3 | Screen 2: Where does the market get it wrong? | AC-7, AC-9, AC-10, AC-20 | `test_ac7_screen2_situation_rates`, `test_ac9_screen2_same_lean_table`, `test_ac10_screen2_names_tie`, `test_ac20_screen2_2026_label` | T4 | cobydarer |
| T12 (#19) | 3 | Screen 3: Which teams beat the market? | AC-11, AC-13, AC-15, AC-16, AC-20 | `test_ac11_screen3_best_worst`, `test_ac13_screen3_det_by_season`, `test_ac15_screen3_carryover`, `test_ac16_screen3_top_eight`, `test_ac20_screen3_2026_label` | T5, T6 | brycegilmore |
| T13 (#20) | 3 | Screen 4: What explains it on the field? | AC-17, AC-18, AC-19 | `test_ac17_screen4_epa_link`, `test_ac18_screen4_turnover_close_links`, `test_ac19_screen4_carryover` | T7, T8 | cobydarer |
| T14 (#21) | 4 | Game type filter on all four screens | AC-2, AC-12 | `test_ac2_regular_season_cover_rates`, `test_ac12_regular_season_top_team` | T10, T11, T12, T13 | christineliu0221-tech |
| T15 (#22) | 4 | Seasons filter on screens 2 and 3 | AC-8, AC-14 | `test_ac8_2023_home_rate`, `test_ac14_season_table_keeps_all_seasons` | T11, T12 | kirstinpalasz |
| T16 (#23) | 5 | Style polish: every `design.md` rule holds | Task criteria: each style rule in `design.md` holds on every screen | Tests: none new; the full suite stays green | T14, T15 | kirstinpalasz |
| T17 (#24) | 5 | Delete `mockup.py`, final deploy, live link in README | Task criteria: `mockup.py` is deleted; the README's live link opens the app | Tests: none new; the full suite stays green | T16 | kirstinpalasz |
| T18 (#25) | 5 | Final checks | Task criteria: all 23 acceptance criteria match on the live app; both filters work on every screen; the README link opens the app; the full suite passes on `main` | Tests: none new; the full suite stays green | T17 | kirstinpalasz |
| T19 (#26) | 6 | Make it yours | Task criteria: `## Make it yours` in `design.md` on `main` says what the team made its own; the app opens on a cover page with the database's name and the stakeholder brief, word for word; the full suite passes | Any new number on screen gets a reconciliation test; the full suite stays green | T16, T17, T18 | cobydarer |
