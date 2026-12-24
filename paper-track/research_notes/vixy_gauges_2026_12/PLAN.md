# VVIX and SKEW for the VIXY sleeve (owner 2026-12-24: "Skew and vvix seems interesting")
Written before the first run. Same engine, windows and pass bar as ../vixy_exit_2026_12/PLAN.md.
Gauges: VVIX, SKEW, VVIX/VIX, and VIX minus SPY's 20-day realized vol (VRP). Levels, and percentile in their own trailing 252 sessions (no look-ahead).
Uses: `entry` = skip a whole VIXY spell unless the condition holds on its first day; `daily` = hold VIXY only on days the condition holds.
Each condition is tested in both directions, so half of the arms are the opposite bet and about half should look good by luck.
Pass bar: Sharpe +0.01 or better in 2015-20, 2021-26 and 2011-15; worst drop not 0.3 points deeper; better one day late; neighbouring settings better.
Added on the owner's "Also do vix9d", before its first run: VIX9D/VIX as `entry` and `daily` conditions (same bar), and as the exit in place of VIX > VIX3M
(sell when VIX9D/VIX goes above a level, alone or together with the live exit). VIX9D starts in 2011.
