# Roadmap

Phases in critical-path order: each one needs the one before it. Every task
is a GitHub Issue small enough to finish in one fresh session, with its
acceptance criteria and the tests that prove it.

| Phase | Goal | Issues |
|---|---|---|
| 1. Data connection | The app reads the team's database, locally and on Community Cloud | #8 |
| 2. Data layer | Every metric in the spec has a tested function in `dashboard/metrics.py` | #9, #10, #11, #12, #13, #14, #15 |
| 3. Views | Each stakeholder question has a screen section that answers it, built as `design.md` draws it | #16, #17, #18, #19, #20 |
| 4. Filters | The interactions the spec lists work, and the numbers still reconcile | #21, #22 |
| 5. Polish and deploy | The app follows every rule in `design.md`; `mockup.py` is gone; the live app link is in the README | #23, #24, #25 |
| 6. Make it yours | The team makes the dashboard its own, starting from a cover page; every test still passes. | #26 |

## Critical path

Longest chain (any delay here delays the finish):
#8 → #12 → #14 → #15 → #20 → #21 → #23 → #24 → #25 → #26.

Which Issues block which:

- #8 (connection) blocks #9, #12 and #16.
- #9 (favorite cover rate) blocks #10 and #11; #10 and #9 block #17 (screen 1).
- #11 (situations) blocks #18 (screen 2).
- #12 (team cover rates) blocks #13 and #14; #12 and #13 block #19 (screen 3).
- #14 (on-field measures) blocks #15; #14 and #15 block #20 (screen 4).
- #16 (cover page) needs only #8 and can be built any time after it.
- #17, #18, #19 and #20 block #21 (game type filter); #18 and #19 block #22 (seasons filter).
- #21 and #22 block #23 (polish), which blocks #24 (final deploy), which blocks #25 (final checks).
- #23, #24 and #25 block #26 (Make it yours).

---

## Dashboard review

When the dashboard is finished, a Pitch Lead (or the Pitch Lead side-quest holder) runs the final review. Each fix
becomes a GitHub Issue labeled `phase-1` through `phase-6`, for the phase it
belongs to, and each review adds one line below.

<Filled in by /dashkit:review-dashboard: one line per review, "- YYYY-MM-DD: fixes in #n, #n".>
