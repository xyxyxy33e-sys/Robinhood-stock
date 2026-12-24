# VVIX, SKEW, VIX9D and "cheap VIX" for the VIXY sleeve (2026-12-24, owner request) - research only, nothing adopted
`PLAN.md` holds the arms and pass bar for the gauge filters. Live, real 2015-26: 53.7% CAGR / Sharpe 2.152 / max DD -16.7%.
- **VVIX, SKEW, VVIX/VIX, VIX minus SPY 20d realized vol as entry or daily filters** (`gauges.py`): 96 arms, 0 pass; 4 beat live on 2015-26 Sharpe, by 0.02 or less.
- **VIX9D/VIX** (`vix9d.py`): 28 filter arms and 10 exit arms, 0 pass.
- **Bigger sleeve when VIX <= SPY 20d realized vol** (`more.py`; idea prompted by that day's reading, so not a clean test): x2 56.7/2.202/-16.5, x1.5 55.3/2.182/-16.6. Holding the same average size all the time gets much of it (x2's equivalent: 56.0/2.176). 2011-15 slightly negative. Smaller sleeves are worse: x0.7 51.6/2.114/-17.9.
- **Is that broad?** (`more_check.py`, x1.5): against the same average size, only 2 of 8 vol windows are better (SPY 20d +0.016, SPY 30d +0.009), the other 6 are slightly worse. Helped in 19 of 32 spells; without the best 3 spells the edge is -0.001. Two of the four best spells are Nov and Dec 2026. Bootstrap 5-95%: -0.011 to +0.042.
- **VVIX vs SKEW** (`corr.py`, 2006-26): level correlation +0.32 (+0.50 with VIX held constant), but -0.25 to +0.18 inside each era; daily changes -0.10. VVIX moves with VIX (+0.72 daily). High SKEW with low VVIX: VIX rose 30%+ at some close within 21 sessions 43% of the time vs 39% for all days with VIX <= 18.5 (overlapping windows, so few independent cases).

Verdict: keep the live rules and size.
