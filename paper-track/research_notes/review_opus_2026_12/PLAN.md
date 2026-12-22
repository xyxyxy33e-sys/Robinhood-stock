# Plan (written after the ablation, before any improvement test was run)

Baseline: corrected live design (`lib.py`, "fix"), cut at 2026-12-18. The ablation (20 arms) has been seen, so arms 1-3 are not blind.

**Pass bar, additions/changes:** Sharpe higher in all three windows (real 15-26, proxy 10-26, proxy 01-10); max DD not deeper
(0.1 pp tolerance) in any; the Sharpe gain keeps its sign in all three with one session of delay and, separately, at 10 bp.
**Pass bar, removals:** Sharpe loss <= 0.02 and max DD <= 1 pp deeper in all three, at lag 0, at lag 1 and at 10 bp.
Note proxy 10-26 contains the real window, so there are about two independent windows, not three.

| # | arm | type | variants |
|---|---|---|---|
| 1 | drop the VIX-panic QQQ leg | removal | 1 |
| 2 | drop the 10-day half of the vol estimator (30-day only) | removal | 1 |
| 3 | drop the VIXY fade + deep-E hold-through-F + B special row (100% core), together | removal | 1 |
| 4 | breadth gate as an ensemble: 40/60/80-session windows x 0.15/0.20/0.25 lines; share of 9 votes to cash, SQQQ 25% x share | change | 1 |
| 5 | gap-only gate days hold 100% core (vol-targeted) instead of cash | change | 1 |
| 6 | drift band 10% / 15% (beyond the 2-7% already tested) | change | 2 |

After-tax: lot simulator, highest-cost lots, wash sales ignored (repo measured 0.2 pp), NYC top bracket 55.6% short / 38.6% long,
VIXY 60/40, paid 15 April. Arms: live, 1, 2, 3, 1+2+3, 6, no fast overlay, no trim, 30% permanent SPY floor, A/B/C/D-in/E/F-out 40/60, bare
200-day designs, SPY and QQQ held. Win = higher after-tax CAGR than live at equal or shallower after-tax max DD, in both non-overlapping windows.
