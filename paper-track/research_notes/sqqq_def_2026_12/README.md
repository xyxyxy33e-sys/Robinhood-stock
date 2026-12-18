# SQQQ only at confirming triggers in D/E/F (2026-12-18)

Owner: "Look into sqqq only at certain triggers during d/e/f". Not a repeat of `sqqq_hedge_study` (SQQQ across E/F) or
`sqqq_vix_2026_11` (VIX levels; 0/39 pass). SQQQ (real Yahoo adjclose) funded only from the BOXX column, so the live design is
the control. Pass bar set before running: Sharpe >= live + 0.02 on real 2015-26 AND proxy 2010-26, max DD not deeper on either.
`run.py` / `run.log` (10 triggers x 10% / 20%), `robust.py` / `robust.log`.

**Screen:** 1 of 20 arms passes: **SQQQ 10% on D-gated days** (macro D, the breadth/200-day gate holding the book in cash).
Falling-momentum triggers (under the 20-day, 20-day return <= -5%, new 50-day lows) all LOSE (-0.02..-0.13 Sharpe): they buy
SQQQ after the drop, into the rebound. "F and fast F", "F and VIX<25", "VIX rising" are flat. "F with the 200-day gap -5..-12%"
is the near-miss (+0.048 real, +0.018 proxy).

**D-gated SQQQ 10%, robustness:**
| check | arm | live | dSharpe |
|---|---|---|---|
| real 2015-26 | 53.4% / 2.144 / -16.6% | 51.7% / 2.106 / -16.8% | +0.038 |
| size 5% / 15% | 52.5% / 2.127; 54.3% / 2.156 | | +0.021 / +0.050 |
| one session late | 53.2% / 2.143 / -16.9% | | +0.038 |
| 20 bp costs | 45.4% / 1.890 | 43.9% / 1.854 | +0.037 |
| proxy 2010-26 (+lag 1) | 46.2% / 1.798 / -20.1% | 44.8% / 1.764 / -20.1% | +0.034 (+0.038) |
| **untouched 2001-2010** (synthetic SQQQ, ~2%/yr generous) | 16.8% / 0.895 / -22.1% | 17.0% / 0.904 / -22.1% | **-0.009** |
Spread across 37 spells (20 positive; largest +1.9 pp, Nov 2026), so not one episode; about 3.5% of days.

**Caveats.** (1) It fails the only independent window (2001-10, dot-com and GFC). (2) The D gate itself was tuned on 2015-26
data to mark bad D days, so SQQQ on those days is partly in-sample by construction. (3) The 2010-26 proxy overlaps the real window.
The near-miss (F, gap -5..-12%) does well pre-2010 (+0.033) but collapses with a one-session lag on the proxy (+0.002): fragile.

**Verdict:** the first SQQQ rule in this repo with a consistent 2010-26 edge, but not proven: one independent window says no.
Candidate for a paper-only shadow track (log what 10% SQQQ on gate days would have earned, live) rather than real money.

## Deeper (2026-12-18, owner "Look deeper") — `deeper.py`/`deeper.log`, `breadth.py`/`breadth.log`

**A. The two halves of the gate (SQQQ 10%, dSharpe real 2015-26 / proxy 2010-26 / untouched 2001-10):**
breadth half (pct < 0.20) **+0.030 / +0.032 / +0.012**; 200-day-gap half +0.013 / +0.011 / -0.009. The gap half is what failed
2001-10. Older test, NASDAQ-100 index 1987-2000, gap half only (no breadth data that early): -11.2 pp over 41 spells, t -1.31;
1995-2000 t -2.44 (the bubble: "close near the 200-day" days were followed by +1.27% next days). The gap half is not a sell signal.

**C. What QQQ did after gate-day closes (mean / share of cases down):** 2015-26: next 5d -1.57% / 63%, next 10d -2.66% / 73%
(ungated D days +1.96% / 23%); 2010-15: 10d +0.78% / 45%; 2001-10: 10d -0.02% / 48%. The signal is strongest in the era the gate
was built on, weak but not reversed before it.

**D. Spells:** real 37 spells, mean +0.35 pp, t +2.24; untouched 2001-10 (whole gate) 23 spells, t -0.37.

**Refined arm: SQQQ 10% only on breadth-gated D days (pct < 0.20).** dSharpe (added return, pp/yr):
| window | h5 | h10 | h15 | h10 one session late | h10 at 20 bp |
|---|---|---|---|---|---|
| real 2015-26 | +0.016 (+0.35) | +0.030 (+0.70) | +0.040 (+1.06) | +0.030 (+0.67) | +0.028 (+0.66) |
| proxy 2010-26 | +0.017 (+0.38) | +0.032 (+0.76) | +0.045 (+1.14) | +0.034 (+0.78) | +0.030 (+0.72) |
| untouched 2001-10 | +0.007 (+0.13) | +0.012 (+0.27) | +0.017 (+0.40) | +0.008 (+0.17) | +0.010 (+0.23) |
Max DD unchanged in all three windows (-16.8 / -20.1 / -22.1%); CAGR 51.7 -> 52.7%, 44.8 -> 45.9%, 17.0 -> 17.3%. A stricter
pct < 0.15 is similar but loses half its edge with a one-session lag on real. About 2% of days.

