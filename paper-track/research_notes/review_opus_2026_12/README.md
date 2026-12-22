# Independent review of the live design (2026-12-22)

Research only; no live code, data or document was changed. Numbers are CAGR % / Sharpe / max DD %, data cut 2026-12-18, 2 bp a side.
Run order: `baseline.py`, `ablation.py`, `tests.py`, `tax.py`, `overfit.py`, `gap_half.py` (a `.log` beside each); `lib.py` is the shared engine.
`PLAN.md` holds the pass bars, written after the ablation and before the improvement tests.

**Verdict: no return improvement passed. One operational gap needs a guard, and the backtest labels need correcting.**

## 1. Baseline
| | real 2015-26 | proxy 2010-26 | proxy 2001-10 |
|---|---|---|---|
| last recorded (entry < 18) | 53.0 / 2.137 / -16.7 | 47.0 / 1.818 / -20.1 | 18.1 / 0.945 / -22.1 |
| same method, entry <= 18.5, SPY and SQQQ prices completed | 53.7 / 2.152 / -16.7 | 47.4 / 1.827 / -19.9 | 18.1 / 0.945 / -22.1 |
| + VIXY from 2011 on the proxy | 53.7 / 2.152 / -16.7 | 47.3 / 1.822 / -19.9 | 18.1 / 0.945 / -22.1 |
| **+ SPY core on the proxy (used below)** | **53.7 / 2.152 / -16.7** | **46.1 / 1.862 / -16.9** | **16.2 / 0.919 / -22.9** |
| one session late | 44.2 / 1.850 / -18.4 | 39.1 / 1.642 / -21.2 | 14.4 / 0.828 / -27.3 |
| 10 bp a side | 50.0 / 2.039 / -17.5 | 42.7 / 1.755 / -17.6 | 13.9 / 0.809 / -23.7 |

Proxy 2010-26 contains the real window. Its independent part, 2010-15, is 31.9 / 1.344 / -16.1.

## 2. Errors found
**Live**
1. **No split guard on the signal.** `live_run.py:759-772` checks held legs in `record` only. `cmd_signal` accepts any QQQ or QQEW price.
   Replayed in memory: a 2:1 QQEW split on 2026-11-13 (a D day) moves breadth pct from 0.26 to 0.00 and turns the SQQQ trigger on (25% short).
   A 2:1 QQQ split today reads F with the 200-day gap at -51%, so the run would sell the core.

**Evidence**
2. **"Untouched 2001-10" is not untouched.** The B row, fast overlay, trim, ladder and zone buffer were judged on proxies or holdouts containing
   it (STRATEGY.md:167, 177, 659, 782, 1418). The breadth-only SQQQ rule was chosen after the whole gate failed there (`sqqq_def_2026_12/README.md`, "Deeper").
   43 of its 77 SQQQ days fall before QQEW-based breadth exists and use a survivors-only basket; they supply 7.5 of the 9.1 pp SQQQ gain.
   STRATEGY.md:4075-4085 already calls that basket "illustrative only".
3. **The proxy holds QQQ as the core; live holds SPY.** `monte_carlo.py` `load_panel` sets `core=u`. Effect: table above.
4. **VIXY is missing from the "proxy 2010-26" figures before 2015-09.** `deeper.py` builds with `vixy_source='old'`, whose file starts
   2015-09-01. Effect is small (-0.005 Sharpe).
5. **Prices that stop without an error.** `sqqq_yahoo_full.csv` ends 2026-11-20 and `run.py:sq_rets` then books 0% (no SQQQ day since, so no
   effect yet). `combined.py` reads SPY from a scratch file ending 2026-12-16 and allows 3 missing sessions as 0% while SPY was held
   (2026 return 0.9 pp low); it will raise at the next session.
6. **The dashboard's yearly bars model SPMO and no SQQQ**: 52.3 / 2.119 / -16.8 on the same cut.

**Documents (code is right)**
7. STRATEGY.md:528 defines state D as above the 50-day with the 50-day under the 200-day; `state.py` `compute_states` is the reverse on both.
   STRATEGY.md:858 says the sleeve's stress test uses `realized_vol_live`; it is pinned to the plain 30-day. STRATEGY.md:860 says VIXM at 75%;
   live is VIXY at 35%. The header (lines 3-4) still says SPMO and XLU.

**Checked, no problem found:** signals at close t earn t+1; my lot simulator matches the engine to 1e-15 (real) and 2e-6 a day (2001-10);
live targets match the backtest on state and legs from 17 Nov except where the VIXY and deep-E entry levels have since moved; 151 same-session fills cost -1.2 bp against the 2 bp model;
the real panel omits TQQQ/QLD dividends, which understates it. The model NAV (`live_run.py:807`) also omits dividends, so live will look slightly better than its yardstick.

