# Core-leg alternatives inside the live design (2026-12-16)

Owner: "Investigate other core options" (after asking about SPYM and VOO). Research only; no live change.

**Method.** `core_alts.py`: the live design (harness_live, real instruments, 2015-11-03..2026-12-16, same signals,
legs, costs and VIXY sleeve as the dashboard's yearly bars) with only the core leg swapped. Every candidate, SPMO and
SPY included, uses Yahoo adjusted closes (total return). The core is held on 80% of sessions at 27% average weight
(A with TQQQ, B with BOXX, C alone, the D1 rung with QLD). `core_alts_vs_spy.py`: each candidate's strategy against the
SPY-core strategy day by day: annualized return difference with t-stat, calendar years won, and a 21-day
block bootstrap (2,000 draws) of the Sharpe difference. Logs: `*_run.log`.

**Results** (CAGR / Sharpe / max DD, 2015-11..2026-12; full table in `core_alts_run.log`):

| core | full period | diff vs SPY /yr (t) | P(Sharpe > SPY) | note |
|---|---|---|---|---|
| SPMO (old core, now in the IRA) | 51.8% / 2.112 / -16.8% | +0.85% (0.90) | 75% | excluded: IRA wash-sale overlap |
| **SPY (live)** | 50.6% / 2.085 / -16.7% | — | — | |
| **VOO** | 50.7% / 2.086 / -16.8% | +0.04% (0.88) | 99% | the fee gap, nothing else |
| IVV / VTI | 50.6% / 2.083, 2.078 | ~0 | | |
| VTV (large value) | 50.1% / 2.136 / -16.1% | -0.50% (-0.79) | 95% | |
| SCHD | 49.9% / 2.139 / -16.0% | -0.65% (-0.83) | 90% | |
| SPLV / USMV (low vol) | 49.0% / 2.150, 49.1% / 2.122; -15.4% | -1.2..-1.3% | 86-91% | |
| DIA / BRK-B / RSP | 50.3 / 50.1 / 50.0% | -0.3..-0.5% | 66-88% | |
| QUAL / SPHQ / MTUM | 50.2 / 50.1 / 49.8% | -0.3..-0.4% (MTUM lower Sharpe) | 27-41% | |
| VUG / SCHG / QQQ (growth) | 51.3-51.7% / 2.01-2.04 / -19.6..-20.1% | +0.7..+1.0% | 2-3% | more return, worse Sharpe and DD |

**Findings.**
- No candidate is a statistically clear improvement: every |t| is under 2, and the whole field spans about 3 pp of
  CAGR and 0.17 of Sharpe over one decade that the design was tuned on.
- Growth cores (VUG, SCHG, QQQ) add ~1 pp a year but deepen the max drawdown by ~3 pp and lower Sharpe; they move with
  TQQQ (correlation 0.96-1.00 on core days), the same result as `core_and_sp_study.md` (VGT/QQQ, 2026-10-30).
- Value and low-volatility cores (VTV, SCHD, SPLV, USMV, BRK-B) are the least correlated with TQQQ (0.35-0.63) and
  give a slightly higher Sharpe and ~1 pp shallower drawdown, but cost 0.5-1.3 pp a year. In-sample and not significant.
- VOO beats SPY by its fee gap in 10 of 12 years; it is the only no-cost improvement. Within the S&P 500 funds the
  choice is fees and spread only (see the chat answer: SPYM's wider spread cancels its lower fee).
- Recommendation: keep an S&P 500 core. VOO is a marginal, optional upgrade over SPY (~$100/yr). Nothing here justifies
  a style tilt.

**Owner decision (2026-12-16): "keep spy".** The core stays SPY; no code or runbook change.

## Size the core on SPY's volatility? (2026-12-17) — `spy_vol.py`

Owner: "What about use spy volatility if it's buying spy". SPY core in every arm; only the core's vol multiplier changes
(TQQQ/QLD keep QQQ's). Real 2015-11..2026-12 (`spy_vol_run.log`):

| core multiplier | CAGR / Sharpe / max DD | 2015-20 | 2021-now | 2022 |
|---|---|---|---|---|
| **QQQ vol, 20% (live)** | **50.6% / 2.085 / -16.7%** | 50.7% / 2.15 | 50.5% / 2.03 | -0.7% |
| SPY vol, 20% | 49.9% / 2.036 / -18.9% | 50.3% / 2.12 | 49.4% / 1.97 | -3.7% |
| SPY vol, 15% | 50.1% / 2.072 / -16.8% | 50.4% / 2.14 | 49.9% / 2.01 | -1.1% |
| SPY vol, 25% | 49.9% / 2.024 / -19.5% | 50.6% / 2.11 | 49.3% / 1.96 | -4.7% |

Fail in both halves. SPY's lower vol means a bigger core in exactly the choppy post-selloff stretches (C/B) where the
QQQ-driven signals are least reliable: deeper drawdown, lower Sharpe, no extra return. QQQ vol works as a regime-risk
reading, not as a per-instrument risk budget; SPY vol at 15% (≈ QQQ vol x 0.75) only reproduces the live sizing.
Owner told: keep the QQQ multiplier. No live change.

Same test with VTI (the rotation partner) as the core and VTI's own volatility (`spy_vol.py <dir> VTI`, `spy_vol_vti_run.log`):
QQQ vol (live) 50.6% / 2.078 / -16.8%; VTI vol 20% 49.9% / 2.031 / -18.6%; 15% 50.0% / 2.066 / -16.8%;
25% 50.0% / 2.021 / -19.2% (2022: -0.7 / -3.5 / -0.8 / -4.5%). Same verdict: keep the QQQ multiplier for either core ticker.

## VGT as the core, current design (2026-12-22, owner "Test vgt as core") — `vgt_core.py`, `vgt_core.log`

Return / Sharpe / worst drop, core fund changed and nothing else:

| Core | real 2015-26 | proxy 2010-26 | proxy 2004-10 |
|---|---|---|---|
| SPY (live) | 53.7 / 2.152 / -16.7 | 46.1 / 1.862 / -16.9 | 13.9 / 0.753 / -22.9 |
| VGT | 56.3 / 2.096 / -18.7 | 47.8 / 1.821 / -18.8 | 16.6 / 0.836 / -22.3 |
| VGT at 70% of the core weight | 54.5 / 2.148 / -17.2 | 46.3 / 1.863 / -17.4 | 15.5 / 0.828 / -19.9 |

Higher return, lower Sharpe and a deeper worst drop since 2010. At about SPY's risk (70% weight, rest BOXX) the gain is within noise.
The share of bootstrap draws where VGT's Sharpe is not better is 92% / 92% / 14%. VGT was better in 2004-10 only.
Daily correlation with QQQ 0.98 (SPY 0.93); 2022 -0.7% vs +3.6%. Not adopted; the core stays SPY.

## A permanent SPY holding inside the strategy (2026-12-22, owner "Consider a long hold percentage of spy in my strategy") — `spy_floor.py`, `spy_floor.log`

The core never goes below the floor; the shortfall comes from BOXX first. SQQQ is off with any floor (it is never held with a long).
Pre-tax return / Sharpe / worst drop, then after-tax return at 33.9% short / 24.9% long:

| Floor | real 2015-26 | after tax | proxy 2010-26 | after tax | proxy 2001-10 | after tax |
|---|---|---|---|---|---|---|
| none (live) | 53.7 / 2.152 / -16.7 | 38.7 | 46.1 / 1.862 / -16.9 | 33.0 | 16.2 / 0.919 / -22.9 | 10.9 |
| 10% | 51.9 / 2.081 / -18.1 | 37.6 | 44.4 / 1.797 / -18.3 | 32.0 | 14.3 / 0.818 / -25.8 | 9.7 |
| 20% | 52.1 / 2.045 / -19.4 | 38.0 | 44.9 / 1.780 / -19.6 | 32.7 | 13.6 / 0.761 / -28.7 | 9.2 |
| 30% | 50.6 / 1.984 / -19.9 | 37.2 | 43.9 / 1.743 / -20.0 | 32.3 | 12.6 / 0.696 / -31.5 | 8.6 |
| 50% | 45.8 / 1.818 / -19.9 | 34.2 | 39.9 / 1.615 / -21.9 | 30.1 | 10.2 / 0.550 / -37.6 | 7.1 |

Every size lowers the Sharpe, deepens the worst drop and lowers the after-tax return at these rates in all three windows. The share of
sold gains that is long-term stays at 1-13%: the floor's old lots are not what gets sold. Keeping SQQQ next to a 30% floor (against the
either-or rule) is about level after tax since 2010 (38.9 / 34.0) and worse in 2001-10 (9.4). At top rates a 20-30% floor adds 0.4 points in 2010-26
and loses in the other two windows. Not adopted.