**Verdict:** the breadth-only version is the first SQQQ rule here that is positive in every window, at every size, late by a
session and at 10x costs, with no deeper drawdown. The edge is small (about +0.3..+1 pp a year at 10%) and largest in the era
the gate was tuned on. Reasonable to paper-track; small enough that going live is a judgment call, not a clear win.

## The fast read as the SQQQ trigger (2026-12-18, owner "What about fast read as indicators") — `fast.py`, `fast2.py`
SQQQ 10% funded from BOXX then pro-rata from other legs, each arm against a matched T-bill control (so the gain is SQQQ's, not
"holding less"). dSharpe vs live, real 2015-26 | proxy 2010-26 | untouched 2001-10 (max DD change pp):
| trigger | real | proxy | 2001-10 |
|---|---|---|---|
| macro D, fast F | +0.009 | +0.008 | -0.018 |
| macro D, fast E or F | +0.006 | -0.001 | -0.046 |
| macro E, fast F | -0.022 | -0.034 | -0.003 |
| macro D/E/F, fast F | -0.007 | -0.039 | +0.099 (+2.4) |
| fast turned F within 3 / 5 / 10 sessions | -0.025 / +0.020 / -0.001 | -0.015 / +0.007 / -0.020 | -0.003 / +0.023 / +0.062 |
| breadth gate AND fast F | +0.004 | +0.004 | +0.011 |
| **breadth gate (reference)** | **+0.030** | **+0.032** | **+0.012** |
| breadth gate OR fast turned F (5d) | +0.046 | +0.035 | +0.023 |
Matched controls equal the arm in every row: the sign is SQQQ's. **Reading:** the fast read is not a usable SQQQ trigger.
"Fast F anywhere in D/E/F" is a bear-market bet: big in 2001-10 (+0.099), negative since. The fresh-turn trigger is positive
only at exactly 5 sessions (3 and 10 lose), so the union with breadth rests on a fitted window. The breadth gate alone remains
the only robust SQQQ signal found.

## Size of the breadth-gate SQQQ position (2026-12-18, owner "does higher percentage sqqq works?") — `size.py`, `size.log`
CAGR / Sharpe / max DD (worst SQQQ day as % of NAV):
| SQQQ | real 2015-26 | proxy 2010-26 | untouched 2001-10 |
|---|---|---|---|
| 0% | 51.7 / 2.106 / -16.8 | 44.8 / 1.764 / -20.1 | 17.0 / 0.904 / -22.1 |
| 10% | 52.7 / 2.136 / -16.8 (-1.4) | 45.9 / 1.796 / -20.1 | 17.3 / 0.916 / -22.1 |
| 20% | 53.9 / 2.157 / -16.8 (-2.9) | 47.1 / 1.823 / -20.1 | 17.6 / 0.924 / -22.1 |
| 25% | 54.4 / 2.163 / -16.8 (-3.6) | 47.7 / 1.833 / -20.1 | 17.7 / 0.927 / -22.1 |
| 30% | 55.0 / **2.165** / -16.8 (-4.3) | 48.2 / 1.840 / -20.1 | 17.9 / 0.929 / -22.1 |
| 40% | 56.0 / 2.163 / -16.8 (-5.7) | 49.3 / 1.852 / -20.1 | 18.2 / **0.933** / -22.1 |
| 50% | 57.0 / 2.150 / -17.5 (-7.1) | 50.4 / **1.854** / -20.1 | 18.4 / 0.931 / -22.1 |
| 75% | 59.3 / 2.088 / -20.1 (-10.7) | 52.9 / 1.835 / -21.0 | 18.9 / 0.915 / -23.1 |
| 100% | 61.0 / 2.070 / -22.2 (-10.7) | 54.8 / 1.834 / -23.2 | 19.9 / 0.908 / -27.0 |
Lag-1 Sharpe tracks the same-day one within 0.01 up to 40%. Sharpe peaks at 30-50% and max DD is unchanged up to 40%; above 50%
the drawdown deepens and Sharpe falls. The cost is single-day gap risk: the worst historical SQQQ day scales linearly (about -4%
of NAV at 30%), and a +10% QQQ day on a gate day (none in this history; +7% happened on 2026-11-23, not a gate day) would cost
about 9% of NAV at 30%. Any size from 10% to 40% is defensible; 20-25% takes most of the gain with a third of the 40% tail.