## 3. Ablation
Sharpe change when the rule is removed (negative = the rule helps), with max DD after removal. `*` = 90% bootstrap interval excludes zero.
| removed | real 15-26 | proxy 10-26 | proxy 01-10 | 2010-15 only |
|---|---|---|---|---|
| extension trim v2 | -0.602* (-22.6) | -0.406* (-22.5) | -0.205 (-31.2) | -0.080 |
| D gate, whole, and SQQQ | -0.505* (-27.2) | -0.444* (-27.4) | -0.073 (-24.0) | -0.332 |
| all D longs | -0.280* (-16.6) | -0.259* (-21.4) | -0.186 (-22.9) | -0.236 |
| D gate, 200-day-gap half | -0.236* (-23.1) | -0.137 (-23.5) | **+0.110** (-22.9) | **+0.038** |
| D gate, breadth half, and SQQQ | -0.206* (-16.7) | -0.197* (-18.3) | -0.098 (-23.2) | -0.191 |
| VIXY sleeve | -0.177* (-20.5) | -0.114* (-20.6) | never on | +0.012 |
| 1% hysteresis | -0.116* (-18.5) | -0.120* (-19.1) | -0.096 (-29.0) | -0.126 |
| D ladder (flat QLD) | -0.112* (-18.2) | -0.094* (-18.3) | -0.047 (-22.9) | -0.062 |
| vol target | -0.105* (-20.4) | -0.079* (-20.4) | -0.041 (-31.3) | -0.061 |
| deep-E QQQ leg | -0.061 (-16.6) | -0.069* (-18.1) | -0.006 (-23.3) | -0.065 |
| SQQQ | -0.044 (-16.7) | -0.055* (-17.2) | -0.044 (-22.9) | -0.071 |
| D zone buffer | -0.024 (-16.7) | -0.017 (-17.7) | -0.023 (-22.9) | -0.009 |
| 10-day half of vol estimator | -0.018 (-16.7) | -0.012 (-17.2) | -0.010 (-23.3) | -0.007 |
| fast re-entry overlay | -0.015 (-16.7) | -0.054 (-16.9) | -0.151 (-22.9) | -0.111 |
| deep-E hold through F | -0.014 (-16.7) | -0.014 (-16.9) | -0.015 (-22.9) | -0.008 |
| VIXY fade | -0.013 (-16.7) | -0.008 (-16.9) | never on | 0.000 |
| B row (use 100% core) | -0.012 (-16.7) | -0.010 (-16.9) | -0.009 (-23.1) | -0.005 |
| C row (use cash) | -0.005 (-21.6) | -0.021 (-22.4) | 0.000 (-19.3) | -0.050 |
| gross cap 2.0x | -0.004 (-18.3) | +0.004 (-18.5) | +0.002 (-22.9) | +0.037 |
| VIX-panic QQQ leg | +0.007 (-16.3) | +0.001 (-16.8) | -0.046 (-19.1) | +0.001 |

The rules were tuned on these years, so a negative number is partly built in. The gap half is the only one that hurts in both earlier periods
by a clear margin. Its spells (`gap_half.log`): real 21 spells, +41.1 log points, of which three (Nov 2026 +19.2, Nov 2018 +11.7, Mar 2025 +10.4) are
all of it (-0.3 without them), t +1.3; 2010-15 -8.3 over 11 spells; 2001-10 -22.0 over 15 spells. The Nov 2026 win came after the rule went live.

## 4. Improvement tests (7 variants, plus the 20 ablation arms already seen)
| arm | real | proxy 10-26 | proxy 01-10 | result |
|---|---|---|---|---|
| 1 drop VIX-panic | 52.3 / 2.159 / -16.3 | 45.1 / 1.863 / -16.8 | 14.4 / 0.873 / -19.1 | fail (2001-10 -0.046) |
| 2 30-day vol only | 54.5 / 2.133 / -16.7 | 46.6 / 1.850 / -17.2 | 16.2 / 0.908 / -23.3 | fail, narrowly (-0.023 on real one session late) |
| 3 drop fade, hold-through-F and B row | 52.0 / 2.113 / -16.7 | 44.9 / 1.830 / -16.9 | 15.6 / 0.895 / -23.8 | fail |
| 4 breadth gate as a 9-way ensemble | 51.2 / 2.120 / -16.7 | 44.5 / 1.850 / -16.9 | 15.1 / 0.883 / -22.9 | fail |
| 5 gap-only gate days in SPY | 50.9 / 2.081 / -18.3 | 44.6 / 1.820 / -18.9 | 17.3 / 0.968 / -22.9 | fail |
| 6a drift band 10% | 53.9 / 2.153 / -16.8 | 46.2 / 1.860 / -17.1 | 15.9 / 0.905 / -22.9 | passes "no material loss" only; trades 47 -> 39 a year |
| 6b drift band 15% | 54.0 / 2.150 / -16.8 | 46.2 / 1.854 / -17.5 | 15.7 / 0.900 / -23.0 | same; 36 a year |

## 5. After tax (NYC top bracket, not tax advice)
After-tax CAGR / max DD:
| arm | real 15-26 | proxy 01-10 |
|---|---|---|
| **live** | **28.3 / -35.3** | **7.4 / -34.7** |
| 30-day vol only | 28.8 / -35.4 | 7.4 / -35.0 |
| band 10% | 28.4 / -35.4 | 7.3 / -34.3 |
| no vol target | 29.5 / -42.1 | 8.2 / -37.0 |
| no VIX-panic | 27.5 / -35.6 | 6.6 / -34.3 |
| no fast overlay | 26.5 / -35.1 | 5.4 / -35.6 |
| 30% permanent SPY | 27.8 / -34.9 | 6.0 / -36.7 |
| in above the 200-day, 40/60 SPY/TQQQ, vol target | 13.9 / -35.3 | 3.4 / -47.0 |
| in above the 200-day, SPY only | 6.5 / -23.7 | 3.0 / -21.8 |
| QQQ held | 14.0 / -35.2 | -1.6 / -70.1 |

No arm met the after-tax bar (higher CAGR with max DD no deeper, both windows). **Lower turnover does not win on backtest returns.** Turnover comes from state changes, not the drift band: tripling the band only moves it from 14.9x to
14.6x a year. Tax takes about half the return, so live needs about 27.8% pre-tax to match QQQ held after tax (QQQ made 18.1% pre-tax).
The repo's own simulation puts the 10-year median pre-tax CAGR at 8-27% (`mc_2026_11`, without the VIXY and QQQ cash legs), so after tax the
edge over holding QQQ is unproven. Not modelled: wash sales (repo: 0.2 pp), dividend tax, the $3k offset.

## 6. Overfitting
- About 48 tuned numbers. The notes document well over 1,000 variants (one study alone has 890); this is a text count, and many overlap.
- Real ex-cash Sharpe is 2.04 with a standard error of 0.30. Luck from 50-2,000 independent trials is worth about 0.3-1.0, leaving 1.0-1.7
  against 0.72 for QQQ held. The trial spread (0.15-0.30) and independent count are assumptions, so treat this as a range, not a measurement.
- Rule choice: across all 1,024 on/off combinations of ten rules on 2001-26, live ranks 3rd (1.57; median 1.10; all ten removed 0.72). Picking the best
  on half the data gives 1.60 there and 1.49 on the other half. This tests which rules are on, not their thresholds, which were fitted on the same data.
- Out-of-sample evidence already in the repo is much worse: ex-cash Sharpe 0.49 on NDX 1987-2000 and below buy-and-hold on all five untouched
  sets (`review_2026_11/untouched_test.md`).
- Live record: 77 sessions, +5.4% against QQQ -5.4%, Sharpe 0.68 with a standard error of about 1.8. Too short to say anything.

## 7. Recommendations
**Verified problem, fix it:** (1) stop the signal run when QQQ or QQEW moves more than about 20% from the prior close. (2) Relabel 2001-10, put SPY in the proxy
core, move SPY and SQQQ prices into `data/` with an error when stale. (3) Correct the STRATEGY.md lines above.
**Tested and passed (neutral, not an improvement):** drift band 10%. Eight fewer trades a year, no after-tax gain. Optional.
**Tested and failed:** arms 1-5; every lower-turnover design after tax.
**Watch, do not change:** the 200-day-gap half of the gate and the VIX-panic leg. Judge the gap half on live gap-only days, as STRATEGY.md already proposes.
**Leave alone:** trim, breadth gate, ladder, hysteresis, vol target, fast overlay, gross cap (it costs return but not Sharpe).
**Untested:** intraday 15:50 data for the VIX latch; a survivorship-free breadth series before 2006; the design on foreign indices with SQQQ;
bootstrap paths for the new arms; wash sales in the tax runs.

## 8. The 200-day-gap line at 1% and 1.5% (2026-12-22, owner "Try 1% 1.5%") -- `gap_sweep.py`, `gap_sweep.log`
| line | real 15-26 | proxy 10-26 | proxy 01-10 | real Sharpe without Nov 2026 |
|---|---|---|---|---|
| off | 48.1 / 1.916 / -23.1 | 43.3 / 1.725 / -23.5 | 19.1 / 1.029 / -22.9 | 1.987 |
| 1% | 51.0 / 2.049 / -23.3 | 45.0 / 1.809 / -23.6 | 17.3 / 0.963 / -22.9 | 2.107 |
| 1.5% | 52.2 / 2.096 / -23.3 | 44.9 / 1.817 / -23.6 | 17.3 / 0.964 / -22.9 | 2.151 |
| 1.75% | 54.8 / 2.172 / -19.0 | 47.1 / 1.885 / -19.1 | 16.9 / 0.948 / -22.9 | 2.133 |
| **2% (live)** | **53.7 / 2.152 / -16.7** | **46.1 / 1.862 / -16.9** | **16.2 / 0.919 / -22.9** | **2.113** |

Neither passes: lower Sharpe and about 6.5 pp deeper drawdown in both later windows, better in 2001-10. Every 1% / 1.5% vs 2% bootstrap interval
includes zero. The gap decides on 4 Nov 2026 (1.67% above the 200-day; QQQ -6.5% the next day): 2% was in cash, 1% and 1.5% were not, worth -22 to -23
log points that month. Without that episode the three lines are level. 1.75% has the best Sharpe in all three windows but a deeper drawdown
(-19.0) and was picked from 12 lines; it holds cash on 4 Nov by 0.08 points. Keep 2%.