## LIVE from 2026-12-18 (owner "Live 25%"): SQQQ 25% on breadth-gated D days. Then E and F (`ef.py`, `ef.log`)
Does the breadth trigger also work in E/F? dSharpe vs live, real 2015-26 | proxy 2010-26 | untouched 2001-10 (dCAGR pp, dMaxDD pp):
| trigger, SQQQ 25% | real | proxy | 2001-10 |
|---|---|---|---|
| D gate breadth (live) | +0.057 (+2.8, 0) | +0.069 (+2.8, 0) | +0.024 (+0.7, 0) |
| E, breadth < 0.20 | -0.004 | -0.003 | -0.033 |
| F, breadth < 0.20 | 0.000 (never on) | -0.023 | **-0.155 (-3.0, -9.1)** |
| E/F, breadth < 0.20 | -0.004 | -0.026 | -0.186 (-3.6, -9.1) |
| E/F, breadth < 0.10 / < 0.30 | -0.035 / -0.046 | -0.026 / -0.060 | -0.077 / +0.006 |
| E/F, breadth < 0.20, no QQQ leg held | +0.010 | +0.010 | -0.037 |
| D gate + E/F breadth | +0.053 | +0.044 | -0.160 (-9.1 DD) |
(10% sizes in the log: same signs, smaller.) **No E/F version works.** In E/F weak breadth comes after the fall, inside
bear-market rallies (2001-02, 2008-09: max DD 9 pp deeper). In D it comes at the top of the decline, before it. SQQQ stays a
D-only rule.

## Other E/F triggers: "sell the rally" (2026-12-18, owner "Find other trigger in e and f") — `ef2.py`, `ef2.log`
Pass bar set before running: >= +0.02 Sharpe on all three windows at 25%, no deeper max DD, >= +0.01 on all three one session late.
| SQQQ 25% trigger | real | proxy | 2001-10 | one session late |
|---|---|---|---|---|
| E/F, 5-day rally >= +4% | +0.033 | +0.027 | +0.044 | +0.002 / -0.005 / -0.026 |
| E/F, 5-day rally >= +6% | +0.033 | +0.015 | +0.027 | -0.003 / -0.002 / -0.032 |
| E/F, back within 2% under the 50-day | +0.004 | -0.001 | +0.080 | +0.016 / +0.004 / +0.009 |
| E/F, above the 20-day, under the 50-day | +0.018 | +0.010 | +0.040 | -0.011 / -0.010 / -0.063 |
| F, rallied to 3-8% under the 200-day | +0.036 | -0.005 | +0.014 | +0.056 / +0.005 / +0.111 |
| F, first 5 sessions of F | +0.055 | +0.019 | +0.110 | -0.004 / -0.015 / +0.105 |
| RSI14 >= 55 / 60 in E/F | almost never true | | | |
| excluding days with a QQQ leg held | weaker | | | |
**0 of 10 pass.** Fading 5-day rallies is positive on all three windows on the same close, but the edge is a one-day reversal:
traded one session late it disappears. The live run trades at 15:50 on the same reading, so it is implementable, but a missed run
or a fallback after the close would lose it. Other arms are era-dependent (the 2001-10 bear market carries them). No new E/F trigger.

## First N days of F (2026-12-18, owner "What about the first 5 days in f") — `fentry.py`, `fentry2.py`, logs
| SQQQ 25% | real | proxy | 2001-10 | one session late |
|---|---|---|---|---|
| first 3 days of F | +0.028 | +0.018 | +0.088 | +0.052 / +0.013 / +0.135 |
| first 5 days of F | +0.055 | +0.019 | +0.110 | -0.004 / -0.015 / +0.105 |
| first 10 days of F | +0.023 | -0.014 | +0.194 | +0.005 / -0.031 / +0.176 |
| first 5, only when no QQQ leg is held | +0.004 | -0.010 | +0.111 | |
QQQ after the 53 F entries since 2000: 2001-10 (26) -1.3% at 5 sessions, -2.8% at 10, -3.0% at 20 (65-69% down); 2010-26 (18)
-0.7% at 5 (67% down), then +0.1% at 10 and +2.8% at 20 (33% down). **Reading:** in 2001-10 F entries kept falling (bear
markets) and any SQQQ window wins; since 2010 there is a small dip over 3-5 sessions and then a rebound. The post-2010 SQQQ gain
came only on days the deep-E / VIX-panic QQQ leg was held, i.e. the SQQQ was cancelling that long; on clean days it is nil.
Moving the QQQ leg to cash for the first N days instead: +0.012 / +0.009 / 0.000 (N 3), +0.033 / +0.018 / -0.002 (N 5),
-0.003 / -0.010 / +0.023 (N 10): small and mixed. Not adopted. (The live F entry of 2026-12-15 was followed by +4.5% on 12-17.)
